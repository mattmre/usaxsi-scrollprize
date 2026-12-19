# 2026-12-14 · Bridging 228-Voxel Scroll Gaps With Zero Seam Steps — and an Automatic Jump Alarm

## Why This Matters
Scroll tracers frequently recover two crisp patches separated by a damaged gap wider than a single `192³` model cube. Filling that gap smoothly is not enough if the bridge silently jumps onto a neighboring wrap and splices two unrelated columns of ancient text. **`sheetlock2d` v0.1.0** stitches wide gaps while holding existing edges bit-exact (`0.000 vox` seam) and emitting a zero-parameter warning score whenever two independent methods disagree.

## Results
- **ATLAS-15k, settings frozen beforehand** (99 patches, 26 scrolls, at least 250 vox from tuning patches):
  - `sheetlock_2d_hybrid_subvoxel`: mean error **0.420 vox**, 92.9% of vertices within 1 vox, seams matching the boundary exactly.
  - `FoldBridgeCore::forRawCT()` (`ScrollPrize/villa@400ed8b7`): 1.887 vox. Ours was better on 98 patches and worse on 1. Patches with an error above 8 vox fell from 45 to 8 of 99.
  - Official model decoder, pinned to the same boundary: 0.492 vox. Ours was better on 72 patches and worse on 26, but had one more patch with an error above 8 vox (8 vs 7).
  - Replacing the hidden interior of each patch with large random values and `NaN` did not change the output, so the solver does not read the answer.
- **Wide gaps** (16 cases, mean span 228 vox, wider than one 192³ model cube): mean error 4.152 vox for linear interpolation, **0.429 vox** for `sheetlock2d`.
- **Wrap-jump warning:** AUROC **0.859** on the 99 ATLAS patches and **0.869** on 52 unseen patches at 7.91 µm.
- **Where it does not help:** on those 52 patches the default mode (2.124 vox) did not beat linear interpolation (2.111 vox). The pinned official decoder was best (1.866 vox).
- **Figures:** [real-data overview](../visuals/sheetlock2d-vc3d-proof.png), [comparison with `FoldBridgeCore` on development patches](../visuals/sheetlock2d-111-vs-foldbridge.png), [three unseen scrolls](../visuals/sheetlock2d-unseen-3scrolls.png).

## Dropped
- "Virtual" neighbouring sheets added to the solver: worse on CT (better on 22 patches, worse on 42) and on model surfaces (21 and 33).
- CT-guided repair of four-sided holes: lost to the analytic Coons patch at every width tested.
- Re-centring surface volumes before running `ink_9um`: no improvement.
