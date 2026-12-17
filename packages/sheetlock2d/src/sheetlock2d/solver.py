"""Frozen SheetLock-2D sub-voxel 2D Huber DP solver, multi-cube corridor, and invariance guard."""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from typing import Any

import numpy as np
import torch
import torch.nn.functional as F

from sheetlock2d.anchors import build_anchor_only_frame, measure_boundary_seam_error
from sheetlock2d.metrology import (
    WSM_CUBE_SIDE,
    estimate_border_anchor_offsets,
    native_cube_side,
    prepare_calibrated_cube,
)
from sheetlock2d.risk import RiskEvaluation, compute_disagreement_risk, decide_abstention
from sheetlock2d.wsm import decode_wsm_two_edge_barycentric, encode_wsm_cube, sample_wsm_volume


@dataclass(frozen=True)
class SheetLockConfig:
    """Immutable frozen solver hyperparameters (SHA-256 hashable)."""

    version: str = "sheetlock2d-0.1.0-wave4-frozen"
    nu: int = 25
    nv: int = 25
    half_w: int = 32
    cube_side: int = WSM_CUBE_SIDE
    w_band: float = 2.4
    w_cos: float = 3.8
    w_dphi: float = 3.2
    w_hybrid_dec: float = 0.65
    dec_trust_lo: float = 1.5
    dec_trust_span: float = 8.0
    dec_trust_min: float = 0.15
    pair_quad: float = 0.14
    pair_slope: float = 0.55
    ortho_bias: float = 0.55
    huber_delta: float = 2.0
    max_step: int = 3
    slope_clip: float = 2.5
    n_iters: int = 4
    # Frozen single-feature abstention thresholds (111 development patches)
    default_tau_85: float = 0.7770
    default_tau_75: float = 0.5500

    def sha256(self) -> str:
        payload = json.dumps(asdict(self), sort_keys=True).encode("utf-8")
        return hashlib.sha256(payload).hexdigest()


@dataclass
class BridgeResult:
    """Outputs of a single-cube zero-leakage two-edge SheetLock-2D bridge."""

    sheetlock_hybrid_zyx: np.ndarray
    sheetlock_subvoxel_zyx: np.ndarray
    decoder_pinned_zyx: np.ndarray
    decoder_unpinned_zyx: np.ndarray
    linear_zyx: np.ndarray
    risk: RiskEvaluation
    seam_error_hybrid_vox: float
    seam_error_decoder_pinned_vox: float
    seam_error_decoder_unpinned_vox: float
    dw_left_vox: float
    dw_right_vox: float
    e_w: np.ndarray


def wsm_normals_to_slopes(
    n_zyx_slab: np.ndarray,
    base_zyx: np.ndarray,
    e_w: np.ndarray,
    slope_clip: float = 2.5,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Project 3D WSM normals onto the local anchor-SVD tangent grid to obtain ``(su, sv, coh)``."""
    du = np.gradient(base_zyx, axis=0)
    dv = np.gradient(base_zyx, axis=1)
    n_t = np.transpose(n_zyx_slab, (1, 2, 3, 0))
    nw = np.einsum("ijwk,k->ijw", n_t, e_w)
    n_t = n_t * np.where(nw >= 0.0, 1.0, -1.0)[..., None]
    nw_safe = np.maximum(np.abs(nw), 0.24)
    su = np.clip(-np.einsum("ijwk,ijk->ijw", n_t, du) / nw_safe, -slope_clip, slope_clip).astype(np.float32)
    sv = np.clip(-np.einsum("ijwk,ijk->ijw", n_t, dv) / nw_safe, -slope_clip, slope_clip).astype(np.float32)
    coh = np.clip(np.abs(np.einsum("ijwk,k->ijw", n_t, e_w)), 0.15, 1.0).astype(np.float32)
    return su, sv, coh


def _huber(diff: torch.Tensor, delta: float = 2.0) -> torch.Tensor:
    ad = diff.abs()
    return torch.where(ad <= delta, 0.5 * ad * ad / delta, ad - 0.5 * delta)


def solve_1d_dp(
    unary: torch.Tensor,
    slope: torch.Tensor,
    coh: torch.Tensor,
    w0: torch.Tensor | None = None,
    w1: torch.Tensor | None = None,
    extra_bias: torch.Tensor | None = None,
    *,
    pair_quad: float = 0.14,
    pair_slope: float = 0.55,
    huber_delta: float = 2.0,
    max_step: int = 3,
    return_marginals: bool = False,
) -> torch.Tensor | tuple[torch.Tensor, torch.Tensor]:
    """Exact batched 1D forward-backward dynamic program (CPU & CUDA)."""
    B, L, W = unary.shape
    device = unary.device
    u_eff = unary if extra_bias is None else (unary + extra_bias)
    INF = 1e9
    fwd = torch.full((B, L, W), INF, dtype=torch.float32, device=device)
    bk = torch.zeros((B, L, W), dtype=torch.int16, device=device)
    b_idx = torch.arange(B, device=device)
    if w0 is None:
        fwd[:, 0, :] = u_eff[:, 0, :]
    else:
        fwd[b_idx, 0, w0] = u_eff[b_idx, 0, w0]
    w_ar = torch.arange(W, dtype=torch.int16, device=device)

    for t in range(1, L):
        prev = fwd[:, t - 1]
        cur = torch.full((B, W), INF, dtype=torch.float32, device=device)
        b_t = torch.zeros((B, W), dtype=torch.int16, device=device)
        for dw in range(-max_step, max_step + 1):
            ss = slice(max(0, -dw), min(W, W - dw))
            sd = slice(max(0, dw), min(W, W + dw))
            pred = 0.5 * (slope[:, t - 1, ss] + slope[:, t, sd])
            c = 0.5 * (coh[:, t - 1, ss] + coh[:, t, sd])
            cand = prev[:, ss] + pair_quad * (dw * dw) + pair_slope * c * _huber(dw - pred, huber_delta) + u_eff[:, t, sd]
            better = cand < cur[:, sd]
            cur[:, sd] = torch.where(better, cand, cur[:, sd])
            b_t[:, sd] = torch.where(better, w_ar[ss].unsqueeze(0), b_t[:, sd])
        fwd[:, t] = cur
        bk[:, t] = b_t

    paths = torch.zeros((B, L), dtype=torch.long, device=device)
    cur_w = fwd[:, L - 1].argmin(dim=1) if w1 is None else w1.clone()
    paths[:, L - 1] = cur_w
    for t in range(L - 1, 0, -1):
        cur_w = bk[b_idx, t, cur_w].long()
        paths[:, t - 1] = cur_w
    if not return_marginals:
        return paths.float()

    bwd = torch.full((B, L, W), INF, dtype=torch.float32, device=device)
    if w1 is None:
        bwd[:, L - 1, :] = 0.0
    else:
        bwd[b_idx, L - 1, w1] = 0.0
    for t in range(L - 2, -1, -1):
        nxt = bwd[:, t + 1]
        cur = torch.full((B, W), INF, dtype=torch.float32, device=device)
        for dw in range(-max_step, max_step + 1):
            ss = slice(max(0, -dw), min(W, W - dw))
            sd = slice(max(0, dw), min(W, W + dw))
            pred = 0.5 * (slope[:, t, ss] + slope[:, t + 1, sd])
            c = 0.5 * (coh[:, t, ss] + coh[:, t + 1, sd])
            cand = nxt[:, sd] + pair_quad * (dw * dw) + pair_slope * c * _huber(dw - pred, huber_delta) + u_eff[:, t + 1, sd]
            cur[:, ss] = torch.minimum(cur[:, ss], cand)
        bwd[:, t] = cur
    return paths.float(), (fwd + bwd)


def solve_2d_subvoxel(
    unary_np: np.ndarray,
    su_np: np.ndarray,
    sv_np: np.ndarray,
    coh_np: np.ndarray,
    wl_f: np.ndarray,
    wr_f: np.ndarray,
    *,
    device: torch.device | str = "cpu",
    cfg: SheetLockConfig | None = None,
) -> np.ndarray:
    """Run alternating 2D Huber coordinate-DP + parabolic sub-voxel refinement with exact edge pinning."""
    c = cfg or SheetLockConfig()
    dev = torch.device(device)
    u_t = torch.from_numpy(np.asarray(unary_np, dtype=np.float32)).to(dev)
    su_t = torch.from_numpy(np.asarray(su_np, dtype=np.float32)).to(dev)
    sv_t = torch.from_numpy(np.asarray(sv_np, dtype=np.float32)).to(dev)
    c_t = torch.from_numpy(np.asarray(coh_np, dtype=np.float32)).to(dev)
    nu, nv, nw = u_t.shape
    wl_i = torch.from_numpy(np.asarray(wl_f, dtype=np.float32)).to(dev).round().long().clamp(0, nw - 1)
    wr_i = torch.from_numpy(np.asarray(wr_f, dtype=np.float32)).to(dev).round().long().clamp(0, nw - 1)

    dp_kw = dict(pair_quad=c.pair_quad, pair_slope=c.pair_slope, huber_delta=c.huber_delta, max_step=c.max_step)
    cur = solve_1d_dp(u_t, sv_t, c_t, wl_i, wr_i, **dp_kw)
    assert isinstance(cur, torch.Tensor)
    wg = torch.arange(nw, dtype=torch.float32, device=dev).view(1, 1, nw)
    u_idx = torch.arange(nu, device=dev)
    v_idx = torch.arange(nv, device=dev)
    u_col = u_t[:, 1:-1, :].permute(1, 0, 2).contiguous()
    su_col = su_t[:, 1:-1, :].permute(1, 0, 2).contiguous()
    c_col = c_t[:, 1:-1, :].permute(1, 0, 2).contiguous()
    last_bias: torch.Tensor | None = None

    for _ in range(c.n_iters):
        ci = cur.round().long().clamp(0, nw - 1)
        sv_c = sv_t[u_idx[:, None], v_idx[None, :], ci]
        w_ref_col = (0.45 * (cur[:, :-2] + sv_c[:, :-2]) + 0.45 * (cur[:, 2:] - sv_c[:, 2:]) + 0.10 * cur[:, 1:-1]).T
        col_sol = solve_1d_dp(
            u_col,
            su_col,
            c_col,
            None,
            None,
            extra_bias=c.ortho_bias * _huber(wg - w_ref_col.unsqueeze(-1), c.huber_delta),
            **dp_kw,
        )
        assert isinstance(col_sol, torch.Tensor)
        cur[:, 1:-1] = col_sol.T

        ci = cur.round().long().clamp(0, nw - 1)
        su_c = su_t[u_idx[:, None], v_idx[None, :], ci]
        w_ref_row = torch.empty_like(cur)
        w_ref_row[0] = cur[1] - su_c[1]
        w_ref_row[-1] = cur[-2] + su_c[-2]
        w_ref_row[1:-1] = 0.5 * ((cur[:-2] + su_c[:-2]) + (cur[2:] - su_c[2:]))
        last_bias = c.ortho_bias * _huber(wg - w_ref_row.unsqueeze(-1), c.huber_delta)
        row_sol = solve_1d_dp(u_t, sv_t, c_t, wl_i, wr_i, extra_bias=last_bias, **dp_kw)
        assert isinstance(row_sol, torch.Tensor)
        cur = row_sol

    _, marg = solve_1d_dp(u_t, sv_t, c_t, wl_i, wr_i, extra_bias=last_bias, return_marginals=True, **dp_kw)
    w_int = cur.cpu().numpy()
    mnp = marg.cpu().numpy()
    out = w_int.astype(np.float32).copy()
    wi = np.clip(np.round(w_int).astype(int), 1, nw - 2)
    ug, vg = np.meshgrid(np.arange(nu), np.arange(nv), indexing="ij")
    em, e0, ep = mnp[ug, vg, wi - 1], mnp[ug, vg, wi], mnp[ug, vg, wi + 1]
    den = em - 2.0 * e0 + ep
    delta = np.clip(np.where(den > 1e-4, 0.5 * (em - ep) / np.maximum(den, 1e-4), 0.0), -0.5, 0.5)
    out[:, 1:-1] = wi[:, 1:-1] + delta[:, 1:-1]
    out[:, 0] = np.asarray(wl_f, dtype=np.float32)
    out[:, -1] = np.asarray(wr_f, dtype=np.float32)
    return out


def bridge_two_edges(
    left_zyx: np.ndarray,
    right_zyx: np.ndarray,
    volume: Any,
    model: torch.nn.Module,
    device: torch.device,
    *,
    nv: int = 25,
    voxel_um: float = 9.36,
    snap_offsheet_anchors: bool | None = None,
    max_risk: float | None = None,
    cfg: SheetLockConfig | None = None,
) -> BridgeResult:
    """Zero-leakage two-edge SheetLock-2D bridge over a single metrology-calibrated ``192^3`` WSM cube."""
    c = cfg or SheetLockConfig()
    left = np.asarray(left_zyx, dtype=np.float32)
    right = np.asarray(right_zyx, dtype=np.float32)
    nu = left.shape[0]
    half_w = c.half_w
    nw = 2 * half_w + 1

    frame = build_anchor_only_frame(left, right, nv)
    wl_f = np.clip(frame.wl + half_w, 2.0, nw - 3.0).astype(np.float32)
    wr_f = np.clip(frame.wr + half_w, 2.0, nw - 3.0).astype(np.float32)

    side_nat = native_cube_side(voxel_um, cube_side=c.cube_side)
    z0 = max(0, min(volume.shape[0] - side_nat, int(round(float(frame.center[0]))) - side_nat // 2))
    y0 = max(0, min(volume.shape[1] - side_nat, int(round(float(frame.center[1]))) - side_nat // 2))
    x0 = max(0, min(volume.shape[2] - side_nat, int(round(float(frame.center[2]))) - side_nat // 2))
    origin_nat = np.array([z0, y0, x0], dtype=np.float32)

    cube_nat = volume.read_cube(z0, y0, x0, side_nat, side_nat, side_nat)
    cal = prepare_calibrated_cube(cube_nat, origin_nat, voxel_um=voxel_um, device=device, cube_side=c.cube_side)
    enc = encode_wsm_cube(model, cal.cube_192, device)

    w_offs = np.arange(-half_w, half_w + 1, dtype=np.float32)
    samp_nat = frame.base_zyx[:, :, None, :] + w_offs[None, None, :, None] * frame.e_w[None, None, None, :] - origin_nat

    do_snap = (abs(float(voxel_um) - 9.36) > 0.25) if snap_offsheet_anchors is None else bool(snap_offsheet_anchors)
    if do_snap:
        b0 = sample_wsm_volume(enc["band_p"], samp_nat * cal.scale_nat_to_192, device)[0].cpu().numpy()
        dw_l, dw_r = estimate_border_anchor_offsets(b0, wl_f, wr_f)
    else:
        dw_l, dw_r = 0.0, 0.0

    t_v_np = np.linspace(0.0, 1.0, nv, dtype=np.float32)[None, :, None]
    dw_field = (1.0 - t_v_np) * dw_l + t_v_np * dw_r
    samp_wsm = (samp_nat + dw_field[..., None] * frame.e_w[None, None, None, :]) * cal.scale_nat_to_192

    b_slab = sample_wsm_volume(enc["band_p"], samp_wsm, device)[0].cpu().numpy()
    n_slab = sample_wsm_volume(enc["normal_zyx"], samp_wsm, device).cpu().numpy()
    e_slab = F.normalize(sample_wsm_volume(enc["embedding"], samp_wsm, device), dim=0, eps=1e-6)
    p_slab = sample_wsm_volume(enc["phase"], samp_wsm, device)[0]

    dec_unp, dec_pin, dec_lr_diff = decode_wsm_two_edge_barycentric(
        model,
        enc,
        frame.base_zyx,
        left,
        right,
        frame.e_w,
        origin_nat,
        cal.scale_nat_to_192,
        device,
        dw_l=dw_l,
        dw_r=dw_r,
    )
    w_dec = np.clip(((dec_unp - frame.base_zyx) @ frame.e_w) + half_w, 0.0, nw - 1.0).astype(np.float32)

    u_ar = torch.arange(nu, device=device)
    wl_t = torch.from_numpy(wl_f).to(device).round().long().clamp(0, nw - 1)
    wr_t = torch.from_numpy(wr_f).to(device).round().long().clamp(0, nw - 1)
    e_l = e_slab[:, u_ar, 0, wl_t]
    e_r = e_slab[:, u_ar, nv - 1, wr_t]
    p_l = p_slab[u_ar, 0, wl_t]
    p_r = p_slab[u_ar, nv - 1, wr_t]
    t_v = torch.linspace(0.0, 1.0, nv, device=device).view(1, 1, nv, 1)
    e_glob = F.normalize(e_l.mean(dim=1) + e_r.mean(dim=1), dim=0, eps=1e-6).view(32, 1, 1, 1)
    e_ref = F.normalize(0.55 * ((1.0 - t_v) * e_l[:, :, None, None] + t_v * e_r[:, :, None, None]) + 0.45 * e_glob, dim=0, eps=1e-6)
    cos_sim = (e_slab * e_ref).sum(dim=0).cpu().numpy()
    p_ref = (1.0 - t_v[0, 0, :, 0])[None, :, None] * p_l[:, None, None] + t_v[0, 0, :, 0][None, :, None] * p_r[:, None, None]
    dphi = (p_slab - p_ref).abs().clamp(0.0, 3.0).cpu().numpy()

    su_w, sv_w, c_w = wsm_normals_to_slopes(n_slab, frame.base_zyx, frame.e_w, slope_clip=c.slope_clip)
    u_lock = (-c.w_band * b_slab + c.w_cos * (1.0 - cos_sim) + c.w_dphi * (dphi ** 2)).astype(np.float32)
    w_sub = solve_2d_subvoxel(u_lock, su_w, sv_w, c_w, wl_f, wr_f, device=device, cfg=c)

    dec_trust = float(np.clip(1.0 - (dec_lr_diff - c.dec_trust_lo) / c.dec_trust_span, c.dec_trust_min, 1.0))
    wg_np = np.arange(nw, dtype=np.float32)[None, None, :]
    dd = np.abs(wg_np - w_dec[:, :, None])
    u_hyb = (u_lock + (c.w_hybrid_dec * dec_trust) * np.where(dd <= c.huber_delta, 0.25 * dd * dd, dd - 0.5 * c.huber_delta)).astype(np.float32)
    w_hyb = solve_2d_subvoxel(u_hyb, su_w, sv_w, c_w, wl_f, wr_f, device=device, cfg=c)

    dphi_lr = float((p_l - p_r).abs().mean().item())
    risk_score, disagree = compute_disagreement_risk(w_sub, w_dec, dec_lr_diff_p90=dec_lr_diff, dphi_lr_mean=dphi_lr, use_single_feature=True)
    risk = RiskEvaluation(
        risk_score=risk_score,
        accepted=decide_abstention(risk_score, max_risk),
        graph_dec_disagree_p90=disagree,
        dec_lr_diff_p90=dec_lr_diff,
        dphi_lr_mean=dphi_lr,
    )

    v_frac = np.linspace(0.0, 1.0, nv, dtype=np.float32)[None, :]
    w_lin = np.clip((1.0 - v_frac) * wl_f[:, None] + v_frac * wr_f[:, None], 0.0, nw - 1.0)
    lin_zyx = (frame.base_zyx + (w_lin - half_w)[..., None] * frame.e_w[None, None, :]).astype(np.float32)
    sl_sub_zyx = (frame.base_zyx + (w_sub - half_w)[..., None] * frame.e_w[None, None, :]).astype(np.float32)
    sl_hyb_zyx = (frame.base_zyx + (w_hyb - half_w)[..., None] * frame.e_w[None, None, :]).astype(np.float32)
    sl_sub_zyx[:, 0, :] = left
    sl_sub_zyx[:, -1, :] = right
    sl_hyb_zyx[:, 0, :] = left
    sl_hyb_zyx[:, -1, :] = right

    return BridgeResult(
        sheetlock_hybrid_zyx=sl_hyb_zyx,
        sheetlock_subvoxel_zyx=sl_sub_zyx,
        decoder_pinned_zyx=dec_pin,
        decoder_unpinned_zyx=dec_unp,
        linear_zyx=lin_zyx,
        risk=risk,
        seam_error_hybrid_vox=measure_boundary_seam_error(sl_hyb_zyx, left, right),
        seam_error_decoder_pinned_vox=measure_boundary_seam_error(dec_pin, left, right),
        seam_error_decoder_unpinned_vox=measure_boundary_seam_error(dec_unp, left, right),
        dw_left_vox=dw_l,
        dw_right_vox=dw_r,
        e_w=frame.e_w,
    )


def bridge_wide_corridor(
    left_zyx: np.ndarray,
    right_zyx: np.ndarray,
    volume: Any,
    model: torch.nn.Module,
    device: torch.device,
    *,
    nv: int = 49,
    voxel_um: float = 9.36,
    cfg: SheetLockConfig | None = None,
) -> tuple[np.ndarray, float]:
    """Bridge wide ``180-260 vox`` gaps using 2 overlapping ``192^3`` WSM cubes blended into one 2D solve."""
    c = cfg or SheetLockConfig()
    left = np.asarray(left_zyx, dtype=np.float32)
    right = np.asarray(right_zyx, dtype=np.float32)
    nu = left.shape[0]
    half_w = c.half_w
    nw = 2 * half_w + 1
    side_nat = native_cube_side(voxel_um, cube_side=c.cube_side)

    frame = build_anchor_only_frame(left, right, nv)
    wl_f = np.clip(frame.wl + half_w, 2.0, nw - 3.0).astype(np.float32)
    wr_f = np.clip(frame.wr + half_w, 2.0, nw - 3.0).astype(np.float32)
    w_offs = np.arange(-half_w, half_w + 1, dtype=np.float32)
    pts_world = frame.base_zyx[:, :, None, :] + w_offs[None, None, :, None] * frame.e_w[None, None, None, :]

    c1 = frame.base_zyx[nu // 2, nv // 4]
    c2 = frame.base_zyx[nu // 2, (3 * nv) // 4]
    u_blend = np.zeros((nu, nv, nw), dtype=np.float32)
    n_blend = np.zeros((3, nu, nv, nw), dtype=np.float32)
    w_sum = np.zeros((nu, nv, nw), dtype=np.float32)
    u_ar = torch.arange(nu, device=device)
    wl_t = torch.from_numpy(wl_f).to(device).round().long().clamp(0, nw - 1)
    wr_t = torch.from_numpy(wr_f).to(device).round().long().clamp(0, nw - 1)

    for ci_idx, ck in enumerate((c1, c2)):
        z0 = max(0, min(volume.shape[0] - side_nat, int(round(float(ck[0]))) - side_nat // 2))
        y0 = max(0, min(volume.shape[1] - side_nat, int(round(float(ck[1]))) - side_nat // 2))
        x0 = max(0, min(volume.shape[2] - side_nat, int(round(float(ck[2]))) - side_nat // 2))
        origin_nat = np.array([z0, y0, x0], dtype=np.float32)
        cube_nat = volume.read_cube(z0, y0, x0, side_nat, side_nat, side_nat)
        cal = prepare_calibrated_cube(cube_nat, origin_nat, voxel_um=voxel_um, device=device, cube_side=c.cube_side)
        enc = encode_wsm_cube(model, cal.cube_192, device)

        loc = (pts_world - origin_nat) * cal.scale_nat_to_192
        dist_wall = np.minimum.reduce(
            [loc[..., 0], c.cube_side - 1 - loc[..., 0], loc[..., 1], c.cube_side - 1 - loc[..., 1], loc[..., 2], c.cube_side - 1 - loc[..., 2]]
        )
        wt = np.clip((dist_wall - 4.0) / 16.0, 0.0, 1.0).astype(np.float32)
        loc_c = np.clip(loc, 0.0, c.cube_side - 1.0)
        b_s = sample_wsm_volume(enc["band_p"], loc_c, device)[0].cpu().numpy()
        n_s = sample_wsm_volume(enc["normal_zyx"], loc_c, device).cpu().numpy()
        e_s = F.normalize(sample_wsm_volume(enc["embedding"], loc_c, device), dim=0, eps=1e-6)
        p_s = sample_wsm_volume(enc["phase"], loc_c, device)[0]

        if ci_idx == 0:
            ea, pa = e_s[:, u_ar, 0, wl_t], p_s[u_ar, 0, wl_t]
        else:
            ea, pa = e_s[:, u_ar, nv - 1, wr_t], p_s[u_ar, nv - 1, wr_t]
        eg = F.normalize(ea.mean(dim=1), dim=0, eps=1e-6).view(32, 1, 1, 1)
        er = F.normalize(0.55 * ea[:, :, None, None] + 0.45 * eg, dim=0, eps=1e-6)
        cos_k = (e_s * er).sum(dim=0).cpu().numpy()
        dphi_k = (p_s - pa[:, None, None]).abs().clamp(0.0, 3.0).cpu().numpy()
        uk = (-c.w_band * b_s + c.w_cos * (1.0 - cos_k) + c.w_dphi * (dphi_k ** 2)).astype(np.float32)
        u_blend += wt * uk
        n_blend += wt[None] * n_s
        w_sum += wt

    w_safe = np.maximum(w_sum, 1e-4)
    u_glob = (u_blend / w_safe).astype(np.float32)
    n_glob = (n_blend / w_safe[None]).astype(np.float32)
    su, sv, coh = wsm_normals_to_slopes(n_glob, frame.base_zyx, frame.e_w, slope_clip=c.slope_clip)
    w_pred = solve_2d_subvoxel(u_glob, su, sv, coh, wl_f, wr_f, device=device, cfg=c)
    pred = (frame.base_zyx + (w_pred - half_w)[..., None] * frame.e_w[None, None, :]).astype(np.float32)
    pred[:, 0, :] = left
    pred[:, -1, :] = right
    return pred, measure_boundary_seam_error(pred, left, right)
