# 2026-12-11 · Why a Classical Solver Beat a Neural Network — and 18 Formal Proofs for Depth Safety

## Why This Matters
When unrolling charred papyrus, a newer neural model is not automatically safer than decades-old physics math. Testing a pretrained neural deformable optimizer (`zhojyu/nedo`, 113,574 parameters) against classical Preconditioned Conjugate Gradient (PCG) on real Herculaneum fragments showed complexity added virtually no accuracy while making the trace easy to fool — whereas 18 machine-checked **Lean 4** proofs established exactly when a depth correction can be mathematically guaranteed within a single scan slice.

## Verified Receipts
- **18 Lean 4 theorems (no `sorry`):** [`formal/drift-bounds-lean4/Drift.lean`](../formal/drift-bounds-lean4/Drift.lean) (`16` theorems) and [`Detector.lean`](../formal/drift-bounds-lean4/Detector.lean) (`2` theorems) prove that under Lipschitz common drift and up to one faulty reference pin, a one-plane guarantee holds **if and only if** the feasible envelope spans at most two planes.
- **Hard-Fault Synthetic Stress Test:** Retained **282,135 / 283,416 rays (99.55%)** with **0 accepted errors > 1 plane** when 1 of 39 pins was corrupted by `1.25–1.95` planes while staying pairwise consistent (vs 15 errors for local median and 3,599 for bilinear interpolation).
- **Where to Measure Matters Most:** On 158 registered `PHerc0139` windows, relocating two columns of fit points inside a 200-vox gap boosted intact coverage from **47.91% → 90.90%** at the same 38 XYZ observations and cut missing-middle false accepts from **102 → 3**.

## Honest Negative Control
- On exposed Fragments F1/F3, NeDO (`0.665228` / `0.642437` AP) differed from classical PCG (`0.665134` / `0.642264` AP) by `< 0.0002` AP, while a coherent neighbor fooled NeDO at `2,195/2,200` unsupported positions. **Decision:** Keep classical PCG as reference and retire NeDO for real ink detection.
