"""Unit & release-gate tests for RectoCube-3D."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pytest
import torch

from rectocube3d.cli import compute_tile_starts, main as cli_main, validate_crop_physical_limit
from rectocube3d.io import UmbilicusAxis
from rectocube3d.models import load_weights_lock
from rectocube3d.peeling import (
    estimate_cube_frame,
    robust_mad_masked,
    trilinear_splat,
)
from rectocube3d.streaming import load_committed_zroi, stream_zroi_rolling


def test_crop_physical_limit_enforced():
    assert validate_crop_physical_limit(256, 9.366) == pytest.approx(2.397696, rel=1e-4)
    assert validate_crop_physical_limit(256, 8.640) == pytest.approx(2.21184, rel=1e-4)
    with pytest.raises(ValueError, match="EXCEEDS"):
        validate_crop_physical_limit(384, 9.366)
    with pytest.raises(ValueError, match="finite"):
        validate_crop_physical_limit(256, float("nan"))


def test_tile_starts_deterministic_full_coverage():
    starts = compute_tile_starts(1024, 256, 192)
    assert starts[0] == 0
    assert starts[-1] + 256 == 1024
    assert all(b - a <= 192 for a, b in zip(starts, starts[1:]))
    assert compute_tile_starts(128, 256, 192) == [0]


def test_umbilicus_axis_json_csv_and_malformed_rejection(tmp_path: Path):
    u = UmbilicusAxis(zs=[100.0, 500.0], ys=[200.0, 240.0], xs=[300.0, 380.0])
    xy, extrap = u.axis_xy_at_z(300.0)
    assert extrap == 0.0
    assert xy[0] == pytest.approx(340.0)
    assert xy[1] == pytest.approx(220.0)
    _, extrap_hi = u.axis_xy_at_z(550.0)
    assert extrap_hi == pytest.approx(50.0)

    # Conflicting duplicate z must fail
    with pytest.raises(ValueError, match="Conflicting duplicate"):
        UmbilicusAxis(zs=[100.0, 100.0, 200.0], ys=[1.0, 2.0, 3.0], xs=[1.0, 2.0, 3.0])

    # CSV with scientific notation must parse cleanly
    csv_ok = tmp_path / "umb.csv"
    csv_ok.write_text("x,y,z\n1.5e2,2.5e2,1.0e2\n2.5e2,3.5e2,5.0e2\n", encoding="utf-8")
    u_csv = UmbilicusAxis.from_url_or_path(csv_ok)
    xy_c, ex_c = u_csv.axis_xy_at_z(300.0)
    assert ex_c == 0.0 and xy_c[0] == pytest.approx(200.0) and xy_c[1] == pytest.approx(300.0)

    # Malformed alphabetic row must be REJECTED (never silently skipped!)
    csv_bad = tmp_path / "umb_bad.csv"
    csv_bad.write_text("x,y,z\n100,200,100\nfoo,bar,baz\n200,300,500\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Malformed"):
        UmbilicusAxis.from_url_or_path(csv_bad)


def test_frozen_toward_umbilicus_frame_orientation():
    p = np.zeros((64, 64, 64), dtype=np.float32)
    p[:, :, 31:34] = 1.0
    res = estimate_cube_frame(p, umb_xy=np.array([1000.0, 32.0], np.float32), cube_origin_zyx=np.zeros(3, np.float32))
    assert res is not None
    _, e_v, e_u, e_n = res
    assert e_n[2] > 0.99
    assert abs(float(np.dot(e_v, e_n))) < 1e-5
    assert abs(float(np.dot(e_u, e_n))) < 1e-5
    assert abs(float(np.dot(e_u, e_v))) < 1e-5


def test_trilinear_splat_mass_conservation():
    D, H, W = 16, 16, 16
    ink = torch.zeros(D * H * W, dtype=torch.float32)
    wt = torch.zeros(D * H * W, dtype=torch.float32)
    pts = torch.tensor([[[5.3, 6.7, 7.2]]], dtype=torch.float32)
    p_s = torch.tensor([[0.8]], dtype=torch.float32)
    w_v = torch.tensor([[1.0]], dtype=torch.float32)
    in_c = torch.tensor([[True]])
    trilinear_splat(ink, wt, pts, p_s, w_v, in_c, D, H, W)
    assert float(wt.sum()) == pytest.approx(1.0, abs=1e-5)
    assert float(ink.sum()) == pytest.approx(0.8, abs=1e-5)


def test_robust_mad_masked_zeroes_invalid():
    rng = np.random.default_rng(0)
    slab = torch.from_numpy(rng.normal(100.0, 10.0, size=(17, 64, 64)).astype(np.float32))
    valid = torch.zeros((64, 64), dtype=torch.bool)
    valid[8:56, 8:56] = True
    slab[:, ~valid] = 99999.0
    out = robust_mad_masked(slab, valid)
    assert float(out[:, ~valid].abs().max()) == 0.0
    assert abs(float(out[:, valid].median())) < 0.15


def test_weights_lock_schema_and_permissive_licenses():
    lock = load_weights_lock()
    for key in ("surface_m7_nnunet", "reader_v4", "reader_v3"):
        spec = lock["models"][key]
        assert len(spec["revision"]) == 40
        assert spec["license"] in ("apache-2.0", "mit")
        pth_files = [f for f in spec["files"].values() if f.get("sha256")]
        assert len(pth_files) >= 1
        assert all(len(f["sha256"]) == 64 for f in pth_files)


def test_cli_dry_run_valid_and_invalid_rejected(capsys, tmp_path):
    rc = cli_main([
        "infer-zroi", "--input", "https://example.org/vol.zarr", "--voxel-um", "9.362",
        "--crop", "256", "--stride", "192", "--output", str(tmp_path / "out"), "--dry-run",
    ])
    assert rc == 0
    assert '"polarity_frozen": "toward_umbilicus"' in capsys.readouterr().out

    # Dry-run MUST reject invalid level, NaN spacing, and inverted z-range!
    with pytest.raises(ValueError, match="--level"):
        cli_main(["infer-zroi", "--input", "x", "--level", "-1", "--output", "o", "--dry-run"])
    with pytest.raises(ValueError, match="finite"):
        cli_main(["infer-zroi", "--input", "x", "--voxel-um", "nan", "--output", "o", "--dry-run"])
    with pytest.raises(ValueError, match="--z-stop"):
        cli_main(["infer-zroi", "--input", "x", "--z-start", "200", "--z-stop", "100", "--output", "o", "--dry-run"])


def test_bounded_ome_zarr_streaming_519x451x389_and_verified_resume(tmp_path: Path):
    """nonaligned 519x451x389 ROI [137, 403) == full volume (FP32 diff <= 1e-6, exact uint8)
    AND verified resume MUST recompute when an output OME-Zarr chunk is deleted/corrupted!"""
    shape = (519, 451, 389)
    crop, stride, y_block = 256, 192, 256

    def synth_cube(oz: int, oy: int, ox: int):
        zz = (np.arange(oz, oz + crop, dtype=np.float32) * 0.013)[:, None, None]
        yy = (np.arange(oy, oy + crop, dtype=np.float32) * 0.017)[None, :, None]
        xx = (np.arange(ox, ox + crop, dtype=np.float32) * 0.019)[None, None, :]
        ink = 0.5 + 0.45 * np.sin(zz + yy + xx)
        wt = np.full((crop, crop, crop), 0.75, dtype=np.float32)
        return (ink * wt).astype(np.float32), wt

    dir_full = tmp_path / "full"
    dir_roi = tmp_path / "roi"
    stream_zroi_rolling(shape, synth_cube, dir_full, crop=crop, stride=stride, y_block=y_block, config_sha256="cfg1")
    stream_zroi_rolling(
        shape, synth_cube, dir_roi, crop=crop, stride=stride, y_block=y_block,
        z_start=137, z_stop=403, config_sha256="cfg1",
    )

    # Check OME-Zarr metadata exists
    assert (dir_roi / "ink.ome.zarr" / ".zattrs").exists()
    zattrs = json.loads((dir_roi / "ink.ome.zarr" / ".zattrs").read_text(encoding="utf-8"))
    assert zattrs["multiscales"][0]["version"] == "0.4"

    f_full, u_full = load_committed_zroi(dir_full, 137, 403, shape)
    f_roi, u_roi = load_committed_zroi(dir_roi, 137, 403, shape)
    assert float(np.abs(f_full - f_roi).max()) <= 1e-6
    assert np.array_equal(u_full, u_roi)

    # delete an output OME-Zarr chunk while keeping blocks.jsonl -> resume MUST recompute it!
    target_chunk = dir_roi / "ink.ome.zarr" / "0" / "3" / "0" / "0"
    assert target_chunk.exists()
    target_chunk.unlink()
    assert not target_chunk.exists()

    res_resume = stream_zroi_rolling(
        shape, synth_cube, dir_roi, crop=crop, stride=stride, y_block=y_block,
        z_start=137, z_stop=403, resume=True, config_sha256="cfg1",
    )
    assert res_resume["cubes_run"] > 0
    assert target_chunk.exists()
    f_res, u_res = load_committed_zroi(dir_roi, 137, 403, shape)
    assert float(np.abs(f_full - f_res).max()) <= 1e-6
    assert np.array_equal(u_full, u_res)

    # Corrupt FP32 chunk while keeping u8 chunk intact -> resume MUST recompute!
    f32_chunk = dir_roi / "ink.ome.zarr" / "f32" / "3" / "0" / "0"
    assert f32_chunk.exists()
    f32_chunk.write_bytes(b"corrupted_f32_bytes")
    res_f32 = stream_zroi_rolling(
        shape, synth_cube, dir_roi, crop=crop, stride=stride, y_block=y_block,
        z_start=137, z_stop=403, resume=True, config_sha256="cfg1",
    )
    assert res_f32["cubes_run"] > 0
    f_res2, u_res2 = load_committed_zroi(dir_roi, 137, 403, shape)
    assert float(np.abs(f_full - f_res2).max()) <= 1e-6
    assert np.array_equal(u_full, u_res2)

    # Config mismatch on resume MUST fail BEFORE mutating .zattrs!
    zattrs_before = (dir_roi / "ink.ome.zarr" / ".zattrs").read_text(encoding="utf-8")
    with pytest.raises(RuntimeError):
        stream_zroi_rolling(
            shape, synth_cube, dir_roi, crop=crop, stride=stride, y_block=y_block,
            voxel_um=7.500, z_start=137, z_stop=403, resume=True, config_sha256="cfg_DIFFERENT",
        )
    assert (dir_roi / "ink.ome.zarr" / ".zattrs").read_text(encoding="utf-8") == zattrs_before

    # Fabricated zero-height receipt MUST NOT skip an absent output block!
    dir_fab = tmp_path / "fab"
    dir_fab.mkdir()
    (dir_fab / "blocks.jsonl").write_text(
        json.dumps({
            "z_chunk_idx": 2, "y_block_idx": 0, "z_bounds": [128, 128], "y_bounds": [0, 0],
            "shape": [0, 0, shape[2]], "u8_sha256": hashlib.sha256(b"").hexdigest(),
            "f32_sha256": hashlib.sha256(b"").hexdigest(), "config_sha256": "cfg1",
        }) + "\n",
        encoding="utf-8",
    )
    res_fab = stream_zroi_rolling(
        shape, synth_cube, dir_fab, crop=crop, stride=stride, y_block=y_block,
        z_start=137, z_stop=200, resume=True, config_sha256="cfg1",
    )
    assert res_fab["cubes_run"] > 0


def test_weights_lock_all_sha256_and_cli_and_csv_hardening(tmp_path):
    """regression tests: all 4 weight SHA-256s, empty CSV fields, CLI bounds & spacing."""
    from rectocube3d.cli import resolve_effective_voxel_um
    from rectocube3d.io import UmbilicusAxis
    from rectocube3d.models import load_weights_lock

    lock = load_weights_lock()
    n_files = 0
    for mkey, spec in lock["models"].items():
        for fname, fspec in spec["files"].items():
            n_files += 1
            assert isinstance(fspec.get("sha256"), str) and len(fspec["sha256"]) == 64, f"Missing sha256 on {mkey}/{fname}"
    assert n_files == 4

    # Empty CSV field rejection
    bad_csv = tmp_path / "empty_field.csv"
    bad_csv.write_text("x,y,z\n1,,3\n4,5,6\n", encoding="utf-8")
    with pytest.raises(ValueError):
        UmbilicusAxis.from_url_or_path(bad_csv)

    # CLI dry-run rejects level=99, crop=64, z_stop=9999999
    for bad_argv in [
        ["infer-zroi", "--input", "https://example.com/v.zarr", "--level", "99", "--output", str(tmp_path), "--dry-run"],
        ["infer-zroi", "--input", "https://example.com/v.zarr", "--crop", "64", "--stride", "32", "--output", str(tmp_path), "--dry-run"],
        ["infer-zroi", "--input", "https://example.com/v.zarr", "--z-stop", "9999999", "--output", str(tmp_path), "--dry-run"],
    ]:
        with pytest.raises(ValueError):
            cli_main(bad_argv)

    # User --voxel-um understating authoritative .zattrs spacing MUST fail closed!
    with pytest.raises(ValueError):
        resolve_effective_voxel_um(user_voxel_um=5.0, zattrs_voxel_um=9.362, crop_vox=256)
    with pytest.raises(ValueError):
        resolve_effective_voxel_um(user_voxel_um=10.0, zattrs_voxel_um=10.0, crop_vox=256)  # 2.56 mm > 2.5 mm!
    eff_um, side_mm = resolve_effective_voxel_um(user_voxel_um=9.362, zattrs_voxel_um=9.362, crop_vox=256)
    assert abs(eff_um - 9.362) < 1e-6 and side_mm < 2.50
