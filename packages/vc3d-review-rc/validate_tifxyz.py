"""Structural validator for TIFXYZ surface folders. It checks file structure, not correctness.

  python validate_tifxyz.py FOLDER [FOLDER ...] [--reference SAMPLE_FOLDER]

FOLDER is one TIFXYZ surface (x.tif, y.tif, z.tif, meta.json) or a directory holding several.
--reference compares layout against a TIFXYZ sample you obtained yourself; none is bundled.
A passing result does NOT show that any particular application can import the surface.
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import tifffile

AXES = ("x", "y", "z")
INVALID = -1.0  # marker for absent vertices in publicly released TIFXYZ surfaces


def surfaces(folder):
    folder = Path(folder)
    if (folder / "meta.json").is_file():
        return [folder]
    found = sorted(p.parent for p in folder.glob("*/meta.json"))
    if not found:
        raise ValueError("no meta.json under " + folder.name)
    return found


def layout(folder):
    """Tag-level description. Reads no pixel data."""
    meta = json.loads((folder / "meta.json").read_bytes())
    planes = {}
    for axis in AXES:
        with tifffile.TiffFile(folder / (axis + ".tif")) as tif:
            page = tif.pages[0]
            planes[axis] = dict(
                pages=len(tif.pages),
                shape=list(page.shape),
                dtype=str(page.dtype),
                samples=int(page.samplesperpixel),
                compression=page.compression.name,
                tiled=bool(page.is_tiled),
            )
    return meta, planes


def check(folder):
    errors, warnings = [], []
    meta, planes = layout(folder)
    if meta.get("format") != "tifxyz":
        errors.append("meta.format must be tifxyz")
    if meta.get("type") != "seg":
        errors.append("meta.type must be seg")
    if not isinstance(meta.get("uuid"), str) or not meta.get("uuid"):
        errors.append("meta.uuid must be a non-empty string")
    scale = meta.get("scale")
    if not (isinstance(scale, list) and len(scale) == 2 and all(isinstance(s, (int, float)) and s > 0 for s in scale)):
        errors.append("meta.scale must be two positive numbers")
    for axis, plane in planes.items():
        if plane["pages"] != 1 or len(plane["shape"]) != 2 or plane["samples"] != 1:
            errors.append(axis + ".tif must be one single-channel 2D image")
        if plane["dtype"] != "float32":
            errors.append(axis + ".tif must be float32")
    if len({tuple(p["shape"]) for p in planes.values()}) != 1:
        errors.append("x, y and z shapes differ")
    if errors:
        return dict(errors=errors, warnings=warnings, planes=planes)
    try:
        data = np.stack([tifffile.imread(folder / (a + ".tif")) for a in AXES], axis=-1)
    except (ValueError, KeyError) as error:  # optional codec absent; report it, never pass silently
        errors.append(f"pixel data not decoded ({type(error).__name__}: {error})")
        return dict(errors=errors, warnings=warnings, planes=planes)
    if not np.isfinite(data).all():
        errors.append("non-finite coordinates")
    absent = np.all(data == INVALID, axis=-1)
    valid = ~absent
    if not valid.any():
        errors.append("no valid vertex")
    elif data[valid].min() < 0:
        errors.append("negative coordinate on a vertex that is not marked wholly absent with -1")
    elif np.any(data[valid][:, 2] == 0):
        warnings.append("z == 0 on some vertices; some tools treat this as absent")
    bbox = meta.get("bbox")
    if valid.any():
        expected = np.array([data[valid].min(0), data[valid].max(0)], dtype=float)
        if not (np.shape(bbox) == (2, 3) and np.allclose(np.array(bbox, dtype=float), expected, atol=1e-2, rtol=0)):
            warnings.append("meta.bbox does not match the extent of valid vertices")
    return dict(
        errors=errors,
        warnings=warnings,
        planes=planes,
        vertices=int(valid.size),
        absent_vertices=int(absent.sum()),
    )


def compare(folder, reference):
    meta, planes = layout(folder)
    ref_meta, ref_planes = layout(reference)
    same = {
        "meta_keys": sorted(meta) == sorted(ref_meta),
        "format": meta.get("format") == ref_meta.get("format"),
        "type": meta.get("type") == ref_meta.get("type"),
        "scale_length": len(meta.get("scale", [])) == len(ref_meta.get("scale", [])),
    }
    for axis in AXES:
        for key in ("pages", "dtype", "samples"):
            same[f"{axis}.{key}"] = planes[axis][key] == ref_planes[axis][key]
    differs = {
        "grid_shape": [planes["x"]["shape"], ref_planes["x"]["shape"]],
        "compression": [planes["x"]["compression"], ref_planes["x"]["compression"]],
        "scale": [meta.get("scale"), ref_meta.get("scale")],
    }
    return dict(structure_matches=all(same.values()), checks=same, informational_output_vs_reference=differs)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folders", nargs="+")
    p.add_argument("--reference", type=Path)
    args = p.parse_args(argv)
    report, ok = {}, True
    for folder in args.folders:
        for surface in surfaces(folder):
            entry = check(surface)
            if args.reference:
                entry["reference"] = compare(surface, args.reference)
                ok &= entry["reference"]["structure_matches"]
            ok &= not entry["errors"]
            report[surface.name] = entry
    report = dict(structurally_valid=ok, native_import="unverified", surfaces=report)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
