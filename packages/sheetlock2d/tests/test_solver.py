"""Unit tests for SheetLock-2D CPU solver accuracy, exact edge pinning, and Coons hole repair."""
import numpy as np

from sheetlock2d.cli import repair_closed_holes_coons
from sheetlock2d.io import TifxyzSurface
from sheetlock2d.solver import SheetLockConfig, solve_2d_subvoxel


def test_config_sha256_is_deterministic() -> None:
    c1 = SheetLockConfig()
    c2 = SheetLockConfig()
    assert c1.sha256() == c2.sha256()
    assert len(c1.sha256()) == 64


def test_solve_2d_subvoxel_recovers_curved_sheet_and_exact_edges() -> None:
    nu, nv, nw = 15, 17, 41
    u = np.linspace(-1.0, 1.0, nu, dtype=np.float32)[:, None]
    v = np.linspace(0.0, 1.0, nv, dtype=np.float32)[None, :]
    w_true = (20.0 + 4.3 * np.sin(np.pi * v) + 1.7 * u).astype(np.float32)

    w_grid = np.arange(nw, dtype=np.float32)[None, None, :]
    unary = (0.8 * (w_grid - w_true[:, :, None]) ** 2).astype(np.float32)
    su = np.broadcast_to(np.gradient(w_true, axis=0)[:, :, None], (nu, nv, nw)).copy()
    sv = np.broadcast_to(np.gradient(w_true, axis=1)[:, :, None], (nu, nv, nw)).copy()
    coh = np.ones((nu, nv, nw), dtype=np.float32)

    wl = w_true[:, 0].copy()
    wr = w_true[:, -1].copy()
    pred = solve_2d_subvoxel(unary, su, sv, coh, wl, wr, device="cpu")

    # Exact edge pinning on left and right boundaries
    assert np.allclose(pred[:, 0], wl, atol=0.0)
    assert np.allclose(pred[:, -1], wr, atol=0.0)
    # Sub-voxel parabolic refinement beats 0.5-voxel integer quantization error
    interior_mae = float(np.mean(np.abs(pred[:, 1:-1] - w_true[:, 1:-1])))
    assert interior_mae < 0.25


def test_repair_closed_holes_coons_exact_seam_and_planar_recovery() -> None:
    H, W = 20, 20
    rr, cc = np.meshgrid(np.arange(H, dtype=np.float32), np.arange(W, dtype=np.float32), indexing="ij")
    x = 100.0 + 20.0 * cc
    y = 200.0 + 20.0 * rr
    z = 300.0 + 2.0 * cc - 1.5 * rr
    mask = np.ones((H, W), dtype=bool)
    # Carve an interior 4x5 hole
    mask[7:11, 8:13] = False
    x_bad = np.where(mask, x, -1.0)
    y_bad = np.where(mask, y, -1.0)
    z_bad = np.where(mask, z, -1.0)
    surf = TifxyzSurface(x=x_bad, y=y_bad, z=z_bad, mask=mask, meta={"scale": [0.05, 0.05]})

    repaired, report = repair_closed_holes_coons(surf)
    assert report["total_holes_repaired"] == 1
    assert report["total_cells_filled"] == 20
    assert report["max_seam_error_vox"] == 0.0
    assert repaired.mask.all()
    assert np.allclose(repaired.x, x, atol=1e-4)
    assert np.allclose(repaired.y, y, atol=1e-4)
    assert np.allclose(repaired.z, z, atol=1e-4)
