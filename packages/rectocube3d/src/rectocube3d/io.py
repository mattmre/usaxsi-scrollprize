"""Retry-safe thread-safe OME-Zarr I/O and consolidated Exception-1 umbilicus axis loader."""

from __future__ import annotations

import hashlib
import json
import threading
import time
import urllib.error
import urllib.request
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Dict, Optional, Tuple, Union

import numpy as np


class UmbilicusAxis:
    """Consolidated Exception-1 umbilicus axis supporting JSON and header-aware CSV/TXT.

    Strict validation:
      - Finite coordinates only (supports scientific notation in CSV/TXT)
      - Rejects malformed alphabetic/partial rows instead of silently skipping
      - Rejects duplicate z coordinates with conflicting (x, y)
      - Tracks `is_fallback` and returns `(xy, extrap_dist_vox)` per query
    """

    def __init__(
        self,
        zs: np.ndarray,
        ys: np.ndarray,
        xs: np.ndarray,
        source: str = "unknown",
        is_fallback: bool = False,
    ):
        zs = np.asarray(zs, dtype=np.float64)
        ys = np.asarray(ys, dtype=np.float64)
        xs = np.asarray(xs, dtype=np.float64)
        if not (zs.ndim == 1 and ys.shape == zs.shape and xs.shape == zs.shape and len(zs) >= 2):
            raise ValueError(f"Umbilicus control points must be 1D arrays with >= 2 points ({source})")
        if not (np.all(np.isfinite(zs)) and np.all(np.isfinite(ys)) and np.all(np.isfinite(xs))):
            raise ValueError(f"Umbilicus control points contain non-finite values ({source})")
        order = np.argsort(zs)
        zs, ys, xs = zs[order], ys[order], xs[order]
        # Reject conflicting duplicate z coordinates; allow exact identical duplicates cleanly
        dup_idx = np.where(np.diff(zs) == 0)[0]
        for i in dup_idx:
            if not (np.isclose(ys[i], ys[i + 1], atol=1e-6) and np.isclose(xs[i], xs[i + 1], atol=1e-6)):
                raise ValueError(f"Conflicting duplicate z={zs[i]} in umbilicus ({source})")
        keep = np.concatenate([[True], np.diff(zs) > 0])
        zs, ys, xs = zs[keep], ys[keep], xs[keep]
        if len(zs) < 2:
            raise ValueError(f"Need >= 2 distinct z slices in umbilicus ({source})")
        self.zs = zs
        self.ys = ys
        self.xs = xs
        self.source = source
        self.is_fallback = is_fallback
        self.max_extrap_vox = 0.0
        self.extrap_queries = 0

    def digest_sha256(self) -> str:
        h = hashlib.sha256()
        h.update(self.zs.tobytes())
        h.update(self.ys.tobytes())
        h.update(self.xs.tobytes())
        h.update(b"1" if self.is_fallback else b"0")
        return h.hexdigest()

    @classmethod
    def from_url_or_path(cls, src: Union[str, Path]) -> "UmbilicusAxis":
        s = str(src)
        if s.startswith("http://") or s.startswith("https://"):
            req = urllib.request.Request(s, headers={"User-Agent": "rectocube3d"})
            raw = urllib.request.urlopen(req, timeout=20).read().decode("utf-8")
        else:
            raw = Path(s).read_text(encoding="utf-8")

        if raw.lstrip().startswith("{"):
            data = json.loads(raw)
            pts = data.get("control_points")
            if not isinstance(pts, list) or len(pts) < 2:
                raise ValueError(f"Invalid umbilicus JSON at {s}: missing control_points")
            return cls(
                zs=np.array([float(p["z"]) for p in pts], dtype=np.float64),
                ys=np.array([float(p["y"]) for p in pts], dtype=np.float64),
                xs=np.array([float(p["x"]) for p in pts], dtype=np.float64),
                source=s,
                is_fallback=False,
            )

        # Strict header-aware CSV/TXT parser (supports scientific notation; rejects malformed rows!)
        col_order = ("y", "z", "x")
        header_seen = False
        zs, ys, xs = [], [], []
        for lineno, line in enumerate(raw.splitlines(), start=1):
            st = line.strip()
            if not st or st.startswith("#"):
                continue
            if "," in st:
                toks = [t.strip() for t in st.split(",")]
                if any(t == "" for t in toks):
                    raise ValueError(f"Malformed CSV row with empty field at {s}:{lineno}: {line!r}")
            else:
                toks = st.split()
            low_toks = [t.lower() for t in toks]
            if not header_seen and len(low_toks) == 3 and set(low_toks) == {"x", "y", "z"}:
                col_order = tuple(low_toks)  # type: ignore[assignment]
                header_seen = True
                continue
            if len(toks) != 3:
                raise ValueError(f"Malformed umbilicus row at {s}:{lineno} (expected 3 columns): {line!r}")
            try:
                vals = [float(t) for t in toks]
            except ValueError as exc:
                raise ValueError(f"Malformed non-numeric umbilicus row at {s}:{lineno}: {line!r}") from exc
            row = dict(zip(col_order, vals))
            xs.append(row["x"])
            ys.append(row["y"])
            zs.append(row["z"])
        if len(zs) < 2:
            raise ValueError(f"Need >= 2 umbilicus control points in {s}")
        return cls(np.array(zs), np.array(ys), np.array(xs), source=s, is_fallback=False)

    @classmethod
    def from_json_url_or_path(cls, src: Union[str, Path]) -> "UmbilicusAxis":
        return cls.from_url_or_path(src)

    @classmethod
    def from_volume_center_fallback(cls, shape_zyx: Tuple[int, int, int]) -> "UmbilicusAxis":
        Z, Y, X = shape_zyx
        return cls(
            zs=np.array([0.0, float(max(1, Z - 1))], dtype=np.float64),
            ys=np.array([Y / 2.0, Y / 2.0], dtype=np.float64),
            xs=np.array([X / 2.0, X / 2.0], dtype=np.float64),
            source="volume_center_fallback",
            is_fallback=True,
        )

    def axis_xy_at_z(self, z: float) -> Tuple[np.ndarray, float]:
        zf = float(z)
        extrap = max(0.0, float(self.zs[0] - zf), float(zf - self.zs[-1]))
        if extrap > 0.0:
            self.extrap_queries += 1
            if extrap > self.max_extrap_vox:
                self.max_extrap_vox = extrap
        xy = np.array(
            [float(np.interp(zf, self.zs, self.xs)), float(np.interp(zf, self.zs, self.ys))],
            dtype=np.float32,
        )
        return xy, extrap


class RetrySafeZarr3D:
    """Thread-safe, retry-safe HTTP/S3 & local Zarr v2 3D volume reader (fail-closed on non-404 errors)."""

    def __init__(self, base_url: str, level: int = 0, max_cache: int = 96, max_retries: int = 5):
        if not isinstance(level, int) or level < 0:
            raise ValueError(f"Zarr level must be a non-negative integer, got {level!r}")
        base = base_url.rstrip("/")
        self.is_local = not (base.startswith("http://") or base.startswith("https://"))
        self.level = level
        self.root_url = base
        self.voxel_um_from_zattrs: Optional[float] = self._try_read_multiscale_spacing(base, level)

        # Strict level resolution: if root has .zarray directly, only level==0 is valid; otherwise require `{base}/{level}/.zarray`!
        meta = self._try_read_json(f"{base}/{level}/.zarray")
        if meta is not None:
            self.base_url = f"{base}/{level}"
        else:
            root_meta = self._try_read_json(f"{base}/.zarray")
            if root_meta is not None and level == 0:
                meta = root_meta
                self.base_url = base
            else:
                raise RuntimeError(f"Could not open Zarr level {level} at {base_url}")

        self.shape = tuple(int(x) for x in meta["shape"])
        self.chunks = tuple(int(x) for x in meta["chunks"])
        if len(self.shape) != 3 or len(self.chunks) != 3:
            raise ValueError(f"Expected 3D Zarr array, got shape={self.shape}")
        self.dtype = np.dtype(meta["dtype"])
        order = str(meta.get("order", "C"))
        if order != "C":
            raise ValueError(f"Unsupported Zarr array order={order!r} (expected 'C')")
        if meta.get("filters"):
            raise ValueError(f"Unsupported Zarr filters={meta.get('filters')!r} (expected None/empty)")
        self.sep = str(meta.get("dimension_separator", "."))
        comp = meta.get("compressor")
        if comp:
            import numcodecs

            self.codec = numcodecs.get_codec(comp)
        else:
            self.codec = None
        self.fill = meta.get("fill_value", 0) or 0
        self.cache: OrderedDict[Tuple[int, int, int], np.ndarray] = OrderedDict()
        self._lock = threading.Lock()
        self.max_cache = max_cache
        self.max_retries = max_retries
        self.failed_chunks = 0
        self.sparse_missing_chunks = 0

    def _try_read_json(self, loc: str) -> Optional[Dict[str, Any]]:
        try:
            if self.is_local:
                p = Path(loc)
                return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
            req = urllib.request.Request(loc, headers={"User-Agent": "rectocube3d"})
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception:
            return None

    def _try_read_multiscale_spacing(self, base: str, level: int) -> Optional[float]:
        zattrs = self._try_read_json(f"{base}/.zattrs")
        if not isinstance(zattrs, dict):
            return None
        ms = zattrs.get("multiscales")
        if not isinstance(ms, list) or not ms:
            return None
        datasets = ms[0].get("datasets") or []
        for ds in datasets:
            if str(ds.get("path")) == str(level):
                for tr in ds.get("coordinateTransformations") or []:
                    if tr.get("type") == "scale" and isinstance(tr.get("scale"), list) and len(tr["scale"]) >= 3:
                        sc = [float(x) for x in tr["scale"][:3]]
                        if all(np.isfinite(x) and x > 0 for x in sc):
                            return float(np.mean(sc))
        return None

    def _cache_get(self, key: Tuple[int, int, int]) -> Optional[np.ndarray]:
        with self._lock:
            val = self.cache.get(key)
            if val is not None:
                self.cache.move_to_end(key)
            return val

    def _cache_put(self, key: Tuple[int, int, int], arr: np.ndarray) -> None:
        with self._lock:
            self.cache[key] = arr
            self.cache.move_to_end(key)
            while len(self.cache) > self.max_cache:
                self.cache.popitem(last=False)

    def _fetch_chunk(self, cz: int, cy: int, cx: int) -> np.ndarray:
        key = (cz, cy, cx)
        cached = self._cache_get(key)
        if cached is not None:
            return cached
        url = f"{self.base_url}/{cz}{self.sep}{cy}{self.sep}{cx}"
        if self.is_local:
            p = Path(url)
            if not p.exists():
                with self._lock:
                    self.sparse_missing_chunks += 1
                arr = np.full(self.chunks, self.fill, dtype=self.dtype)
            else:
                raw = p.read_bytes()
                arr = np.frombuffer(
                    self.codec.decode(raw) if self.codec else raw, dtype=self.dtype
                ).reshape(self.chunks)
            self._cache_put(key, arr)
            return arr
        last_err: Optional[Exception] = None
        for attempt in range(self.max_retries):
            try:
                raw = urllib.request.urlopen(url, timeout=30).read()
                arr = np.frombuffer(
                    self.codec.decode(raw) if self.codec else raw, dtype=self.dtype
                ).reshape(self.chunks)
                self._cache_put(key, arr)
                return arr
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    with self._lock:
                        self.sparse_missing_chunks += 1
                    arr = np.full(self.chunks, self.fill, dtype=self.dtype)
                    self._cache_put(key, arr)
                    return arr
                last_err = e
                if e.code in (401, 403):
                    break  # Fail-closed immediately on auth/forbidden errors!
                time.sleep(0.6 * (attempt + 1))
            except Exception as e:
                last_err = e
                time.sleep(0.6 * (attempt + 1))
        with self._lock:
            self.failed_chunks += 1
        raise RuntimeError(f"Failed S3 chunk {url} after {self.max_retries} retries: {last_err}")

    def read_cube(self, z0: int, y0: int, x0: int, dz: int, dy: int, dx: int) -> np.ndarray:
        Z, Y, X = self.shape
        z1, y1, x1 = z0 + dz, y0 + dy, x0 + dx
        keys = [
            (cz, cy, cx)
            for cz in range(max(0, z0 // self.chunks[0]), min((Z - 1) // self.chunks[0], (z1 - 1) // self.chunks[0]) + 1)
            for cy in range(max(0, y0 // self.chunks[1]), min((Y - 1) // self.chunks[1], (y1 - 1) // self.chunks[1]) + 1)
            for cx in range(max(0, x0 // self.chunks[2]), min((X - 1) // self.chunks[2], (x1 - 1) // self.chunks[2]) + 1)
        ]
        with ThreadPoolExecutor(max_workers=10) as ex:
            fetched = list(ex.map(lambda k: self._fetch_chunk(*k), keys))
        out = np.full((dz, dy, dx), self.fill, dtype=self.dtype)
        for (cz, cy, cx), ch in zip(keys, fetched):
            sz0, sy0, sx0 = cz * self.chunks[0], cy * self.chunks[1], cx * self.chunks[2]
            oz0, oy0, ox0 = max(z0, sz0), max(y0, sy0), max(x0, sx0)
            oz1, oy1, ox1 = min(z1, sz0 + self.chunks[0]), min(y1, sy0 + self.chunks[1]), min(x1, sx0 + self.chunks[2])
            if oz1 > oz0 and oy1 > oy0 and ox1 > ox0:
                out[oz0 - z0 : oz1 - z0, oy0 - y0 : oy1 - y0, ox0 - x0 : ox1 - x0] = ch[
                    oz0 - sz0 : oz1 - sz0, oy0 - sy0 : oy1 - sy0, ox0 - sx0 : ox1 - sx0
                ]
        return out
