"""Offline, review-only sheet-position proposals from a CT volume and 24 hand marks.

  propose CASE OUTPUT (--sections NPZ | --zarr DIR [--cross NPY])
  decide  OUTPUT --surface N --verdict defer|reject|keep-for-manual-editing --reviewer NAME
  status  OUTPUT [--case CASE]

Every surface starts deferred, sheet identity is always unresolved, and nothing is merged.
"""

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

for var in (
    "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS",
    "OMP_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
    "BLIS_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
):
    os.environ[var] = "1"
sys.dont_write_bytecode = True
HOME = Path(__file__).resolve().parent

import numpy as np

import overlay
from core import baseline

VERDICTS = ("defer", "reject", "keep-for-manual-editing")
CODE = ("propose_review.py", "overlay.py", "core/baseline.py", "core/flow.py", "core/solver.py", "core/volume.py")


def file_sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def verify_core():
    record = json.loads((HOME / "core" / "provenance.json").read_bytes())
    for name, expected in record["core_sha256"].items():
        if file_sha(HOME / "core" / name) != expected:
            raise RuntimeError("changed numerical source core/" + name)
    return record


def propose(args):
    record = verify_core()
    output = Path(args.output).resolve()
    if output.exists():
        raise FileExistsError(f"output must be a new directory: {args.output}")
    if args.zarr and output.is_relative_to(Path(args.zarr).resolve()):
        raise ValueError("keep outputs outside source volume")
    if not output.parent.is_dir():
        raise ValueError("destination parent must exist")
    case = Path(args.case).read_bytes()
    obj = json.loads(case)
    frame, start, end, check = baseline.validate(obj)
    rows, cross, refs = baseline.load_inputs(args, obj, frame)
    values, audit = baseline.estimate(rows, cross, start, end, check)
    xyz = baseline.world(values["local"][baseline.KEEP], frame, obj["level"])
    if not np.isfinite(xyz).all() or xyz.min() < 0:
        raise ValueError("candidate left the physical coordinate range")
    if args.zarr:
        shape = baseline.Volume(args.zarr, obj["level"]).shape[::-1]
        if np.any(xyz >= shape * (2 ** obj["level"])):
            raise ValueError("candidate left the volume")
    tag = baseline.digest(case + rows.tobytes() + cross.tobytes())
    output.mkdir()
    (output / "REVIEW-ONLY.txt").write_text(baseline.STATUS + "\n", encoding="utf8")
    baseline.export_tifxyz(output, xyz, obj["level"], tag)
    for name, value in values.items():
        np.save(output / (name + ".npy"), value, allow_pickle=False)
    overlay.write_images(output / "overlays", rows, cross, obj, values)
    overlay.write_table(output / "vertices.csv", values, xyz)
    contents = {p.relative_to(output).as_posix(): file_sha(p) for p in sorted(output.rglob("*")) if p.is_file()}
    audit.update(
        case_sha256=baseline.digest(case),
        input_sha256=tag,
        inputs=refs,
        level=obj["level"],
        native_um=obj["native_um"],
        cross_source=obj["cross_source"],
        sheet_identity="unresolved",
        default_decision="deferred",
        vc3d_native_import="unverified",
        frame_determinant=round(float(np.linalg.det(frame[1:])), 9),
        source_sha256=record["upstream_sha256"],
        code={name: file_sha(HOME / name) for name in CODE},
        files=contents,
    )
    baseline.write_json(output / "review.json", audit)
    print(baseline.STATUS)
    print("All three surfaces are DEFERRED until a person records a decision.")
    print("Center pair checks:", audit["cross_pair_gate"])
    print("Review flags by category:", {k: len(v) for k, v in audit["flags"].items()})


def load_review(folder):
    folder = Path(folder).resolve()
    path = folder / "review.json"
    if not path.is_file():
        raise ValueError("incomplete or foreign output: review.json is missing")
    review = json.loads(path.read_bytes())
    for name, expected in review["files"].items():
        target = (folder / name).resolve()
        if not target.is_relative_to(folder) or not target.is_file() or file_sha(target) != expected:
            raise ValueError("output changed or incomplete since proposal: " + name)
    return folder, review, file_sha(path)


def decide(args):
    folder, review, review_sha = load_review(args.output)
    if not args.reviewer.strip():
        raise ValueError("a named reviewer is required")
    record = dict(
        surface=args.surface,
        verdict=args.verdict,
        reviewer=args.reviewer,
        note=args.note,
        sheet_identity="unresolved",
        review_sha256=review_sha,
        case_sha256=review["case_sha256"],
    )
    with (folder / "decisions.jsonl").open("ab") as h:
        h.write((json.dumps(record, sort_keys=True) + "\n").encode())
    print(f"surface {args.surface}: {args.verdict} recorded. No surface was merged or modified.")


def status(args):
    folder, review, review_sha = load_review(args.output)
    if args.case and file_sha(args.case) != review["case_sha256"]:
        print("STALE: the case file changed after this proposal. All its decisions are void.")
        print("Run propose again into a new directory.")
        return 3
    latest = {}
    log = folder / "decisions.jsonl"
    if log.is_file():
        for line in log.read_bytes().splitlines():
            record = json.loads(line)
            if record["review_sha256"] == review_sha:
                latest[record["surface"]] = record
    for i in range(3):
        record = latest.get(i)
        text = "deferred (unreviewed)" if record is None else f"{record['verdict']} by {record['reviewer']}"
        print(f"surface {i}: {text}; sheet identity unresolved")
    return 0


def parse(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)
    a = sub.add_parser("propose", help="write a new review folder")
    a.add_argument("case", type=Path)
    a.add_argument("output", type=Path)
    g = a.add_mutually_exclusive_group(required=True)
    g.add_argument("--sections", type=Path, help="float or uint8 NPZ containing rows and cross")
    g.add_argument("--zarr", type=Path, help="local Zarr v2 root")
    a.add_argument("--cross", type=Path, help="pre-aligned transverse NPY for a second acquisition")
    b = sub.add_parser("decide", help="record a human verdict")
    b.add_argument("output", type=Path)
    b.add_argument("--surface", type=int, choices=(0, 1, 2), required=True)
    b.add_argument("--verdict", choices=VERDICTS, required=True)
    b.add_argument("--reviewer", required=True)
    b.add_argument("--note", default="")
    c = sub.add_parser("status", help="show current verdicts")
    c.add_argument("output", type=Path)
    c.add_argument("--case", type=Path, help="current case file, to detect edits made after the proposal")
    return p.parse_args(argv)


def main(argv=None):
    args = parse(argv)
    try:
        return {"propose": propose, "decide": decide, "status": status}[args.command](args) or 0
    except (ValueError, OSError, KeyError) as error:
        print(f"refused: {type(error).__name__}: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
