# 2026-12-17 · Reproducibility Check and Repository Preparation

## Summary
Re-ran earlier benchmarks, tested two possible improvements, kept the existing defaults, and prepared this repository for release.

## Results
- **`rectocube3d` numbers repeated.** Average precision on `PHerc0841` was **62.06%** on `seg1` and **59.88%** on `seg2`, matching our earlier run. On the same 84 cubes, `ink_3d_dino_guided` scored 27.19% and 41.01%. Chance is 21.3% and 22.7%.
- **A simple average helps on some scrolls and hurts on others.** On 52 patches at 7.91 µm, taking the midpoint between linear interpolation and the pinned official decoder cut mean error from **2.111 to 1.408 vox** (95% CI of the change: −0.940 to −0.484), and patches with no error above 8 vox rose from 41 to 47. It also caused two new large errors (one `PHerc1667` patch went from 2.99 to 27.68 vox) and was worse on ATLAS (0.420 → 1.303 vox). **Not adopted**; it stays a comparison method for future work.
- **Allowing more sheets per crop did not pass.** Raising the cap from 44 to 88 gained 2.3 points of AP on `PHerc0841 seg1`, but added false layers in synthetic tests and took 1.9× as long. **Not adopted.**

## Repository
- Collected `sheetlock2d`, `rectocube3d`, `vc3d-review-rc`, the Lean 4 proofs, 10 figures from non-reserved regions, and upstream attributions.
- Still open: native VC3D testing, outside use, and a final license for `vc3d-review-rc`. The [release plan](../reports/DECEMBER-PROGRESS-PRIZE-ROADMAP.md) has the full list.
