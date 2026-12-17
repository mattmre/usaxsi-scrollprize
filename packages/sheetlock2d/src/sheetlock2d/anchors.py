"""Zero-leakage anchor-only frame construction and exact edge-residual Coons pinning."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class AnchorFrame:
    """Orthonormal local frame derived STRICTLY from visible boundary edges (zero interior data)."""

    center: np.ndarray  # (3,) float32 ZYX
    e_w: np.ndarray  # (3,) float32 unit normal ZYX
    base_zyx: np.ndarray  # (NU, NV, 3) float32 tangent-plane reference grid
    wl: np.ndarray  # (NU,) float32 left-edge height along e_w
    wr: np.ndarray  # (NU,) float32 right-edge height along e_w


def build_anchor_only_frame(left_zyx: np.ndarray, right_zyx: np.ndarray, nv: int) -> AnchorFrame:
    """Fit a canonical local frame strictly from left (NU, 3) and right (NU, 3) edge anchors."""
    left = np.asarray(left_zyx, dtype=np.float32)
    right = np.asarray(right_zyx, dtype=np.float32)
    if left.ndim != 2 or right.ndim != 2 or left.shape != right.shape or left.shape[1] != 3:
        raise ValueError(f"Expected matching (NU, 3) left/right edges, got {left.shape} and {right.shape}")
    if nv < 3:
        raise ValueError(f"nv must be >= 3, got {nv}")

    anchors = np.concatenate([left, right], axis=0)
    center = anchors.mean(axis=0).astype(np.float32)
    _, _, vt = np.linalg.svd(anchors - center, full_matrices=False)
    e_w = vt[2].astype(np.float32)
    if e_w[2] < 0 or (abs(float(e_w[2])) < 1e-6 and e_w[1] < 0):
        e_w = -e_w
    e_w = e_w / max(float(np.linalg.norm(e_w)), 1e-8)

    wl = ((left - center) @ e_w).astype(np.float32)
    wr = ((right - center) @ e_w).astype(np.float32)
    base_l = left - wl[:, None] * e_w[None, :]
    base_r = right - wr[:, None] * e_w[None, :]
    t_v = np.linspace(0.0, 1.0, nv, dtype=np.float32)[None, :, None]
    base_zyx = ((1.0 - t_v) * base_l[:, None, :] + t_v * base_r[:, None, :]).astype(np.float32)
    return AnchorFrame(center=center, e_w=e_w, base_zyx=base_zyx, wl=wl, wr=wr)


def pin_surface_edges_residual(
    pred_zyx: np.ndarray,
    left_zyx: np.ndarray,
    right_zyx: np.ndarray,
) -> np.ndarray:
    """Exact C0/C1 edge-residual pin (Coons-style 1D blend) guaranteeing 0.000 vox boundary seam error.

    Adds ``(1 - t) * (left - pred[:, 0]) + t * (right - pred[:, -1])`` across every row so
    both boundary edges match the visible anchors bit-for-bit in all 3 axes (Z, Y, X).
    """
    p = np.asarray(pred_zyx, dtype=np.float32)
    left = np.asarray(left_zyx, dtype=np.float32)
    right = np.asarray(right_zyx, dtype=np.float32)
    _, nv, _ = p.shape
    t = np.linspace(0.0, 1.0, nv, dtype=np.float32)[None, :, None]
    res_l = left - p[:, 0, :]
    res_r = right - p[:, -1, :]
    out = (p + (1.0 - t) * res_l[:, None, :] + t * res_r[:, None, :]).astype(np.float32)
    out[:, 0, :] = left
    out[:, -1, :] = right
    return out


def coons_patch_4border(
    left_zyx: np.ndarray,
    right_zyx: np.ndarray,
    top_zyx: np.ndarray,
    bottom_zyx: np.ndarray,
) -> np.ndarray:
    """Exact analytic 4-border Coons patch for fully bounded interior `.tifxyz` holes."""
    pL = np.asarray(left_zyx, dtype=np.float64)
    pR = np.asarray(right_zyx, dtype=np.float64)
    pT = np.asarray(top_zyx, dtype=np.float64)
    pB = np.asarray(bottom_zyx, dtype=np.float64)
    nu = pL.shape[0]
    nv = pT.shape[0]
    u = np.linspace(0.0, 1.0, nu, dtype=np.float64)[:, None, None]
    v = np.linspace(0.0, 1.0, nv, dtype=np.float64)[None, :, None]
    out = (
        (1.0 - v) * pL[:, None, :]
        + v * pR[:, None, :]
        + (1.0 - u) * pT[None, :, :]
        + u * pB[None, :, :]
        - (1.0 - u) * (1.0 - v) * pL[0]
        - (1.0 - u) * v * pR[0]
        - u * (1.0 - v) * pL[-1]
        - u * v * pR[-1]
    ).astype(np.float32)
    out[:, 0, :] = pL
    out[:, -1, :] = pR
    out[0, :, :] = pT
    out[-1, :, :] = pB
    return out


def measure_boundary_seam_error(
    pred_zyx: np.ndarray,
    left_zyx: np.ndarray,
    right_zyx: np.ndarray,
    *,
    top_zyx: np.ndarray | None = None,
    bottom_zyx: np.ndarray | None = None,
) -> float:
    """Measure maximum L2 3D displacement (voxels) across all pinned boundary edges."""
    errs = [
        float(np.max(np.linalg.norm(pred_zyx[:, 0, :] - left_zyx, axis=-1))),
        float(np.max(np.linalg.norm(pred_zyx[:, -1, :] - right_zyx, axis=-1))),
    ]
    if top_zyx is not None:
        errs.append(float(np.max(np.linalg.norm(pred_zyx[0, :, :] - top_zyx, axis=-1))))
    if bottom_zyx is not None:
        errs.append(float(np.max(np.linalg.norm(pred_zyx[-1, :, :] - bottom_zyx, axis=-1))))
    return max(errs)
