# 2026-12-11 · Deformable Readers (NeDO vs PCG) & 18 Lean 4 Drift-Bound Theorems

## Summary
Tested pretrained Neural Deformable Optimizer (`zhojyu/nedo`, 113,574-parameter gradient update network) against classical Preconditioned Conjugate Gradient (PCG) on inverse two-sheet papyrus deformation and exposed EduceLab fragments F1/F3, and formalized exact pointwise drift-correction bounds in **Lean 4**.

## Verified Receipts
- **18 Lean 4 theorems (no `sorry`):** [`formal/drift-bounds-lean4/Drift.lean`](../formal/drift-bounds-lean4/Drift.lean) (`16` theorems) and [`Detector.lean`](../formal/drift-bounds-lean4/Detector.lean) (`2` theorems) prove that under Lipschitz common drift and up to one faulty reference pin, a one-plane guarantee holds **if and only if** the feasible envelope spans at most two planes.
- **Hard-Fault Synthetic Stress Test:** Retained **282,135 / 283,416 rays (99.55%)** with **0 accepted errors > 1 plane** when 1 of 39 pins was corrupted by `1.25–1.95` planes while staying pairwise consistent (vs 15 errors for local median and 3,599 for bilinear interpolation).
- **Where to Measure Matters Most:** On 158 registered `PHerc0139` windows, relocating two columns of fit points inside a 200-vox gap boosted intact coverage from **47.91% → 90.90%** at the same 38 XYZ observations and cut missing-middle false accepts from **102 → 3**.

## Honest Negative Control
- On exposed Fragments F1/F3, NeDO (`0.665228` / `0.642437` AP) differed from classical PCG (`0.665134` / `0.642264` AP) by `< 0.0002` AP, while a coherent neighbor fooled NeDO at `2,195/2,200` unsupported positions. **Decision:** Keep classical PCG as reference and retire NeDO for real ink detection.
