# VC3D import checklist

**Status: VC3D native import unverified.** No step below has been performed. VC3D was not run.

What has been checked: the exported folders have the same `meta.json` keys, `format`, `type` and single-channel float32 layout as publicly released TIFXYZ samples. That is a structural match, not an import.

Differences from those samples that could matter:

* Grid is 5 × 11, far smaller than released segments.
* `scale` is `1 / (20 × 2^level)`; samples inspected used 0.05.
* `uuid` is the folder name `review_<tag>_<n>`.
* TIFFs are uncompressed; some samples are tiled LZW.

To verify, on a copy of a volume package:

- [ ] Record the VC3D version and build.
- [ ] Run `python validate_tifxyz.py <output>` and keep the report.
- [ ] Add one `review_*` folder where that VC3D version looks for segments, outside any production project.
- [ ] Confirm it appears in the segment list without errors.
- [ ] Open it against the **same volume and level-0 coordinate system** used to make it.
- [ ] At three or more vertices, compare the position VC3D shows with `vertices.csv`, including axis order and the half-voxel convention.
- [ ] Confirm the surface renders and is not flipped or mirrored.
- [ ] Confirm VC3D does not merge it into an existing segment.
- [ ] Save screenshots and write down the result, including a failure.

Until every box is checked for a named version, keep saying "unverified".
