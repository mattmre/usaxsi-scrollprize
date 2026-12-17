"""Generate a small synthetic CT case for offline self-testing. No scroll data is involved.

  python make_fixture.py NEW_DIRECTORY

Writes volume.zarr (OME-Zarr v2, level 2 only, uncompressed), case.json and sections.npz.
Three smooth bowed ridges stand in for sheets. Success on them says nothing about real scrolls.
"""

import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True

import numpy as np

from core.volume import Volume, planes

SEED = 20261212
SHAPE = (200, 240, 360)  # z, y, x at the working level
CHUNK = 64
LEVEL = 2
NATIVE_UM = 8.0
ANGLE = np.deg2rad(20.0)
FRAME = np.array(
    [
        [180.0, 120.0, 100.0],  # origin XYZ, working-level voxel centers
        [np.cos(ANGLE), np.sin(ANGLE), 0.0],  # along
        [-np.sin(ANGLE), np.cos(ANGLE), 0.0],  # across
        [0.0, 0.0, 1.0],  # depth
    ]
)
OFFSETS = (-30.0, 0.0, 30.0)


def sheet(i, u, v):
    """Depth of synthetic sheet i at along u and across v."""
    return OFFSETS[i] + 12.0 * np.cos(np.pi * u / 360.0) + 0.04 * v


def intensity():
    rng = np.random.Generator(np.random.PCG64(SEED))
    out = np.empty(SHAPE, np.uint8)
    origin, along, across, depth = FRAME
    y, x = np.meshgrid(np.arange(SHAPE[1]), np.arange(SHAPE[2]), indexing="ij")
    for z in range(SHAPE[0]):
        p = np.stack([x - origin[0], y - origin[1], np.full(x.shape, z - origin[2])], axis=-1)
        u, v, w = p @ along, p @ across, p @ depth
        ridge = np.max([np.exp(-((w - sheet(i, u, v)) ** 2) / (2 * 3.0**2)) for i in range(3)], axis=0)
        noise = rng.integers(-8, 9, size=x.shape)
        out[z] = np.clip(np.rint(40 + 170 * ridge + noise), 0, 255).astype(np.uint8)
    return out


def write_json(path, obj):
    with path.open("xb") as h:
        h.write((json.dumps(obj, indent=2, sort_keys=True) + "\n").encode())


def write_zarr(root, data):
    root.mkdir()
    write_json(root / ".zgroup", {"zarr_format": 2})
    datasets = [
        {"path": str(k), "coordinateTransformations": [{"type": "scale", "scale": [NATIVE_UM * 2**k] * 3}]}
        for k in range(LEVEL + 1)
    ]
    axes = [{"name": n, "type": "space", "unit": "micrometer"} for n in "zyx"]
    write_json(root / ".zattrs", {"multiscales": [{"version": "0.4", "axes": axes, "datasets": datasets}]})
    group = root / str(LEVEL)
    group.mkdir()
    write_json(
        group / ".zarray",
        dict(
            zarr_format=2,
            shape=list(data.shape),
            chunks=[CHUNK] * 3,
            dtype="|u1",
            compressor=None,
            fill_value=0,
            order="C",
            filters=None,
            dimension_separator="/",
        ),
    )
    counts = [(n + CHUNK - 1) // CHUNK for n in data.shape]
    for index in np.ndindex(*counts):
        block = np.zeros((CHUNK,) * 3, np.uint8)
        part = data[tuple(slice(i * CHUNK, (i + 1) * CHUNK) for i in index)]
        block[tuple(slice(0, n) for n in part.shape)] = part
        path = group.joinpath(*map(str, index))
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as h:
            h.write(block.tobytes())


def case():
    rows = (-40.0, 0.0, 40.0)
    return dict(
        frame=FRAME.tolist(),
        level=LEVEL,
        native_um=NATIVE_UM,
        start=[[round(float(sheet(i, -160.0, v)), 4) for i in range(3)] for v in rows],
        end=[[round(float(sheet(i, 160.0, v)), 4) for i in range(3)] for v in rows],
        check=[[round(float(sheet(i, 0.0, v)), 4) for i in range(3)] for v in (-60.0, 60.0)],
        cross_source="primary",
    )


def make(folder):
    folder = Path(folder)
    folder.mkdir()
    write_zarr(folder / "volume.zarr", intensity())
    write_json(folder / "case.json", case())
    volume = Volume(folder / "volume.zarr", LEVEL)
    longitudinal, transverse = planes(FRAME)
    rows = volume.sample(longitudinal).reshape(5, 3, 321, 161)
    with (folder / "sections.npz").open("xb") as h:
        np.savez(h, rows=rows, cross=volume.sample(transverse))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python make_fixture.py NEW_DIRECTORY")
    make(sys.argv[1])
    print("synthetic fixture written")
