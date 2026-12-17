# Machine-Checked Lean 4 Drift Bounds (`Drift.lean` & `Detector.lean`)

This directory contains **18 machine-checked Lean 4 theorems** (`0 sorry`, verified with standard Lean axioms `[propext, Classical.choice, Quot.sound]` only; see [`lean.json`](lean.json)) establishing the exact pointwise minimax limits for correcting common depth drift from bounded-error local reference pins, including robustness against up to one faulty reference reading.

## Core Mathematical Result

Given a Lipschitz-bounded common drift field (`|f(x) - f(y)| <= k * dist(x, y)`) and local drift observations `z_i` accurate within tolerance `e` on all but at most one faulty pin:

- **`Drift.lean` (`16` theorems):** Proves exact lower and upper envelopes (`below`, `above`), exact midpoint minimax optimality (`Drift.midpoint`, `Drift.minimax`), compatibility characterization (`Drift.fits_iff`), and exact single-fault omission guarantees (`Drift.omission_values`, `Drift.feasible_omission`, `Drift.one_bad_pin`).
- **`Detector.lean` (`2` theorems):** Proves that a **one-plane guarantee holds if and only if the feasible range spans at most two planes** (`Detector.metric`, `Detector.one_plane`).

## Empirical Verification & Honest Limits

- In our synthetic hard-fault benchmark (1 of 39 pins corrupted by `1.25–1.95` planes while remaining pairwise consistent), the bounded interval solver (`interval.py`) retained **282,135 / 283,416 rays (99.55%)** with **zero accepted errors above one plane** (vs 15 errors for local median and 3,599 for bilinear interpolation).
- **Honest scope disclosure:** These theorems certify the extra common-drift step under explicit Lipschitz and single-fault assumptions. A shared measurement bias or two simultaneous reversed witnesses defeats the guarantee; physical slope and fault rate on ancient papyrus remain empirically unmeasured.

## Run Local Python Unit Tests

```bash
python -m pip install numpy
python test_bounds.py
```

The Python tests exercise the interval solver. They do not compile Lean. The
proofs import Mathlib. The historical compiler and manifest hashes in
[lean.json](lean.json) identify a previous build. This directory does not
include the original Lake manifest or toolchain pin. To check both files,
copy them into the root of a compatible Mathlib project in a fresh directory.
Build Drift first so Detector can import its compiled module.

```bash
lake env lean -o Drift.olean Drift.lean
LEAN_PATH=".:$LEAN_PATH" lake env lean Detector.lean
```
