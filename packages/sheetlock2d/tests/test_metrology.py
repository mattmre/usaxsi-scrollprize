"""Unit tests for metrology calibration, coordinate round-trips, anchor snapping, and CT physics metrics."""
import numpy as np
import pytest

from sheetlock2d.metrology import (
    compute_label_free_ct_metrics,
    estimate_border_anchor_offsets,
    nat_to_wsm_coords,
    native_cube_side,
    prepare_calibrated_cube,
    scale_factor_nat_to_wsm,
    wsm_to_nat_coords,
)


@pytest.mark.parametrize("voxel_um", [3.24, 7.91, 9.36, 12.0])
def test_coordinate_roundtrip_exact(voxel_um: float) -> None:
    side_nat = native_cube_side(voxel_um)
    scale = scale_factor_nat_to_wsm(side_nat)
    orig = np.array([1024.0, 512.0, 256.0], dtype=np.float32)
    rng = np.random.default_rng(7)
    pts = orig + rng.uniform(0.0, float(side_nat - 1), size=(25, 25, 3)).astype(np.float32)
    wsm = nat_to_wsm_coords(pts, orig, scale)
    back = wsm_to_nat_coords(wsm, orig, scale)
    assert np.allclose(pts, back, atol=1e-4)
    # Corner mapping exactness under align_corners=True
    c0 = nat_to_wsm_coords(orig, orig, scale)
    c1 = nat_to_wsm_coords(orig + float(side_nat - 1), orig, scale)
    assert np.allclose(c0, 0.0, atol=1e-6)
    assert np.allclose(c1, 191.0, atol=1e-5)


def test_prepare_calibrated_cube_fills_masked_zeros() -> None:
    cube = np.full((64, 64, 64), 120.0, dtype=np.float32)
    cube[:10, :, :] = 0.0
    cal = prepare_calibrated_cube(cube, np.array([0.0, 0.0, 0.0]), voxel_um=7.91, cube_side=32)
    assert tuple(cal.cube_192.shape) == (1, 32, 32, 32)
    assert float(cal.cube_192.min()) == pytest.approx(120.0, abs=1e-4)


def test_border_anchor_snapping_recovers_offset_using_borders_only() -> None:
    nu, nv, nw = 25, 25, 65
    band = np.zeros((nu, nv, nw), dtype=np.float32)
    wl = np.full(nu, 32.0, dtype=np.float32)
    wr = np.full(nu, 32.0, dtype=np.float32)
    # Place true crests at +2 on left border and -3 on right border
    band[:, 0, 34] = 0.9
    band[:, -1, 29] = 0.9
    # Put adversarial garbage in the interior to prove interior is never touched
    band[:, 1:-1, :] = 1.0
    dw_l, dw_r = estimate_border_anchor_offsets(band, wl, wr)
    assert dw_l == pytest.approx(2.0, abs=1e-5)
    assert dw_r == pytest.approx(-3.0, abs=1e-5)


def test_label_free_ct_metrics_distinguish_sheet_from_air() -> None:
    rng = np.random.default_rng(123)
    # Realistic multi-sheet CT background with darker inter-lamina air pockets
    cube = rng.uniform(40.0, 90.0, size=(64, 64, 64)).astype(np.float32)
    cube[18:23, :, :] = 15.0  # dark inter-lamina air gap
    # Bright horizontal papyrus sheet at z = 32 with directional fiber ripples along Y
    yy, _ = np.meshgrid(np.arange(64), np.arange(64), indexing="ij")
    cube[31:34, :, :] = 180.0 + 20.0 * np.sin(yy * 0.8)
    orig = np.array([0.0, 0.0, 0.0], dtype=np.float32)
    e_w = np.array([1.0, 0.0, 0.0], dtype=np.float32)
    u, v = np.meshgrid(np.linspace(12, 52, 25), np.linspace(12, 52, 25), indexing="ij")
    on_sheet = np.stack([np.full_like(u, 32.0), u, v], axis=-1).astype(np.float32)
    in_air = np.stack([np.full_like(u, 20.0), u, v], axis=-1).astype(np.float32)

    m_sheet = compute_label_free_ct_metrics(cube, orig, on_sheet, e_w)
    m_air = compute_label_free_ct_metrics(cube, orig, in_air, e_w)
    assert m_sheet["snr_sheet"] > m_air["snr_sheet"] + 1.0
    assert m_sheet["air_cut"] < 0.05
    assert m_air["air_cut"] > 0.95
    assert m_sheet["fiber_aniso"] > 0.5
