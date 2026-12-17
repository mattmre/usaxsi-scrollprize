"""End-to-end zero-leakage invariance and exact boundary-seam preservation tests."""
from __future__ import annotations

import numpy as np

from sheetlock2d.anchors import (
    build_anchor_only_frame,
    coons_patch_4border,
    measure_boundary_seam_error,
    pin_surface_edges_residual,
)


def _run_masked_bridge_pipeline(surface_zyx: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Pipeline that receives a FULL surface array with hidden interior [:, 1:-1] masked out."""
    masked = surface_zyx.copy()
    masked[:, 1:-1, :] = np.nan  # strictly mask interior before any computation!
    left = masked[:, 0, :]
    right = masked[:, -1, :]
    nv = masked.shape[1]
    frame = build_anchor_only_frame(left, right, nv)
    # Synthetic interior prediction strictly from visible anchors + constant offset
    t = np.linspace(0.0, 1.0, nv, dtype=np.float32)[None, :]
    w_lin = (1.0 - t) * frame.wl[:, None] + t * frame.wr[:, None]
    pred_unpinned = frame.base_zyx + (w_lin + 0.75 * np.sin(np.pi * t))[..., None] * frame.e_w[None, None, :]
    pred_pinned = pin_surface_edges_residual(pred_unpinned, left, right)
    return frame.base_zyx, pred_pinned


def test_end_to_end_randomized_interior_invariance():
    rng = np.random.default_rng(12345)
    nu, nv = 25, 25
    uu, vv = np.meshgrid(np.linspace(0, 100, nu), np.linspace(0, 100, nv), indexing="ij")
    surf_a = np.stack([500.0 + 3.0 * np.sin(vv / 20.0), 1000.0 + uu, 2000.0 + vv], axis=-1).astype(np.float32)

    # Radically corrupt hidden interior [:, 1:-1] with huge noise & NaNs
    surf_b = surf_a.copy()
    surf_b[:, 1:-1, :] = rng.normal(0.0, 5000.0, surf_b[:, 1:-1, :].shape).astype(np.float32)
    surf_b[5:10, 5:10, :] = np.nan

    base_a, pred_a = _run_masked_bridge_pipeline(surf_a)
    base_b, pred_b = _run_masked_bridge_pipeline(surf_b)

    assert float(np.max(np.abs(base_a - base_b))) == 0.0
    assert float(np.max(np.abs(pred_a - pred_b))) == 0.0
    assert measure_boundary_seam_error(pred_a, surf_a[:, 0, :], surf_a[:, -1, :]) == 0.0


def test_4border_coons_all_axes_zero_seam_error():
    nu, nv = 21, 25
    uu, vv = np.meshgrid(np.linspace(0, 80, nu), np.linspace(0, 100, nv), indexing="ij")
    surf = np.stack([300.0 + 0.05 * uu + 0.02 * vv, 400.0 + uu, 500.0 + vv], axis=-1).astype(np.float32)
    filled = coons_patch_4border(surf[:, 0, :], surf[:, -1, :], surf[0, :, :], surf[-1, :, :])
    assert measure_boundary_seam_error(
        filled, surf[:, 0, :], surf[:, -1, :], top_zyx=surf[0, :, :], bottom_zyx=surf[-1, :, :]
    ) == 0.0
    # Bilinear surface is recovered exactly
    assert float(np.max(np.abs(filled - surf))) < 1e-4
