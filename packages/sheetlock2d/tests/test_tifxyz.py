"""Mandatory VC3D `.tifxyz` LZW round-trip, sentinel, and seam-preservation tests."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from sheetlock2d.io import MISSING_SENTINEL, TifxyzSurface, read_tifxyz, write_tifxyz


def test_tifxyz_lzw_roundtrip_and_sentinel_preservation(tmp_path: Path):
    H, W = 40, 60
    yy, xx = np.meshgrid(np.arange(H, dtype=np.float32), np.arange(W, dtype=np.float32), indexing="ij")
    x = 1000.0 + xx * 20.0
    y = 2000.0 + yy * 20.0
    z = 3000.0 + 0.5 * xx - 0.25 * yy
    mask = np.ones((H, W), dtype=bool)
    mask[10:20, 20:35] = False  # interior hole

    surf = TifxyzSurface(x=x, y=y, z=z, mask=mask, meta={"scale": [0.05, 0.05], "volume": "test"})
    out_dir = tmp_path / "demo.tifxyz"
    write_tifxyz(surf, out_dir, compression="lzw", new_uuid="demo_uuid_01")

    assert (out_dir / "x.tif").exists()
    assert (out_dir / "y.tif").exists()
    assert (out_dir / "z.tif").exists()
    assert (out_dir / "mask.tif").exists()
    assert (out_dir / "meta.json").exists()

    meta = json.loads((out_dir / "meta.json").read_text(encoding="utf-8"))
    assert meta["type"] == "seg"
    assert meta["format"] == "tifxyz"
    assert meta["uuid"] == "demo_uuid_01"
    assert meta["scale"] == [0.05, 0.05]

    loaded = read_tifxyz(out_dir)
    assert loaded.shape == (H, W)
    assert np.array_equal(loaded.mask, mask)
    # Bit-exact valid coordinates across all 3 axes
    assert float(np.max(np.abs(loaded.x[mask] - x[mask]))) == 0.0
    assert float(np.max(np.abs(loaded.y[mask] - y[mask]))) == 0.0
    assert float(np.max(np.abs(loaded.z[mask] - z[mask]))) == 0.0
    # Missing sentinels strictly -1.0
    assert np.all(loaded.x[~mask] == MISSING_SENTINEL)
    assert np.all(loaded.y[~mask] == MISSING_SENTINEL)
    assert np.all(loaded.z[~mask] == MISSING_SENTINEL)
