# Contributing

Reports from real segments are the most useful contribution, especially failures. Please open an issue with the command you ran, the commit, the scroll and z-range, and a before/after screenshot.

## What to try

1. **`sheetlock2d` on a real VC3D hole or gap**
   - Run `sheetlock2d repair-holes input.tifxyz repaired.tifxyz`, then open the result in [VC3D](https://github.com/ScrollPrize/villa/tree/main/volume-cartographer).
   - Run `sheetlock2d bridge-tifxyz` with `--abstain-above 0.777` and look at both the accepted and refused bridges. Gaps wider than 160 vox use a different mode that **ignores** this threshold, so check those by eye.
   - At 7.91 µm, compare `--mode decoder_pinned` with the default, which did not beat linear interpolation in our tests.
   - Tell us about seam mismatches, wrap jumps, or trouble importing into VC3D.
2. **`rectocube3d` on a z-range outside the reserved regions**
   - Run `rectocube3d infer-zroi` with `--resume` and check that the OME-Zarr output opens in your viewer.
   - The tool does **not** check reserved regions. Look up your scroll's limit first.
3. **`vc3d-review-rc`**
   - We would like to know whether its proposals are useful and whether the output opens in VC3D. Released under the [MIT License](packages/vc3d-review-rc/LICENSE).

## Rules for pull requests and issues

- **Never train, tune or calibrate on reserved regions** (`[floor(2Z/3), Z)` of the [13 listed scrolls](THIRD_PARTY_NOTICES.md#reserved-regions)), and do not post Fragment 4 data.
- **Do not commit CT volumes or model weights.** Link to the pinned source and give a SHA-256 instead.
- **Keep negative results.** If a method loses to linear interpolation, a Coons patch or `FoldBridgeCore`, say so and by how much.
- **Run the tests** listed in the [README](README.md#tests).
