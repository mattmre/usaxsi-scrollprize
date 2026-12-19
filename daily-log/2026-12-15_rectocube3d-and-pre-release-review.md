# 2026-12-15 · Reading Greek Ink Inside 2.4 mm Cubes — Without Unwrapping a Whole Scroll

## Why This Matters
Tracing an entire crushed Herculaneum scroll before looking for a single word can take weeks of painstaking manual work. **`rectocube3d` v0.1.0rc2** tests whether faint carbon ink can be scouted directly inside small `256³` (`≤ 2.5 mm`) X-ray cubes — finding local sheets with `surface_m7_nnunet`, flattening them in place, reading strokes with `reader-v4` and `reader-v3`, and proving real signal by collapsing to chance when deliberately flipped to the back face.

## Results (158 shared `256³` cubes, no failed chunks)
"Mesh reference" means the same ink readers run on a published reference mesh. It measures sheet recovery, not ink truth. `m2p2` takes the maximum over ±2 voxels of depth.

- **`PHerc0841 seg1`** (human ink labels, chance 0.213, mesh reference 0.728): AP **0.571** at the exact depth and **0.612** with `m2p2`, against 0.258 and 0.272 for `ink_3d_dino_guided`. That is about 6.8 times the margin over chance on this strip. On `seg2` the figure is about 2.0 times. With recto and verso flipped, our own score falls to 0.228, close to chance.
- **`PHerc0343 w047`**: correlation with the mesh reference **+0.869** exact and **+0.909** `m2p2`, against +0.078 and +0.090.
- **`PHerc0211`, lower two-thirds** (not reserved): correlation **+0.620** `m2p2`, against +0.437. At the exact depth the baseline was slightly ahead (0.414 vs 0.403). Bleed from neighbouring sheets was about −0.04, against about +0.5.
- **Speed and recovery:** 8.29 s per cube on an NVIDIA L4 in `bf16`. After we deleted and corrupted output chunks on purpose, `--resume` restored them exactly.
- **Not released:** an experimental version that splits each crop into overlapping `160³` sub-cubes raised exact-depth AP on `PHerc0841 seg1` from 0.571 to 0.676. It is not in this package.
- **Figures:** [`PHerc0841`](../visuals/rectocube3d-pherc0841-true-aspect.png), [`PHerc0343`](../visuals/rectocube3d-pherc0343-true-aspect.png), [`PHerc0211`](../visuals/rectocube3d-pherc0211-lower-true-aspect.png).

## Problems found in review
- **Cutout origin:** when a small cutout with local coordinates is combined with a whole-scroll umbilicus, the radial direction can be wrong by **113°–118°**. Use a full-volume z-range, or an umbilicus in the cutout's own coordinates, until the tool accepts an explicit volume origin.
- **Dropped:** a 3D U-Net trained from scratch (AP 0.285 and 0.242, near chance) and an extra calibration step (no AP gain).
