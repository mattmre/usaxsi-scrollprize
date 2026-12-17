# Sheet-position proposals for human review

**Release candidate. Unsubmitted. Not validated as assistance.**

Given a small oblique patch of a CT volume and 24 hand-marked depths, this tool proposes three short surfaces between the marked ends and writes them as review-only TIFXYZ grids with overlay images. A person has to accept or reject every surface. The tool cannot say which sheet a surface belongs to.

**No person has used it.** There is no measurement of saved time, fewer errors or any other operator benefit. Do not describe its output as verified, corrected or assisted segmentation.

## Quick Start

Python 3.11 was used for testing. Other versions are untested.

```
python -m pip install -r requirements.txt
python selftest.py selftest_work
```

`selftest.py` builds a synthetic volume, runs every command and prints one `true` or `false` per check. It needs a directory that does not exist yet and deletes nothing.

To try the commands one at a time:

```
python make_fixture.py demo
python propose_review.py propose demo/case.json out --zarr demo/volume.zarr
python validate_tifxyz.py out
python propose_review.py status out --case demo/case.json
python propose_review.py decide out --surface 1 --verdict reject --reviewer you --note "why"
```

All processing is local and single-threaded on the CPU. The code makes no network calls.

## What you supply

### case.json

Exactly these seven keys. Any other key is refused.

| Key | Meaning |
|---|---|
| `frame` | 4 × 3, XYZ. Row 0 is the patch origin in **working-level voxel-center coordinates**. Rows 1–3 are orthonormal unit axes: along, across, depth. |
| `level` | Integer pyramid level 0–10 that `frame` and all depths refer to. |
| `native_um` | Native voxel pitch in micrometres. Recorded, not used in the computation. |
| `start`, `end` | 3 × 3 depths at along = −160 and +160. Rows are across = −40, 0, +40. Columns are three tracks in strictly increasing depth. |
| `check` | 2 × 3 depths at along = 0, across = −60 and +60. |
| `cross_source` | `primary` or `aligned-secondary`. |

Depths are voxels along the depth axis, within −80 to 80. That is 24 marks: 18 at the ends and 6 for the check.

### CT samples: one of two routes

**`--zarr DIR`**, a local OME-Zarr **v2** directory:

* `.zattrs` has `multiscales[0]` with axes named `z`, `y`, `x`.
* Each dataset path is its level number and carries one `scale` transform. The first dataset is isotropic and level *L* is exactly 2^L times it.
* `<level>/.zarray`: dtype `|u1`, order `C`, no filters, chunks no larger than 256, `dimension_separator` `/` or `.`, compressor `null` or Blosc (Blosc needs `numcodecs`).
* Every chunk the patch touches must exist. A missing chunk is refused, never filled with `fill_value`.

The patch is sampled trilinearly.

**`--sections FILE.npz`** holding exactly `rows` and `cross`, values 0–255:

* `rows`, shape (5, 3, 321, 161): across −40…40 step 20; across offset 0, −1, +1; along −160…160; depth −80…80.
* `cross`, shape (3, 121, 161): along offset 0, −1, +1; across −60…60; depth −80…80.

`--cross FILE.npy` supplies a pre-registered transverse section from a second scan with the `--zarr` route. The tool does not register scans.

With `cross_source` = `primary`, the two sections must agree exactly at their shared center column.

## What you get

```
out/
  review.json          checks, flags, input and file hashes
  review_<tag>_<0..2>/ x.tif y.tif z.tif meta.json REVIEW-ONLY.txt
  overlays/            row_0..4 raw and overlay PNG, cross raw and overlay PNG
  vertices.csv         one line per exported vertex
  *.npy                intermediate arrays
  decisions.jsonl      appears after the first `decide`
```

### TIFXYZ format notes

* Three separate surfaces, each a **5 row × 11 column** grid. Vertex spacing is 20 working voxels, so a surface covers only **200 × 80 working voxels**. This is a small patch tool, not a segmentation.
* `x.tif`, `y.tif`, `z.tif`: single-page, single-channel, float32, uncompressed.
* Coordinates are **level-0 voxel centers**: `L0 = (v + 0.5) × 2^level − 0.5`.
* `meta.json`: `format: "tifxyz"`, `type: "seg"`, `uuid`, `scale: [s, s]` with `s = 1 / (20 × 2^level)`, `bbox: [[min xyz], [max xyz]]`.
* Every vertex is present. The export has no holes and uses no absent-vertex marker.
* Surface number 0–2 is the order of the depths you supplied. It is not a wrap number or sheet identity.

`validate_tifxyz.py` checks file structure only. `--reference SAMPLE` compares layout against a TIFXYZ surface you downloaded yourself; none is bundled. Reading LZW-compressed samples needs `imagecodecs`. See [VC3D-IMPORT-CHECKLIST.md](VC3D-IMPORT-CHECKLIST.md): **VC3D native import unverified.**

## Review workflow: defer or reject

1. Open `overlays/`. Compare each raw image with its overlay. Yellow is the straight line between your marks, cyan the proposal, magenta your marks, green the transverse path, and a red dot a flagged vertex.
2. Check `review.json` and `vertices.csv`.
3. Record `defer`, `reject` or `keep-for-manual-editing` for each surface. A surface with no record is **deferred**.

There is no accept or merge command. `keep-for-manual-editing` means you intend to edit and verify the surface in another tool.

If you edit any mark, run `propose` again into a new directory. `status --case` reports the old output as stale, and old decisions do not carry over. A changed or incomplete output folder is refused.

### Flags

| Flag | Raised when |
|---|---|
| `nonpositive_separation` | neighbouring proposals touch or cross |
| `overlapping_8_voxel_depth_bands` | their gap is 16 voxels or less |
| `disagreement_over_8` | forward and backward paths differ by more than 8 voxels |
| `aperture_spread_over_4` | the four smoothing settings differ by more than 4 voxels |
| `outside_section` | a depth leaves the sampled ±80 voxels |

`cross_pair_gate` reports a center-only check for each adjacent pair. **A passing gate and an empty flag list are not evidence that a surface is right.** See below.

## Known Limitations and Negative Evidence

All figures come from development tests on four specimens (PHerc0172, PHerc0500P2, PHerc0841, PHerc0009B). The reference is the same published registration that supplied the end marks, not independent physical ground truth. The data and test harness are not included, so you cannot reproduce these figures from this package.

**Most proposals in transfer are only roughly placed, and many are wrong.** On PHerc0841 and PHerc0009B only **49–54% of targets were within 4 working voxels** on each acquisition. The tracker beat a straight line on average error, which is a low bar.

| Specimen and scan | Proposal / straight-line mean depth error (voxels) | Proposal within 4 voxels |
|---|---|---|
| PHerc0841 original | 6.11 / 17.01 | 373 of 760 |
| PHerc0841 repeat | 6.32 / 17.01 | 383 of 760 |
| PHerc0009B original | 7.38 / 10.07 | 328 of 608 |
| PHerc0009B repeat | 8.27 / 11.57 | 254 of 494 |

**Two scans agreeing does not mean correct.** Of 1,180 predictions on which two acquisitions agreed within 4 voxels, **531 missed the reference by more than 4 in both**. Two PHerc0009B regions missed all 38 targets in both scans.

**The adjacent-pair decision mostly failed its own bar.** The bar was at least 75% of offers correct and under 1% mistakes. **Only 1 of 4 specimen-by-pair groups passed:**

| Pair of tracks | PHerc0172 | PHerc0500P2 |
|---|---|---|
| First and second | 747/912 (81.9%), passed | 272/456 (59.6%), failed |
| Second and third | 641/912 (70.3%), failed | 294/456 (64.5%), failed |

**It can put a third sheet in place of a missing middle one.** **3 missing-middle substitutions were accepted** on window `06fb929827b69792` of PHerc0172, at registered gaps of 8.07–9.77 voxels.

**A consistent labelling mistake passes the check.** When the track labels and the check marks were deliberately shifted together, 1,388 of 1,824 and 566 of 912 substitutes on the wrong adjacent pair got through. How often this happens naturally is unknown.

**It under-follows curvature (development benchmark).** The path **captured only 83.1%** (95% interval 78.3–88.9) of the registered sheet bow on PHerc0172 and **76.6%** (71.4–80.6) on PHerc0500P2, so it is pulled toward the straight line between your marks. Skip-a-sheet false accepts on those development windows were 4 and 10. Amplifying the bow and snapping to ridges were both tried and not adopted.

**Spread between smoothing settings is a weak warning.** With a standard deviation of 1 voxel or less, errors still exceeded 4 voxels at 70 of 268 and 79 of 286 sites on PHerc0841, and 143 of 345 and 122 of 278 on PHerc0009B.

**Not measured at all:**

* **Human operator benefit: zero measurements.** No reader has used the tool. The cost of making the 24 marks is unknown.
* No comparison with VC3D or any other existing tool.
* No ink or text recovery.
* VC3D import.

**Input mistakes it does not catch:**

* A wrong `level` that exists in the volume.
* A flipped or swapped axis in `frame` that is still orthonormal.
* Marks placed on the wrong sheet.
* Corrupted bytes in an uncompressed chunk of the right length.
* A second-scan `--cross` section that is not registered.

It does refuse depth triples out of order, unknown keys, a level absent from the volume, missing chunks and samples outside the volume.

## Tests in this package

`selftest.py` uses smooth synthetic ridges. It shows the software runs and refuses the listed bad inputs. It says nothing about accuracy on scrolls. Output was byte-identical across repeated runs on one Windows machine; other platforms are untested, and text files use the platform line ending.

## Provenance

`core/` holds the frozen numerical code: three files copied byte for byte and `baseline.py` generated by verbatim extraction of definitions. `core/provenance.json` records the upstream SHA-256 values, and `propose` refuses to run if a core file changes.

## Licence and data

Released under the **MIT License** by USA Nexus Super Intelligence (USAXSI); see [LICENSE](LICENSE). The numerical definitions in `core/` originate from internal USAXSI Vesuvius prototypes and are relicensed here under MIT by the copyright holder.

No CT data is included. Vesuvius Challenge scan data is published under CC BY-NC 4.0 with EduceLab-Scrolls credit; check the current terms. **Your output folder contains image crops of your input volume**, so those terms apply to it.
