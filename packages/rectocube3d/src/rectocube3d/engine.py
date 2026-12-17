"""GPU-resident crop-local single-cube inference engine (`v3.0-FAST`) for RectoCube-3D."""

from __future__ import annotations

import math
from typing import Dict, List, Tuple

import numpy as np
import torch
import torch.nn.functional as F

from rectocube3d.peeling import (
    RectoCubeConfig,
    estimate_cube_frame,
    gaussian_3d_gpu,
    peel_sheet_v3,
    robust_mad_masked,
    trilinear_splat,
)


def compute_tile_starts(length: int, crop: int, stride: int) -> List[int]:
    if length <= crop:
        return [0]
    starts = list(range(0, length - crop + 1, stride))
    if starts[-1] + crop < length:
        starts.append(length - crop)
    return starts


def infer_single_cube(
    cube_256: np.ndarray,
    p_m7: np.ndarray | torch.Tensor,
    umb_xy: np.ndarray,
    cube_origin_zyx: np.ndarray,
    koine_runner,
    device: torch.device,
    cfg: RectoCubeConfig = RectoCubeConfig(),
) -> Tuple[np.ndarray, np.ndarray, Dict[str, int]]:
    """Run frozen RectoCube-3D `v3.0-FAST` on a single raw 3D CT cube (<= 2.5 mm)."""
    D, H, W = cube_256.shape
    empty = np.zeros((D, H, W), dtype=np.float32)
    frame = estimate_cube_frame(p_m7, umb_xy, cube_origin_zyx, device=device)
    if frame is None:
        return empty, empty, {"n_sheets": 0}
    sm, e_v, e_u, e_n = frame

    S_uv, G, N_SPAN = cfg.s_uv, cfg.peel_grid, cfg.n_span
    c_loc = torch.tensor([D / 2.0, H / 2.0, W / 2.0], dtype=torch.float32, device=device)
    uv_g = torch.linspace(-(S_uv - 1) / 2.0, (S_uv - 1) / 2.0, G, dtype=torch.float32, device=device)
    n_offs = torch.arange(N_SPAN, dtype=torch.float32, device=device) - (N_SPAN - 1) / 2.0
    vv, uu, nn = torch.meshgrid(uv_g, uv_g, n_offs, indexing="ij")
    pts_g = c_loc + vv[..., None] * e_v + uu[..., None] * e_u + nn[..., None] * e_n
    in_b = (
        (pts_g[..., 0] >= 1) & (pts_g[..., 0] < D - 2)
        & (pts_g[..., 1] >= 1) & (pts_g[..., 1] < H - 2)
        & (pts_g[..., 2] >= 1) & (pts_g[..., 2] < W - 2)
    )

    cube_t = torch.from_numpy(cube_256.astype(np.float32)).to(device)[None, None]
    grid_g = torch.stack(
        [
            (pts_g[..., 2] / (W - 1.0)) * 2 - 1,
            (pts_g[..., 1] / (H - 1.0)) * 2 - 1,
            (pts_g[..., 0] / (D - 1.0)) * 2 - 1,
        ],
        dim=-1,
    ).unsqueeze(0)
    pm7_g = F.grid_sample(sm[None, None], grid_g, mode="bilinear", padding_mode="zeros", align_corners=True)[0, 0] * in_b
    ct_g = F.grid_sample(cube_t, grid_g, mode="bilinear", padding_mode="border", align_corners=True)[0, 0]

    ct_nz = ct_g[in_b & (ct_g > 0)]
    ct_n = (ct_g - ct_nz.mean()) / ct_nz.std().clamp_min(5.0) if ct_nz.numel() > 100 else torch.zeros_like(ct_g)
    dip_k = torch.tensor([0.35, 0.45, 0.20, 0.0, -0.20, -0.45, -0.35], dtype=torch.float32, device=device).view(1, 1, 7)
    d_recto = F.conv1d(ct_n.reshape(G * G, 1, N_SPAN), dip_k, padding=3).view(G, G, N_SPAN) * in_b
    d_prob = torch.sigmoid(2.2 * (d_recto - 0.55)) * (d_recto > 0.20).float() * in_b
    r_gpu = (cfg.m7_weight * pm7_g + cfg.dipole_weight * d_prob).clamp(0.0, 1.0)

    gv, gu, gn = torch.gradient(gaussian_3d_gpu(r_gpu, (0.8, 0.8, 1.0)))
    Jnn = gaussian_3d_gpu(gn * gn, 1.2).clamp_min(1e-4)
    sv_t = (-gaussian_3d_gpu(gv * gn, 1.2) / Jnn).clamp(-cfg.slope_clip, cfg.slope_clip)
    su_t = (-gaussian_3d_gpu(gu * gn, 1.2) / Jnn).clamp(-cfg.slope_clip, cfg.slope_clip)

    rem = r_gpu.clone()
    sheets_h = []
    sheets_c = []
    n_idx = torch.arange(N_SPAN, dtype=torch.float32, device=device).view(1, 1, N_SPAN)
    vi = torch.arange(G, device=device)[:, None]
    ui = torch.arange(G, device=device)[None, :]
    for _ in range(cfg.max_sheets):
        mx_flat = int(rem.argmax().item())
        sv_i = mx_flat // (G * N_SPAN)
        rem_i = mx_flat % (G * N_SPAN)
        su_i = rem_i // N_SPAN
        sn_i = rem_i % N_SPAN
        if float(rem[sv_i, su_i, sn_i].item()) < cfg.seed_thresh:
            break
        u_t = -3.2 * rem + 0.14 * (rem < 0.10).float()
        h_g = peel_sheet_v3(u_t, sv_t, su_t, sv_i, su_i, sn_i, device, cfg)
        hi = h_g.round().long().clamp(1, N_SPAN - 2)
        ym = r_gpu[vi, ui, hi - 1]
        y0 = r_gpu[vi, ui, hi]
        yp = r_gpu[vi, ui, hi + 1]
        den = ym - 2.0 * y0 + yp
        h_sub = hi.float() + torch.where(
            den < -1e-4, 0.5 * (ym - yp) / den.clamp_max(-1e-4), torch.zeros_like(den)
        ).clamp(-0.5, 0.5)
        conf_r = r_gpu[vi, ui, hi]
        in_sh = in_b[vi, ui, hi]
        rem.masked_fill_((n_idx - h_sub.unsqueeze(-1)).abs() <= cfg.suppress_radius, 0.0)
        if int(in_sh.sum().item()) >= 35 and float((conf_r[in_sh] > 0.16).float().mean().item()) >= cfg.min_sheet_area_frac:
            sheets_h.append(h_sub)
            sheets_c.append(conf_r)

    if not sheets_h:
        return empty, empty, {"n_sheets": 0}

    h_stack = torch.stack(sheets_h, dim=0).unsqueeze(1)
    c_stack = torch.stack(sheets_c, dim=0).unsqueeze(1)
    offs_f = torch.arange(S_uv, dtype=torch.float32, device=device) - (S_uv - 1) / 2.0
    v_full, u_full = torch.meshgrid(offs_f, offs_f, indexing="ij")
    h_full = F.interpolate(h_stack, size=(S_uv, S_uv), mode="bilinear", align_corners=True)
    c_full = F.interpolate(c_stack, size=(S_uv, S_uv), mode="bilinear", align_corners=True)
    g1 = torch.tensor([0.0545, 0.2442, 0.4026, 0.2442, 0.0545], dtype=torch.float32, device=device)
    h_full = F.conv2d(F.conv2d(h_full, g1.view(1, 1, 1, 5), padding=(0, 2)), g1.view(1, 1, 5, 1), padding=(2, 0))[:, 0]
    c_full = (c_full[:, 0] / 0.30).clamp(0.20, 1.0)

    k_offs = torch.arange(-8, 9, dtype=torch.float32, device=device)
    slabs_pos, sheet_meta = [], []
    for si in range(h_full.shape[0]):
        h_s, c_s = h_full[si], c_full[si]
        n_world = h_s - (N_SPAN - 1) / 2.0
        pts_surf = c_loc + v_full[..., None] * e_v + u_full[..., None] * e_u + n_world[..., None] * e_n
        dv_p = torch.gradient(pts_surf, dim=0)[0]
        du_p = torch.gradient(pts_surf, dim=1)[0]
        n_loc = torch.cross(dv_p, du_p, dim=-1)
        n_loc = n_loc / n_loc.norm(dim=-1, keepdim=True).clamp_min(1e-6)
        n_loc = n_loc * torch.where((n_loc * e_n).sum(dim=-1, keepdim=True) >= 0.0, 1.0, -1.0)
        dist_edge = torch.minimum(
            torch.minimum(pts_surf[..., 0], (D - 1.0) - pts_surf[..., 0]),
            torch.minimum(
                torch.minimum(pts_surf[..., 1], (H - 1.0) - pts_surf[..., 1]),
                torch.minimum(pts_surf[..., 2], (W - 1.0) - pts_surf[..., 2]),
            ),
        )
        in_cube = dist_edge >= 1.0
        if int(in_cube.sum().item()) < 300:
            continue
        taper = (dist_edge / cfg.taper_margin_vox).clamp(0.0, 1.0) * in_cube.float()
        pts_slab = pts_surf[None] + k_offs[:, None, None, None] * n_loc[None]
        grid = torch.stack(
            [
                (pts_slab[..., 2] / (W - 1.0)) * 2 - 1,
                (pts_slab[..., 1] / (H - 1.0)) * 2 - 1,
                (pts_slab[..., 0] / (D - 1.0)) * 2 - 1,
            ],
            dim=-1,
        ).unsqueeze(0)
        slab = F.grid_sample(cube_t, grid, mode="bilinear", padding_mode="border", align_corners=True)[0, 0]
        slabs_pos.append(robust_mad_masked(slab, in_cube))
        sheet_meta.append((pts_surf, n_loc, in_cube, taper * c_s))

    if not slabs_pos:
        return empty, empty, {"n_sheets": 0}

    prob_arr = koine_runner(torch.stack(slabs_pos, dim=0))
    ink = torch.zeros(D * H * W, dtype=torch.float32, device=device)
    wt = torch.zeros(D * H * W, dtype=torch.float32, device=device)
    for j, (pts_surf, n_loc, in_cube, w_v) in enumerate(sheet_meta):
        p_s = prob_arr[j]
        for dw in (-1.0, -0.5, 0.0, 0.5, 1.0):
            gw = math.exp(-0.5 * ((dw - 0.15) / cfg.splat_sigma) ** 2)
            trilinear_splat(ink, wt, pts_surf + dw * n_loc, p_s, w_v * gw, in_cube, D, H, W)
    return ink.view(D, H, W).cpu().numpy(), wt.view(D, H, W).cpu().numpy(), {"n_sheets": len(sheet_meta)}
