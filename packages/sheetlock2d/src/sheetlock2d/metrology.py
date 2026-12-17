"""Voxel-size metrology calibration, anchor pre-snapping, and label-free CT quality metrics."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import torch
import torch.nn.functional as F
from scipy.ndimage import gaussian_filter, map_coordinates

TARGET_WSM_UM: float = 9.36
WSM_CUBE_SIDE: int = 192


@dataclass(frozen=True)
class CalibratedCube:
    """Native CT cube resampled to WSM's canonical 9.36 um x 192^3 physical frame."""

    cube_192: torch.Tensor  # (1, 192, 192, 192) float32
    origin_nat_zyx: np.ndarray  # (3,) float32 native ZYX origin of the sampled cube
    side_nat: int  # Native voxel side length corresponding to 192 WSM voxels
    scale_nat_to_192: float  # Exact align_corners=True scale factor: 191.0 / (side_nat - 1)
    voxel_um: float


def native_cube_side(voxel_um: float, target_um: float = TARGET_WSM_UM, cube_side: int = WSM_CUBE_SIDE) -> int:
    """Compute native cube side length spanning the same physical FoV as ``cube_side`` at ``target_um``."""
    if voxel_um <= 0 or target_um <= 0:
        raise ValueError(f"Voxel sizes must be positive, got voxel_um={voxel_um}, target_um={target_um}")
    return max(16, int(round(float(cube_side) * float(target_um) / float(voxel_um))))


def scale_factor_nat_to_wsm(side_nat: int, cube_side: int = WSM_CUBE_SIDE) -> float:
    """Exact ``align_corners=True`` linear coordinate scale from ``[0, side_nat - 1]`` to ``[0, cube_side - 1]``."""
    if side_nat < 2 or cube_side < 2:
        raise ValueError(f"Cube sides must be >= 2, got side_nat={side_nat}, cube_side={cube_side}")
    return float(cube_side - 1) / float(side_nat - 1)


def nat_to_wsm_coords(pts_nat_zyx: np.ndarray, origin_nat_zyx: np.ndarray, scale: float) -> np.ndarray:
    """Convert native-volume ZYX coordinates to 192-cube local ZYX coordinates."""
    return (np.asarray(pts_nat_zyx, dtype=np.float32) - np.asarray(origin_nat_zyx, dtype=np.float32)) * np.float32(scale)


def wsm_to_nat_coords(pts_wsm_zyx: np.ndarray, origin_nat_zyx: np.ndarray, scale: float) -> np.ndarray:
    """Exact inverse of :func:`nat_to_wsm_coords`."""
    return np.asarray(pts_wsm_zyx, dtype=np.float32) / np.float32(scale) + np.asarray(origin_nat_zyx, dtype=np.float32)


def prepare_calibrated_cube(
    cube_nat: np.ndarray,
    origin_nat_zyx: np.ndarray,
    voxel_um: float,
    device: torch.device | str = "cpu",
    *,
    fill_masked_zeros: bool = True,
    target_um: float = TARGET_WSM_UM,
    cube_side: int = WSM_CUBE_SIDE,
) -> CalibratedCube:
    """Fill hard-zero scroll-mask voxels (optional) and resample to ``cube_side^3`` at ``target_um``."""
    arr = np.asarray(cube_nat, dtype=np.float32)
    if arr.ndim != 3 or not (arr.shape[0] == arr.shape[1] == arr.shape[2]):
        raise ValueError(f"Expected cubic 3D CT array, got shape {arr.shape}")
    side_nat = int(arr.shape[0])
    scale = scale_factor_nat_to_wsm(side_nat, cube_side=cube_side)

    if fill_masked_zeros:
        nz = arr[arr > 0]
        if nz.size > 0 and nz.size < arr.size:
            med = float(np.median(nz))
            arr = np.where(arr > 0, arr, med).astype(np.float32)

    t = torch.from_numpy(arr)[None, None].to(device=device, dtype=torch.float32)
    if side_nat != cube_side:
        cube_192 = F.interpolate(t, size=(cube_side, cube_side, cube_side), mode="trilinear", align_corners=True)[0]
    else:
        cube_192 = t[0]

    return CalibratedCube(
        cube_192=cube_192,
        origin_nat_zyx=np.asarray(origin_nat_zyx, dtype=np.float32).reshape(3),
        side_nat=side_nat,
        scale_nat_to_192=scale,
        voxel_um=float(voxel_um),
    )


def estimate_border_anchor_offsets(
    band_slab: np.ndarray,
    wl_f: np.ndarray,
    wr_f: np.ndarray,
    *,
    search_radius: int = 4,
    min_band_prob: float = 0.20,
    clip_vox: float = 3.5,
    min_votes: int = 4,
) -> tuple[float, float]:
    """Estimate smooth left/right normal offsets (voxels) snapping visible borders onto local WSM crests.

    Reads ONLY the two visible boundary columns (``v = 0`` and ``v = NV - 1``) — zero interior access.
    """
    nu, nv, nw = band_slab.shape
    offs_l: list[float] = []
    offs_r: list[float] = []
    for u in range(nu):
        for vi, wa, bucket in ((0, float(wl_f[u]), offs_l), (nv - 1, float(wr_f[u]), offs_r)):
            wi = int(round(wa))
            lo = max(0, wi - search_radius)
            hi = min(nw, wi + search_radius + 1)
            seg = band_slab[u, vi, lo:hi]
            if seg.size > 0 and float(seg.max()) > min_band_prob:
                bucket.append(float(lo + int(np.argmax(seg))) - wa)
    dw_l = float(np.clip(np.median(offs_l), -clip_vox, clip_vox)) if len(offs_l) >= min_votes else 0.0
    dw_r = float(np.clip(np.median(offs_r), -clip_vox, clip_vox)) if len(offs_r) >= min_votes else 0.0
    return dw_l, dw_r


def compute_label_free_ct_metrics(
    cube_nat: np.ndarray,
    origin_nat_zyx: np.ndarray,
    pred_zyx: np.ndarray,
    e_w: np.ndarray,
    *,
    flank_offset_vox: float = 4.0,
) -> dict[str, float]:
    """Compute label-free CT-grounded sheet quality metrics.

    Returns:
        ``snr_sheet``: Normal-flank sheet contrast ``(I_surf - min(I_plus, I_minus)) / sigma_cube``.
        ``air_cut``: Fraction of interior surface vertices falling below the cube's non-zero 35th percentile.
        ``fiber_aniso``: Mean 2D in-plane structure-tensor coherence of the rendered surface CT texture.
    """
    cube = np.asarray(cube_nat, dtype=np.float32)
    nz = cube[cube > 0]
    if nz.size < 16:
        return {"snr_sheet": float("nan"), "air_cut": float("nan"), "fiber_aniso": float("nan")}
    p35_air = float(np.percentile(nz, 35))
    sigma_cube = max(float(nz.std()), 1e-3)

    nu, nv, _ = pred_zyx.shape
    interior = pred_zyx[:, 1:-1, :] if nv > 2 else pred_zyx
    pts = interior - np.asarray(origin_nat_zyx, dtype=np.float32)[None, None, :]
    ew = np.asarray(e_w, dtype=np.float32)
    ew = ew / max(float(np.linalg.norm(ew)), 1e-8)

    def _sample(p: np.ndarray) -> np.ndarray:
        return map_coordinates(
            cube, [p[..., 0].ravel(), p[..., 1].ravel(), p[..., 2].ravel()], order=1, mode="nearest"
        ).reshape(p.shape[0], p.shape[1])

    val0 = _sample(pts)
    vp = _sample(pts + float(flank_offset_vox) * ew[None, None, :])
    vm = _sample(pts - float(flank_offset_vox) * ew[None, None, :])
    snr_sheet = float(np.mean(val0 - np.minimum(vp, vm)) / sigma_cube)
    air_cut = float(np.mean(val0 < p35_air))

    sm = gaussian_filter(val0, sigma=0.8)
    gx, gy = np.gradient(sm)
    jxx = gaussian_filter(gx * gx, sigma=1.5)
    jyy = gaussian_filter(gy * gy, sigma=1.5)
    jxy = gaussian_filter(gx * gy, sigma=1.5)
    tr = jxx + jyy + 1e-6
    diff = np.sqrt((jxx - jyy) ** 2 + 4.0 * jxy * jxy)
    aniso = float(np.mean((diff / tr) ** 2))
    return {
        "snr_sheet": round(snr_sheet, 4),
        "air_cut": round(air_cut, 4),
        "fiber_aniso": round(aniso, 4),
    }
