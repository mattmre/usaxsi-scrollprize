# Field Reports & Dispatches

Day-by-day reporting from our open Vesuvius Challenge research — what held up under testing, what failed, and why each finding matters for reading the buried scrolls of Herculaneum.

| Date | Report | Key takeaway |
|---|---|---|
| 2027-01-01 | [Which layer holds the ink?](2027-01-01_which-layer-holds-the-ink.md) | A new cross section shows how two traces converge. A test on five parts of the same scroll shows why a sharper mark can still leave us unsure where the ink belongs. |
| 2026-12-25 | [Half a sheet away](2026-12-25_half-a-sheet-away.md) | A shorter reach kept 89% of the ink ranking gain on two areas while meeting the fixed-offset limit. See the January 1 clarification. |
| 2026-12-24 | [Seeing through the page](2026-12-24_seeing-through-the-page.md) | Fragment fine-tuning failed on PHerc0841; wider spans passed real 7.91 µm scans and ±26 µm wobble, then exposed neighbor bleed-through inside PHerc0139. |
| 2026-12-23 | [Seventeen views, twice the depth](2026-12-23_seventeen-views-twice-the-depth.md) | Spreading 17 slices over twice the depth improved ink ranking on all four pieces. Extra training helped on three and hurt on the fourth. |
| 2026-12-21 | [The eleven gaps we should have left alone](2026-12-21_the-eleven-gaps-we-should-have-left-alone.md) | Straight lines followed 88 of 90 narrow crossings, then joined all 11 disconnected pairs in a wider test. |
| 2026-12-20 | [The line that moved with the grid](2026-12-20_the-line-that-moved-with-the-grid.md) | Moving the processing grid moved a seam on two strips. Smoothing it also closed more real gaps. |
| 2026-12-19 | [The danger of filling in the blanks](2026-12-19_the-danger-of-filling-in-the-blanks.md) | Smoothing improved ink ranking but filled more gaps between strokes on Fragment 1. |
| 2026-12-18 | [One missing border pixel changes thousands of processed values](2026-12-18_engineering-contracts-and-reference-limits.md) | Real `PHercParis4` 89-px halo = 0 diffs (88-px composed: 3,152; pooling −1 px: 10,160) & 0.954–0.965 layer lock; separate synthetic reference & 67–273 parent power limits |
| 2026-12-17 | [Grid alignment hits 48/52, while a blunt sanity check overturns flat-ink scores](2026-12-17_reproducibility-check-and-repository-preparation.md) | 41.53% "all ink" baseline & 0.473 → 0.996 label mismatch caught; grid alignment reaches 48/52 (1.369 vox); ±1-col window rescues 512 → 715 jump detections |
| 2026-12-16 | [Why a half-degree tilt ruins neighbor-guided scroll tracing](2026-12-16_multi-sheet-tracing-limits.md) | Known neighbors cut forecast error 34.6%, but ±0.5° tilt reverses the gain and automatic edit copying spoils 47 correct positions |
| 2026-12-15 | [Reading Greek ink inside 2.4 mm cubes — without unwrapping a whole scroll](2026-12-15_rectocube3d-and-pre-release-review.md) | 0.612 vs 0.272 AP on `PHerc0841 seg1` (collapses to 0.228 upside down); caught a 113°–118° cutout-origin orientation trap |
| 2026-12-14 | [Bridging 228-voxel scroll gaps with zero seam steps](2026-12-14_sheetlock2d-and-multicube-corridors.md) | 0.420 vox on ATLAS, 0.429 vox across 228-vox corridors, 0.869 jump-warning AUROC on unseen 7.91 µm scrolls |
| 2026-12-13 | [The simulated air-gap cliff before crushed papyrus layers blur together](2026-12-13_contact-physics-and-air-gap-cliff.md) | One-sided AP climbs 50.51% (9.5 vox) → 67.14% (11) → 84.20% (12) → 98.64% (14); historical jump risk 4.6× higher in tightest sheets |
| 2026-12-12 | [How auditing a "too good to be true" 0% false-alarm score saved the project](2026-12-12_synthetic-null-audit-and-review-tool.md) | Circular noise-copying flaw exposed (0% → 100% false alarms); moved from 0.1 mm patches to letter-scale 2.4 mm cubes |
| 2026-12-11 | [Why a classical solver beat a neural network — and 18 formal proofs for depth safety](2026-12-11_nedo-and-lean4-drift-bounds.md) | Classical PCG matched NeDO within 0.0002 AP without being fooled by false neighbors; 18 Lean 4 theorems proved single-fault drift bounds |
