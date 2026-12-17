"""Strict pinned loader and barycentric decoder wrapper for official AtlasSurfaceModel (WSM)."""
from __future__ import annotations

import math
import os
import sys
from pathlib import Path
from typing import Any

import numpy as np
import torch
import torch.nn.functional as F
from scipy.interpolate import LinearNDInterpolator
from scipy.spatial import cKDTree

from sheetlock2d.anchors import pin_surface_edges_residual
from sheetlock2d.provenance import PINNED_UPSTREAM, verify_sha256


def resolve_wsm_checkpoint(
    ckpt_path: str | Path | None = None,
    *,
    verify_hash: bool = True,
) -> Path:
    """Locate or download the pinned ``atlas_joint_192_v4_step9000.pt`` checkpoint and verify SHA-256."""
    info = PINNED_UPSTREAM["winding_surface_model"]
    if ckpt_path is not None:
        p = Path(ckpt_path)
        if not p.exists():
            raise FileNotFoundError(f"WSM checkpoint not found: {p}")
    else:
        from huggingface_hub import hf_hub_download

        p = Path(
            hf_hub_download(
                repo_id=info["hf_repo"],
                filename=info["filename"],
                revision=info["revision"],
            )
        )
    if verify_hash:
        verify_sha256(p, info["sha256"])
    return p


def _ensure_villa_importable(villa_root: str | Path | None = None) -> None:
    """Ensure ``dinovol_2`` and ``vesuvius`` from ScrollPrize/villa are on ``sys.path``."""
    candidates: list[Path] = []
    if villa_root is not None:
        candidates.append(Path(villa_root))
    env_root = os.environ.get("VILLA_ROOT")
    if env_root:
        candidates.append(Path(env_root))
    candidates.append(Path.cwd() / "villa")
    for root in candidates:
        for sub in (root / "dinovol", root / "vesuvius" / "src"):
            if sub.is_dir() and str(sub) not in sys.path:
                sys.path.insert(0, str(sub))


def load_atlas_surface_model(
    ckpt_path: str | Path | None = None,
    *,
    device: torch.device | str | None = None,
    villa_root: str | Path | None = None,
    verify_hash: bool = True,
) -> tuple[torch.nn.Module, torch.device]:
    """Load official ``AtlasSurfaceModel`` with ``strict=True`` and EMA weights applied."""
    _ensure_villa_importable(villa_root)
    dev = torch.device(device) if device is not None else torch.device("cuda" if torch.cuda.is_available() else "cpu")

    import vesuvius.neural_tracing.winding_models.atlas_winding.atlas_mini_h as amh

    # Use PyTorch native SDPA FlashAttention on CUDA and math fallback on CPU (no external flash_attn required).
    amh.BACKBONE["attention_backend"] = "flash" if dev.type == "cuda" else "math"
    from vesuvius.neural_tracing.winding_models.atlas_surface.model import AtlasSurfaceModel

    ckpt_p = resolve_wsm_checkpoint(ckpt_path, verify_hash=verify_hash)
    if dev.type == "cuda":
        torch.backends.cuda.matmul.allow_tf32 = True
        torch.backends.cudnn.allow_tf32 = True

    ckpt = torch.load(ckpt_p, map_location="cpu", weights_only=False)
    raw_sd = {k.replace("_orig_mod.", ""): v for k, v in ckpt["model"].items()}
    meta: dict[str, Any] = {}
    if isinstance(ckpt.get("args"), dict):
        meta.update(ckpt["args"])
    if isinstance(ckpt.get("cfg"), dict):
        meta.update(ckpt["cfg"])

    n_uv = int(raw_sd["uv_query"].shape[1])
    cg = int(meta.get("coarse_grid", round(math.sqrt(n_uv))))
    fg = int(meta.get("fine_grid", (cg - 1) * 2 + 1))
    dim = int(meta.get("surface_dim", meta.get("dim", raw_sd["uv_query"].shape[-1])))
    heads = int(meta.get("surface_heads", meta.get("heads", 8 if dim == 256 else max(1, dim // 32))))
    nl = int(
        meta.get(
            "surface_layers",
            meta.get("num_layers", len({int(k.split(".")[1]) for k in raw_sd if k.startswith("blocks.")}) or 4),
        )
    )
    rc = int(meta.get("refine_channels", raw_sd["refine_delta.0.weight"].shape[1]))
    dils = (
        tuple(int(d) for d in meta["refine_dilations"])
        if meta.get("refine_dilations") is not None
        else (1,) * (len({int(k.split(".")[2]) for k in raw_sd if k.startswith("refiners.0.") and ".net." in k}) or 3)
    )

    kwargs: dict[str, Any] = {
        "winding_ckpt": None,
        "dim": dim,
        "heads": heads,
        "num_layers": nl,
        "coarse_grid": cg,
        "fine_grid": fg,
        "spacing": float(meta.get("spacing", 4.0)),
        "refine_channels": rc,
        "refine_dilations": dils,
        "use_local_normal_input": bool(meta.get("use_local_normal_input", False)),
        "use_local_refine_frame": bool(meta.get("use_local_refine_frame", False)),
        "detach_physical_heads_for_surface": bool(meta.get("detach_physical_heads_for_surface", False)),
        "use_pooled_kv_deformable": bool(meta.get("use_pooled_kv_deformable", False)),
        "use_cross_sheet_attn": bool(meta.get("use_cross_sheet_attn", False)),
        "cross_sheet_pool_grid": int(meta.get("cross_sheet_pool_grid", 5)),
        "coarse_span_scale": float(meta.get("coarse_span_scale", 1.0)),
        "embed_dim": int(meta.get("embed_dim", 32)),
        "half_res_winding_heads": bool(meta.get("half_res_winding_heads", False)),
        "token_refine_dilations": tuple(int(d) for d in meta.get("token_refine_dilations") or ()),
        "freeze_encoder": True,
        "pretrained_atlas": False,
    }
    if meta.get("refine_radii") is not None:
        kwargs["refine_radii"] = tuple(tuple(float(v) for v in r) for r in meta["refine_radii"])
    if meta.get("refine_caps") is not None:
        kwargs["refine_caps"] = tuple(float(v) for v in meta["refine_caps"])

    model = AtlasSurfaceModel(**kwargs)
    model.load_state_dict(raw_sd, strict=True)
    if isinstance(ckpt.get("ema"), dict):
        pmap = dict(model.named_parameters())
        for k, v in ckpt["ema"].items():
            kc = k.replace("_orig_mod.", "")
            if kc in pmap and pmap[kc].shape == v.shape:
                pmap[kc].data.copy_(v)
    return model.to(dev).eval(), dev


def encode_wsm_cube(model: torch.nn.Module, cube_192: torch.Tensor, device: torch.device) -> dict[str, torch.Tensor]:
    """Run ``model.encode_cube`` in BF16 on CUDA or FP32 on CPU."""
    x = cube_192.to(device=device, dtype=torch.float32)
    if x.ndim == 3:
        x = x.unsqueeze(0)
    with torch.no_grad():
        if device.type == "cuda":
            with torch.amp.autocast("cuda", dtype=torch.bfloat16):
                enc = model.encode_cube(x)
            torch.cuda.synchronize()
        else:
            enc = model.encode_cube(x)
    return enc


def sample_wsm_volume(vol_b: torch.Tensor, pts_192: np.ndarray, device: torch.device) -> torch.Tensor:
    """Trilinearly sample a ``(1, C, D, H, W)`` WSM tensor at ``pts_192`` (ZYX in ``[0, 191]``)."""
    gz = pts_192[..., 0] / 191.0 * 2.0 - 1.0
    gy = pts_192[..., 1] / 191.0 * 2.0 - 1.0
    gx = pts_192[..., 2] / 191.0 * 2.0 - 1.0
    grid = torch.from_numpy(np.stack([gx, gy, gz], axis=-1)[None].astype(np.float32)).to(device)
    return F.grid_sample(vol_b.float(), grid, mode="bilinear", padding_mode="border", align_corners=True)[0]


def decode_wsm_two_edge_barycentric(
    model: torch.nn.Module,
    enc: dict[str, torch.Tensor],
    base_zyx: np.ndarray,
    left_zyx: np.ndarray,
    right_zyx: np.ndarray,
    e_w: np.ndarray,
    origin_nat_zyx: np.ndarray,
    scale_nat_to_192: float,
    device: torch.device,
    *,
    dw_l: float = 0.0,
    dw_r: float = 0.0,
) -> tuple[np.ndarray, np.ndarray, float]:
    """Run official ``decode_windings`` from both edges with exact Delaunay barycentric resampling.

    Returns ``(dec_unpinned_zyx, dec_pinned_zyx, dec_lr_diff_p90)``.
    """
    nu, nv, _ = base_zyx.shape
    orig = np.asarray(origin_nat_zyx, dtype=np.float32)
    tu = base_zyx[-1, 0] - base_zyx[0, 0]
    tu = tu / max(float(np.linalg.norm(tu)), 1e-6)
    tv = base_zyx[nu // 2, -1] - base_zyx[nu // 2, 0]
    tv = tv - float(np.dot(tv, tu)) * tu
    tv = tv / max(float(np.linalg.norm(tv)), 1e-6)
    nn = np.cross(tu, tv)
    nn = nn / max(float(np.linalg.norm(nn)), 1e-6)
    if float(np.dot(nn, e_w)) < 0.0:
        nn = -nn
        tv = -tv
    fr = np.stack([tu, tv, nn], axis=0).astype(np.float32)

    al = np.clip((left_zyx[nu // 2] + float(dw_l) * e_w - orig) * scale_nat_to_192, 4.0, 187.0).astype(np.float32)
    ar = np.clip((right_zyx[nu // 2] + float(dw_r) * e_w - orig) * scale_nat_to_192, 4.0, 187.0).astype(np.float32)

    with torch.no_grad():
        b_idx = torch.zeros(2, dtype=torch.long, device=device)
        anchors_t = torch.from_numpy(np.stack([al, ar])).to(device)
        frames_t = torch.from_numpy(np.stack([fr, fr])).to(device)
        if device.type == "cuda":
            with torch.amp.autocast("cuda", dtype=torch.bfloat16):
                dec = model.decode_windings(enc, b_idx, anchors_t, frames_t)
        else:
            dec = model.decode_windings(enc, b_idx, anchors_t, frames_t)

    pts_all = dec["pts_33"].float().cpu().numpy() / float(scale_nat_to_192) + orig[None, None, None, :]
    c0 = base_zyx[nu // 2, nv // 2]
    b2d = np.stack([(base_zyx - c0) @ tu, (base_zyx - c0) @ tv], axis=-1).reshape(-1, 2)

    res: list[np.ndarray] = []
    for k in range(2):
        pk = pts_all[k].reshape(-1, 3)
        p2d = np.stack([(pk - c0) @ tu, (pk - c0) @ tv], axis=-1)
        interp = LinearNDInterpolator(p2d, pk)
        vals = interp(b2d)
        bad = ~np.isfinite(vals).all(axis=-1)
        if bad.any():
            _, nn_idx = cKDTree(p2d).query(b2d[bad], k=1)
            vals[bad] = pk[nn_idx]
        res.append(vals.reshape(nu, nv, 3).astype(np.float32))

    t_v = np.linspace(0.0, 1.0, nv, dtype=np.float32)[None, :, None]
    wb = t_v * t_v * (3.0 - 2.0 * t_v)
    dw_field = (1.0 - t_v) * float(dw_l) + t_v * float(dw_r)
    dec_unpinned = ((1.0 - wb) * res[0] + wb * res[1] - dw_field * e_w[None, None, :]).astype(np.float32)
    dec_pinned = pin_surface_edges_residual(dec_unpinned, left_zyx, right_zyx)
    dec_lr_diff = float(np.percentile(np.abs(((res[0] - res[1])[:, 1:-1, :]) @ e_w), 90))
    return dec_unpinned, dec_pinned, dec_lr_diff
