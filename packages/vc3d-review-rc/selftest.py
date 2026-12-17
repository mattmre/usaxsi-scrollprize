"""Offline end-to-end check on synthetic data, each command in a fresh process.

  python selftest.py NEW_DIRECTORY

Nothing is deleted afterwards; remove the directory yourself when done.
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HOME = Path(__file__).resolve().parent


def run(script, *args):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", CUDA_VISIBLE_DEVICES="")
    command = [sys.executable, "-B", "-X", "utf8", str(HOME / script), *map(str, args)]
    return subprocess.run(command, capture_output=True, text=True, env=env, timeout=600)


def main(work):
    results = {}

    def expect(name, completed, code):
        results[name] = completed.returncode == code
        if not results[name]:
            print(name, "returned", completed.returncode, completed.stderr[-2000:], file=sys.stderr)

    work = Path(work).resolve()
    work.mkdir()
    fixture = work / "fixture"
    expect("fixture", run("make_fixture.py", fixture), 0)
    case, zarr = fixture / "case.json", fixture / "volume.zarr"
    a, b = work / "from_zarr", work / "from_sections"
    expect("propose_zarr", run("propose_review.py", "propose", case, a, "--zarr", zarr), 0)
    expect("propose_sections", run("propose_review.py", "propose", case, b, "--sections", fixture / "sections.npz"), 0)
    expect("validate", run("validate_tifxyz.py", a, b), 0)
    exported = sorted(p.relative_to(a) for p in a.glob("review_*/*"))
    results["routes_give_identical_surfaces"] = len(exported) == 15 and all(
        (a / p).read_bytes() == (b / p).read_bytes() for p in exported
    )
    expect("existing_output_refused", run("propose_review.py", "propose", case, a, "--zarr", zarr), 2)

    obj = json.loads(case.read_bytes())

    def variant(name, **change):
        path = work / (name + ".json")
        path.write_text(json.dumps(dict(obj, **change)), encoding="utf8")
        return path

    for name, change in [
        ("reversed_depth_order", dict(start=[row[::-1] for row in obj["start"]])),
        ("unexpected_key", dict(answers=[])),
        ("absent_level", dict(level=1)),
    ]:
        command = run("propose_review.py", "propose", variant(name, **change), work / name, "--zarr", zarr)
        expect(name + "_refused", command, 2)

    broken = work / "broken.zarr"
    missing = shutil.ignore_patterns("1")  # drops every chunk plane and row numbered 1
    shutil.copytree(zarr, broken, ignore=missing)
    command = run("propose_review.py", "propose", case, work / "from_broken", "--zarr", broken)
    expect("missing_chunk_refused", command, 2)

    expect("status_default", run("propose_review.py", "status", a), 0)
    decision = ("decide", a, "--surface", 1, "--verdict", "reject", "--reviewer", "selftest")
    expect("decide", run("propose_review.py", *decision), 0)
    shown = run("propose_review.py", "status", a, "--case", case)
    results["decision_shown_others_deferred"] = "reject by selftest" in shown.stdout and shown.stdout.count(
        "deferred (unreviewed)"
    ) == 2
    edited = variant("edited_endpoint", end=[[d + 1.0 for d in row] for row in obj["end"]])
    expect("edited_case_is_stale", run("propose_review.py", "status", a, "--case", edited), 3)
    with (b / "vertices.csv").open("ab") as h:
        h.write(b"tampered\n")
    expect("tampered_output_refused", run("propose_review.py", "status", b), 2)

    print(json.dumps(results, indent=2, sort_keys=True))
    return 0 if all(results.values()) else 1


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python selftest.py NEW_DIRECTORY")
    sys.exit(main(sys.argv[1]))
