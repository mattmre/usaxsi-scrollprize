"""Native VC3D `.tifxyz` surface I/O and firewall-checked HTTP OME-Zarr reader."""
from __future__ import annotations

import json
import os
import shutil
import tempfile
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import tifffile

from sheetlock2d.firewall import assert_region_allowed

MISSING_SENTINEL: float = -1.0


@dataclass
class TifxyzSurface:
    """In-memory representation of a VC3D `.tifxyz` surface directory."""

    x: np.ndarray  # (H, W) float32 native voxel X (-1 for missing)
    y: np.ndarray  # (H, W) float32 native voxel Y (-1 for missing)
    z: np.ndarray  # (H, W) float32 native voxel Z (-1 for missing)
    mask: np.ndarray  # (H, W) bool valid mask
    meta: dict[str, Any]

    @property
    def shape(self) -> tuple[int, int]:
        return tuple(self.x.shape)  # type: ignore[return-value]

    def xyz(self) -> np.ndarray:
        """Return (H, W, 3) float32 array in XYZ order."""
        return np.stack([self.x, self.y, self.z], axis=-1).astype(np.float32, copy=False)

    def zyx(self) -> np.ndarray:
        """Return (H, W, 3) float32 array in ZYX order."""
        return np.stack([self.z, self.y, self.x], axis=-1).astype(np.float32, copy=False)


def _read_tiff_array(path: Path) -> np.ndarray:
    """Read float32/uint8 TIFF supporting LZW compression via imagecodecs or PIL fallback."""
    try:
        return tifffile.imread(str(path))
    except Exception:
        from PIL import Image

        Image.MAX_IMAGE_PIXELS = None
        return np.asarray(Image.open(str(path)))


def read_tifxyz(directory: str | Path) -> TifxyzSurface:
    """Read a native VC3D `.tifxyz` directory (`x.tif`, `y.tif`, `z.tif`, `meta.json`, optional `mask.tif`)."""
    root = Path(directory)
    meta_path = root / "meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}

    x = _read_tiff_array(root / "x.tif").astype(np.float32)
    y = _read_tiff_array(root / "y.tif").astype(np.float32)
    z = _read_tiff_array(root / "z.tif").astype(np.float32)
    if not (x.shape == y.shape == z.shape and x.ndim == 2):
        raise ValueError(f"Mismatched tifxyz shapes: x={x.shape}, y={y.shape}, z={z.shape}")

    valid = (x > 0) & (y > 0) & (z > 0) & np.isfinite(x) & np.isfinite(y) & np.isfinite(z)
    mask_path = root / "mask.tif"
    if mask_path.exists():
        m = _read_tiff_array(mask_path)
        if m.shape == x.shape:
            valid &= m > 0

    return TifxyzSurface(x=x, y=y, z=z, mask=valid, meta=meta)


def write_tifxyz(
    surface: TifxyzSurface,
    out_dir: str | Path,
    *,
    compression: str | None = "lzw",
    new_uuid: str | None = None,
    overwrite: bool = False,
) -> Path:
    """Atomically write a VC3D-compatible `.tifxyz` directory with recomputed bounds & mask."""
    dst = Path(out_dir)
    if dst.exists() and not overwrite:
        raise FileExistsError(f"Refusing to overwrite existing surface directory: {dst}")

    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp_dir = Path(tempfile.mkdtemp(prefix=f".{dst.name}_tmp_", dir=str(dst.parent)))
    try:
        valid = surface.mask.astype(bool)
        x = np.where(valid, surface.x.astype(np.float32), MISSING_SENTINEL).astype(np.float32)
        y = np.where(valid, surface.y.astype(np.float32), MISSING_SENTINEL).astype(np.float32)
        z = np.where(valid, surface.z.astype(np.float32), MISSING_SENTINEL).astype(np.float32)
        mask_u8 = np.where(valid, 255, 0).astype(np.uint8)

        def _write_tif(path: Path, arr: np.ndarray) -> None:
            if compression:
                try:
                    tifffile.imwrite(str(path), arr, compression=compression)
                    return
                except KeyError:
                    tifffile.imwrite(str(path), arr, compression="zlib")
                    return
            tifffile.imwrite(str(path), arr)

        _write_tif(tmp_dir / "x.tif", x)
        _write_tif(tmp_dir / "y.tif", y)
        _write_tif(tmp_dir / "z.tif", z)
        _write_tif(tmp_dir / "mask.tif", mask_u8)

        meta = dict(surface.meta)
        meta["type"] = "seg"
        meta["format"] = "tifxyz"
        meta["uuid"] = new_uuid or f"sheetlock2d_{uuid.uuid4().hex[:12]}"
        if "scale" not in meta:
            meta["scale"] = [0.05, 0.05]
        if valid.any():
            meta["bbox"] = [
                [float(x[valid].min()), float(y[valid].min()), float(z[valid].min())],
                [float(x[valid].max()), float(y[valid].max()), float(z[valid].max())],
            ]
        (tmp_dir / "meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")

        if dst.exists():
            shutil.rmtree(dst)
        os.replace(str(tmp_dir), str(dst))
    except Exception:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        raise
    return dst


class FirewallZarrVolume:
    """Read-only HTTP/local OME-Zarr volume reader with mandatory G13 firewall checks."""

    def __init__(self, source: str | Path, scroll: str, *, z_scale_to_l0: float = 1.0, strict_unknown: bool = False):
        self.scroll = scroll
        self.z_scale_to_l0 = float(z_scale_to_l0)
        self.strict_unknown = bool(strict_unknown)
        src_str = str(source).rstrip("/")
        self.is_remote = src_str.startswith("http://") or src_str.startswith("https://")
        meta = None
        for cand in (src_str, f"{src_str}/0"):
            try:
                if self.is_remote:
                    req = urllib.request.Request(f"{cand}/.zarray", headers={"User-Agent": "Mozilla/5.0"})
                    with urllib.request.urlopen(req, timeout=20) as r:
                        meta = json.loads(r.read().decode("utf-8"))
                else:
                    p = Path(cand) / ".zarray"
                    if not p.exists():
                        continue
                    meta = json.loads(p.read_text(encoding="utf-8"))
                self.base = cand
                break
            except Exception:
                continue
        if meta is None:
            raise RuntimeError(f"Could not locate .zarray at {source}")
        self.shape: tuple[int, int, int] = tuple(int(v) for v in meta["shape"])  # type: ignore[assignment]
        self.chunks: tuple[int, int, int] = tuple(int(v) for v in meta["chunks"])  # type: ignore[assignment]
        self.dtype = np.dtype(meta["dtype"])
        self.sep = str(meta.get("dimension_separator", "."))
        comp = meta.get("compressor")
        if comp:
            import numcodecs

            self.codec = numcodecs.get_codec(comp)
        else:
            self.codec = None
        self._cache: dict[tuple[int, int, int], np.ndarray] = {}

    def _fetch_chunk(self, cz: int, cy: int, cx: int) -> np.ndarray:
        key = (cz, cy, cx)
        if key in self._cache:
            return self._cache[key]
        z_chunk_max = (cz + 1) * self.chunks[0] - 1
        assert_region_allowed(
            self.scroll,
            z_chunk_max,
            z_scale_to_l0=self.z_scale_to_l0,
            strict_unknown=self.strict_unknown,
        )
        rel = f"{cz}{self.sep}{cy}{self.sep}{cx}"
        try:
            if self.is_remote:
                with urllib.request.urlopen(f"{self.base}/{rel}", timeout=25) as r:
                    raw = r.read()
            else:
                raw = (Path(self.base) / rel).read_bytes()
            buf = self.codec.decode(raw) if self.codec else raw
            arr = np.frombuffer(buf, dtype=self.dtype).reshape(self.chunks)
        except Exception:
            arr = np.zeros(self.chunks, dtype=self.dtype)
        self._cache[key] = arr
        return arr

    def read_cube(self, z0: int, y0: int, x0: int, dz: int, dy: int, dx: int, *, workers: int = 8) -> np.ndarray:
        """Read a (dz, dy, dx) CT cube after verifying the full chunk-rounded z extent clears G13."""
        assert_region_allowed(
            self.scroll,
            z0 + dz - 1,
            chunk_size_z=self.chunks[0],
            z_scale_to_l0=self.z_scale_to_l0,
            strict_unknown=self.strict_unknown,
        )
        Z, Y, X = self.shape
        cz0, cz1 = max(0, z0 // self.chunks[0]), min((Z - 1) // self.chunks[0], (z0 + dz - 1) // self.chunks[0])
        cy0, cy1 = max(0, y0 // self.chunks[1]), min((Y - 1) // self.chunks[1], (y0 + dy - 1) // self.chunks[1])
        cx0, cx1 = max(0, x0 // self.chunks[2]), min((X - 1) // self.chunks[2], (x0 + dx - 1) // self.chunks[2])
        keys = [(cz, cy, cx) for cz in range(cz0, cz1 + 1) for cy in range(cy0, cy1 + 1) for cx in range(cx0, cx1 + 1)]
        with ThreadPoolExecutor(max_workers=workers) as ex:
            list(ex.map(lambda k: self._fetch_chunk(*k), keys))
        out = np.zeros((dz, dy, dx), dtype=self.dtype)
        for cz, cy, cx in keys:
            ch = self._cache[(cz, cy, cx)]
            sz0, sy0, sx0 = cz * self.chunks[0], cy * self.chunks[1], cx * self.chunks[2]
            sz1, sy1, sx1 = sz0 + self.chunks[0], sy0 + self.chunks[1], sx0 + self.chunks[2]
            oz0, oy0, ox0 = max(z0, sz0), max(y0, sy0), max(x0, sx0)
            oz1, oy1, ox1 = min(z0 + dz, sz1), min(y0 + dy, sy1), min(x0 + dx, sx1)
            if oz1 > oz0 and oy1 > oy0 and ox1 > ox0:
                out[oz0 - z0:oz1 - z0, oy0 - y0:oy1 - y0, ox0 - x0:ox1 - x0] = ch[
                    oz0 - sz0:oz1 - sz0, oy0 - sy0:oy1 - sy0, ox0 - sx0:ox1 - sx0
                ]
        return out
