"""Minimal read-only local OME-Zarr v2 sampler for the original public CT convention."""

import hashlib
import json
from itertools import product
from pathlib import Path

import numpy as np
from scipy.ndimage import map_coordinates


def read(p):
    return json.loads(Path(p).read_bytes())


def sha(b):
    return hashlib.sha256(b).hexdigest()


class Volume:
    def __init__(self, folder, level):
        self.home = Path(folder).resolve(strict=True)
        if type(level) is not int or not 0 <= level <= 10:
            raise ValueError("invalid level")
        self.level = level
        mg = read(self.home / ".zattrs")["multiscales"][0]
        if [a["name"] for a in mg["axes"]] != ["z", "y", "x"]:
            raise ValueError("requires ZYX volume")
        (layer,) = [d for d in mg["datasets"] if d["path"] == str(level)]
        factors = layer.get("coordinateTransformations", [])
        if len(factors) != 1 or factors[0]["type"] != "scale":
            raise ValueError("use registered scalar level coordinates")
        scale = np.array(factors[0]["scale"], dtype=float)
        base = np.array(mg["datasets"][0]["coordinateTransformations"][0]["scale"], dtype=float)
        if not (
            base.shape == scale.shape == (3,)
            and (base > 0).all()
            and np.allclose(base, base[0])
            and np.allclose(scale / base, 2**level)
        ):
            raise ValueError("requires isotropic power-of-two levels")
        self.group = self.home / str(level)
        a = read(self.group / ".zarray")
        if (
            a["dtype"] != "|u1"
            or a["zarr_format"] != 2
            or a["order"] != "C"
            or a["filters"]
            or a.get("dimension_separator", ".") not in ("/", ".")
        ):
            raise ValueError("requires C-order scalar uint8 Zarr v2")
        self.shape = np.array(a["shape"], dtype=int)
        self.chunks = np.array(a["chunks"], dtype=int)
        if (
            self.shape.shape != (3,)
            or self.chunks.shape != (3,)
            or self.shape.min() < 2
            or self.chunks.min() < 1
            or self.chunks.max() > 256
        ):
            raise ValueError("shape")
        self.sep = a.get("dimension_separator", ".")
        self.codec = a.get("compressor")
        if self.codec and self.codec["id"] != "blosc":
            raise ValueError("only uncompressed and Blosc arrays")
        self.digests = {}

    def block(self, k):
        key = self.sep.join(map(str, k))
        path = self.group / key
        if not path.resolve().is_relative_to(self.home):
            raise ValueError("chunk path")
        b = path.read_bytes()
        self.digests[key] = sha(b)
        if self.codec:
            from numcodecs import blosc

            blosc.set_nthreads(1)
            if len(b) < 16 or int.from_bytes(b[4:8], "little") != int(np.prod(self.chunks)):
                raise ValueError("wrong packed shape")
            b = blosc.decompress(b)
        if len(b) != int(np.prod(self.chunks)):
            raise ValueError("incorrect chunk size")
        return np.frombuffer(b, dtype=np.uint8).reshape(self.chunks)

    def sample(self, q):
        if q.shape[-1] != 3 or not np.isfinite(q).all() or np.any(q < 0.0) or np.any(q >= self.shape - 1):
            raise ValueError("incomplete volume")
        lo = np.floor(q.reshape(-1, 3).min(0)).astype(int)
        hi = np.floor(q.reshape(-1, 3).max(0)).astype(int) + 1
        n = hi - lo + 1
        if np.prod(n) > 64000000:
            raise ValueError("expected one local oblique frame")
        blocks = set()
        flat = np.floor(q.reshape(-1, 3)).astype(int)
        counts = (self.shape + self.chunks - 1) // self.chunks
        for step in product((0, 1), repeat=3):
            bins = ((flat + step) // self.chunks).T
            code = np.unique(np.ravel_multi_index(bins, counts))
            blocks.update(zip(*np.unravel_index(code, counts)))
        a = np.zeros(tuple(n), np.uint8)
        for k in sorted(blocks):
            x = self.block(k)
            start = self.chunks * k
            l = np.maximum(start, lo)
            h = np.minimum(start + self.chunks, hi + 1)

            def take(origin):
                return tuple(slice(i, j) for i, j in zip(l - origin, h - origin))

            a[take(lo)] = x[take(start)]
        return map_coordinates(a, np.moveaxis(q - lo, -1, 0), order=1, output=np.float32, prefilter=False)


def planes(f):
    # f stores the origin in the working-level voxel-center frame and unit axes along, across and depth.
    rows = (np.arange(-40, 41, 20)[:, None] + [0, -1, 1]).ravel()
    y, x, z = np.meshgrid(rows, np.arange(-160, 161), np.arange(-80, 81), indexing="ij")
    q = np.stack((x, y, z), axis=-1).astype(float)
    x, y, z = np.meshgrid([0, -1, 1], np.arange(-60, 61), np.arange(-80, 81), indexing="ij")
    v = np.stack((x, y, z), axis=-1).astype(float)
    return tuple((a @ f[1:] + f[0])[..., ::-1] for a in (q, v))
