# Development Log

Dated notes on what we tried, what worked and what failed. Unless an entry links to a file in this repository, its numbers come from our own runs, and the raw outputs are not included here.

| Date | Entry | Main results |
|---|---|---|
| 2026-12-18 | [One missing border pixel corrupts 10,000 scroll readings](2026-12-18_engineering-contracts-and-reference-limits.md) | Exact 89-px halo = 0 diffs across 327,680 real pixels (−1 px breaks up to 10,160); 0.954–0.965 adjacent-depth papyrus lock; clean-to-noisy linear reversal; 67–273 independent regions needed |
| 2026-12-17 | [Grid alignment hits 48/52, while a blunt sanity check overturns flat-ink scores](2026-12-17_reproducibility-check-and-repository-preparation.md) | 41.53% "all ink" baseline & 0.473 → 0.996 label mismatch caught; grid alignment reaches 48/52 (1.369 vox); ±1-col window rescues 512 → 715 jump detections |
| 2026-12-16 | [How far neighbouring sheets help tracing](2026-12-16_multi-sheet-tracing-limits.md) | Known neighbours cut forecast error by 34.6%, but a half-degree bearing error cancels the gain |
| 2026-12-15 | [`rectocube3d` v0.1.0rc2 and pre-release review](2026-12-15_rectocube3d-and-pre-release-review.md) | AP 0.612 vs 0.272 for `ink_3d_dino_guided` on `PHerc0841 seg1`; cutout-origin problem found |
| 2026-12-14 | [`sheetlock2d` v0.1.0, wide gaps and a wrap-jump warning](2026-12-14_sheetlock2d-and-multicube-corridors.md) | 0.420 vox vs 0.492 (pinned official decoder) and 1.887 (`FoldBridgeCore`) on ATLAS; no gain over linear on 52 patches at 7.91 µm |
| 2026-12-12 | [A false result caught, and a VC3D review tool](2026-12-12_synthetic-null-audit-and-review-tool.md) | An apparent 0% false-alarm rate became 100% once a generator error was fixed |
| 2026-12-11 | [Deformable readers and Lean 4 drift bounds](2026-12-11_nedo-and-lean4-drift-bounds.md) | No real-ink gain from NeDO over a classical solver; 18 Lean 4 theorems on drift correction |
