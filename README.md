# USAXSI × Vesuvius Challenge (`usaxsi-scrollprize`)

**Open-source tools for the [Vesuvius Challenge](https://scrollprize.org/): `.tifxyz` surface bridging and hole repair for VC3D, crop-local 3D ink detection, Lean 4 drift bounds, and a record of what failed.**

Live interactive exhibition: **[usaxsi.com/scrollprize](https://usaxsi.com/scrollprize/)**

> **Status (December 17, 2026):** release candidates, in preparation for the December [Progress Prize](https://scrollprize.org/prizes) (deadline December 31, 2026, 11:59pm Pacific). The [3D Ink Detection Prize](https://scrollprize.org/prizes) (January 10, 2027) is a longer-term goal; we have **not** met its reading bar.
>
> **What you can check from this repository:** unit tests, the synthetic `sheetlock2d` replay ([receipt](packages/sheetlock2d/gallery/clean_replay_receipt.json)), the review-tool selftest, and figure hashes. The real-data benchmark numbers below come from our own runs. Their per-patch outputs are not included here yet, and nobody outside the project has reproduced them.
>
> This repository contains no raw CT volumes, no model weights, and no figures from the reserved regions `[floor(2Z/3), Z)` of the 13 prize scrolls.

---

## What Is In This Repository

| Module | Path | License | What It Does | Headline Verified Receipt |
|---|---|---|---|---|
| **`sheetlock2d` v0.1.0** | [`packages/sheetlock2d/`](packages/sheetlock2d/) | MIT | Bridges gaps between VC3D `.tifxyz` surfaces using the frozen `winding_surface_model`, repairs four-sided holes with an analytic Coons patch, and flags likely wrap jumps so it can abstain | **0.420 vox** mean error on 99 held-out ATLAS patches, vs **0.459** (unpinned) and **0.492** (pinned) for the official model decoder and **1.887** for `FoldBridgeCore::forRawCT()`; seams match the input boundary exactly |
| **`rectocube3d` v0.1.0rc2** | [`packages/rectocube3d/`](packages/rectocube3d/) | MIT | Finds sheets inside a `256³` crop (≤ 2.5 mm), flattens them locally and runs public ink readers, with no global segmentation at inference; streams OME-Zarr in bounded memory | AP **0.612** vs **0.272** for `ink_3d_dino_guided` on one labelled strip (`PHerc0841 seg1`, chance 0.213) and **0.599** vs **0.410** on a second (chance 0.227) |
| **`vc3d-review-rc`** | [`packages/vc3d-review-rc/`](packages/vc3d-review-rc/) | MIT ([`LICENSE`](packages/vc3d-review-rc/LICENSE)) | From 24 hand-marked depths, proposes three short `.tifxyz` surfaces for a person to accept or reject; includes a `.tifxyz` validator and overlay generator | 15 named selftest checks pass on synthetic data. Not yet tried by outside users, and native VC3D import is unverified ([checklist](packages/vc3d-review-rc/VC3D-IMPORT-CHECKLIST.md)) |
| **Lean 4 drift bounds** | [`formal/drift-bounds-lean4/`](formal/drift-bounds-lean4/) | MIT | Pointwise bounds for correcting a shared drift from bounded-error references when at most one reference is faulty | **18 theorems, no `sorry`**; compiling them needs an external Mathlib project (see its README) and is not part of CI |
| **Figures** | [`visuals/`](visuals/) | CC BY-NC 4.0* | 10 comparison and failure figures from non-reserved regions, with a SHA-256 manifest ([`MANIFEST.json`](visuals/MANIFEST.json)) | Letterforms at true aspect, cross-sections, wide corridors and flagged wrap jumps |
| **Development log** | [`daily-log/`](daily-log/) | MIT | Six dated entries, December 11–17, 2026 | Results, failures and decisions by day |
| **Reports** | [`reports/`](reports/) | MIT | [Release plan](reports/DECEMBER-PROGRESS-PRIZE-ROADMAP.md), [retired ideas](reports/NEGATIVE-CONTROLS-AND-RETIRED-BRANCHES.md), [attributions](reports/UPSTREAM-ATTRIBUTIONS.md) | What failed and why |

*\*Visual figures rendered from EduceLab-Scrolls / Vesuvius Challenge CT data remain subject to EduceLab / Vesuvius Challenge CC-BY-NC 4.0 data terms.*

---

## Benchmark Results

### 1. `sheetlock2d`: ATLAS-15k, settings frozen beforehand (`n = 99` patches, 26 scrolls, at least 250 vox from tuning patches)

`MAE` is mean absolute error along the surface normal. `jump>6` is the share of vertices off by more than 6 vox; `ew>8` counts patches with any error above 8 vox.

| Method | Mean MAE (vox) | Median MAE | `hit@1` | `hit@2` | `jump>6` | `ew>8` | Max Seam L2 (vox) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `linear_2edge` | 2.369 | 2.009 | 33.9% | 56.0% | 7.50% | 33/99 (33.3%) | 0.000000 |
| `official_cpp_fb_rawct_2edge` (`ScrollPrize/villa@400ed8b7`) | 1.887 | 1.577 | 50.2% | 70.9% | 6.35% | 45/99 (45.5%) | 0.000000 |
| `official_wsm_decoder_pinned` (Coons pin) | 0.492 | 0.388 | 89.4% | 96.3% | 0.35% | **7/99 (7.1%)** | 0.000000 |
| `official_wsm_decoder_unpinned` (barycentric) | 0.459 | 0.343 | 91.5% | 96.7% | 0.54% | 9/99 (9.1%) | 1.961 *(mean)* |
| `sheetlock_2d_subvoxel` | 0.422 | 0.350 | **93.0%** | **97.9%** | 0.46% | 9/99 (9.1%) | 0.000000 |
| **`sheetlock_2d_hybrid_subvoxel`** | **0.420** | **0.344** | 92.9% | 97.7% | 0.43% | 8/99 (8.1%) | **0.000000** |

- **The gain over the official decoder is real but small.** Against the pinned decoder, mean error falls by 0.071 vox (95% CI 0.033–0.129; better on 72 patches, worse on 26). Against the unpinned decoder it falls by 0.039 vox (95% CI 0.003–0.128; 62 better, 36 worse). The pinned decoder has one fewer patch with a large error (7 vs 8). The wide margin over `FoldBridgeCore` (98 better, 1 worse) mostly reflects the neural model's surface fields.
- **These patches are the same kind of data as the neural model was built on.** They were kept apart from our tuning patches, but `winding_surface_model` publishes no training split, so it may have seen them in training.
- **Wide gaps** (`n = 16`, mean span 228 vox, wider than one 192³ model cube): mean error 4.152 vox for linear interpolation, **0.429 vox** for `sheetlock2d`. In this mode the CLI does **not** apply `--abstain-above`, so check every wide bridge by eye.
- **Wrap-jump warning score:** disagreement between our solver and the official decoder separates jumped from clean patches with AUROC **0.859** on the 99 ATLAS patches and **0.869** on 52 patches from three scrolls not used in tuning (`PHerc0332`, `PHerc1667`, `PHercParis4`, 7.91 µm). It is a warning score, not a guarantee. The thresholds 0.777 and 0.550 were set on development patches.
- **The default mode does not beat linear interpolation on those 52 patches:**

  | Method (52 unseen 7.91 µm patches) | Mean error vs reference mesh (vox) | Patches with any error > 8 vox |
  |---|---:|---:|
  | Linear interpolation | 2.111 | 11/52 |
  | `sheetlock2d --mode hybrid` (default) | 2.124 | 19/52 |
  | Official decoder, pinned (`--mode decoder_pinned`) | **1.866** | 15/52 |

  Part of this may come from the coarse reference meshes (`scale=0.05`), where 22.1% of vertices fall in air, against 5.3% for our CT-guided surfaces. That does not prove our surfaces are right. At this resolution, compare `--mode decoder_pinned` first.

### 2. `rectocube3d`: comparison with `ink_3d_dino_guided` (158 shared `256³` cubes)

`o=0` is the prediction at the exact sheet depth; `m2p2` is the maximum over ±2 voxels. The **mesh reference** runs the *same* ink readers on a published reference mesh. It measures how well we recover the sheet, not whether the ink is real, and it favours `rectocube3d` over any other ink model.

| Strip (`mm`, 1:1 true aspect) | Metric | Official 3D model (`scrollprize/ink_3d_dino_guided`) (`o=0` / `m2p2`) | `rectocube3d`, recto/verso flipped (control) (`o=0` / `m2p2`) | **`rectocube3d` as shipped (`v3.0-FAST`)** (`o=0` / `m2p2`) | Bleed from neighbouring sheets at `±4` vox (`ink_3d_dino` vs **`rectocube3d`**) |
|---|---|---:|---:|---:|---:|
| `PHerc0343 w047` (`5.53 × 13.27`) | `r` vs mesh reference | `+0.0783` / `+0.0902` | `+0.1805` / `+0.1739` | **`+0.8685` / `+0.9094`** | `+0.430/+0.388` vs **`+0.032/+0.028`** |
| `PHerc0211` lower two-thirds (`5.99 × 14.38`, official umbilicus) | `r` vs mesh reference | **`+0.4144`** / `+0.4373` | `+0.3339` / `+0.4187` | `+0.4028` / **`+0.6195`** | `+0.520/+0.488` vs **`-0.041/-0.038`** |
| `PHerc0841 seg1` (`5.99 × 8.39`, chance `0.213`, mesh reference `0.728`) | **AP vs `inklabels`** | `0.2577` / `0.2718` | `0.2471` / `0.2284` | **`0.5711` / `0.6117`** | `+0.241/+0.265` vs **`-0.021/-0.012`** |

- **The headline gain varies by strip.** On `PHerc0841 seg1` (`m2p2`), our margin over chance is about 6.8 times the baseline's: (0.612 − 0.213) / (0.272 − 0.213). On `PHerc0841 seg2` it is about 2.0 times: AP 0.599 vs 0.410, chance 0.227. Both strips come from one scroll.
- **At the exact sheet depth on `PHerc0211`, the baseline is slightly ahead** (0.414 vs 0.403).
- **The baseline is outside its main domain.** Its model card describes it as an ink model for `PHerc. Paris 4`, so these scrolls test transfer, not its best case.
- **These are not fully held-out scrolls.** `PHerc0841`, `PHerc0211`, `PHerc0343` and `PHerc1447` were also used while choosing between engine versions.
- **Human ink labels exist only for `PHerc0841` here.** The correlations on the other two strips measure agreement with the mesh reference, not ink.
- **No prize-level reading.** We have not shown 10 or more consecutive legible letters in any reserved region. During evaluation only, with no training or tuning, we ran the tool on reserved parts of `PHerc0813`, `PHerc0800` and `PHerc1203` and found no legible letters. No figures from those runs are included.

---

## Quickstart

Python 3.10 or later. Run everything from the repository root.

### `sheetlock2d`: repair a hole (no model or GPU needed)

```bash
python -m pip install -e "./packages/sheetlock2d[dev]"
sheetlock2d info
sheetlock2d repair-holes input.tifxyz repaired.tifxyz --overwrite
```

`bridge-tifxyz` also needs the official model weights and a checkout of [`ScrollPrize/villa`](https://github.com/ScrollPrize/villa) at `e1fc3e4328d60b4e46c02f604e4ad1378db816dd`, with `VILLA_ROOT` pointing to it. [`replay.sh`](packages/sheetlock2d/replay.sh) and the [package README](packages/sheetlock2d/README.md) give the full steps.

### `rectocube3d`: run a z-range from the open data bucket (GPU recommended)

Install `koine_machines` and `vesuvius` from `ScrollPrize/villa` at `47a9c37f6f8e99afdab47bb46ad425aa726f5dc0` first, as described in the [package README](packages/rectocube3d/README.md). Then:

```bash
python -m pip install -e ./packages/rectocube3d
rectocube3d infer-zroi \
  --input https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0211/volumes/20250821151803-9.362um-1.2m-113keV-masked.zarr \
  --level 0 --voxel-um 9.362 \
  --z-start 7900 --z-stop 8220 \
  --umbilicus https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0211/representations/umbilicus/20250821151803-umbilicus-20260808112626.json \
  --crop 256 --stride 192 --y-block 512 \
  --output ./out_zroi --resume
```

This range is below the `PHerc0211` reserved region, which starts at z = 12944. **`rectocube3d` does not check reserved regions for you.** Before using its output for training or tuning, confirm your range stays below `floor(2Z/3)` on the 13 scrolls listed in [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

### Tests

```bash
python -m pytest packages/sheetlock2d/tests
python -m pytest packages/rectocube3d/tests
python formal/drift-bounds-lean4/test_bounds.py
python -m pip install -r packages/vc3d-review-rc/requirements.txt
python packages/vc3d-review-rc/selftest.py ./selftest_out   # must be a new directory
```

To report a problem or share a result on a real segment, see [`CONTRIBUTING.md`](CONTRIBUTING.md).

---

## Thanks and Upstream Attributions

This work depends on the open data, models and code published by the Vesuvius Challenge team, EduceLab and community researchers:

- **[Vesuvius Challenge (Scroll Prize, Inc.)](https://scrollprize.org/)** — For opening the Herculaneum papyri scans, open data catalog, clear prize specifications, and an inspiring community pushing virtual unwrapping forward.
- **[EduceLab-Scrolls & University of Kentucky](https://scrollprize.org/data)** — Stephen Parsons, C. Seth Parker, Christy Chapman, Mami Hayashida, and W. Brent Seales (2023), [*EduceLab-Scrolls: Verifiable Recovery of Text from Herculaneum Papyri using X-ray CT*](https://arxiv.org/abs/2304.02084). All Herculaneum scroll micro-CT scans and fragment benchmarks derive from EduceLab / Vesuvius Challenge open data (CC BY-NC 4.0).
- **[`ScrollPrize/villa`](https://github.com/ScrollPrize/villa) (`VC3D`, `FoldBridgeCore`, `vesuvius`, `koine_machines`)** — Core Volume Cartographer (`VC3D`) `.tifxyz` infrastructure, C++20 `FoldBridgeCore::forRawCT()` (`400ed8b7`), and `koine_machines` / `vesuvius` runtime (`e1fc3e43` / `47a9c37f`).
- **[`Qualzz20/ATLAS-15k`](https://huggingface.co/datasets/Qualzz20/ATLAS-15k)** (`fabd0c54`, MIT) — Multi-scroll surface geometry dataset used for every `sheetlock2d` ATLAS benchmark.
- **[`scrollprize/winding_surface_model`](https://huggingface.co/scrollprize/winding_surface_model)** (`dcd02fe3`) — The frozen surface model that `sheetlock2d` post-processes without retraining. Its model page declared no license when we checked on December 17, 2026.
- **[`scrollprize/surface_m7_nnunet`](https://huggingface.co/scrollprize/surface_m7_nnunet)** (`cd83ccf7`, Apache-2.0) — Surface prediction model that `rectocube3d` uses to find sheets.
- **[Domenico Russo (`domenicor046` / `DomRusso2`)](https://github.com/DomRusso2)** — [`reader-v3`](https://huggingface.co/domenicor046/reader-v3) (`aee1d64b`, MIT) and [`reader-v4`](https://huggingface.co/domenicor046/reader-v4) (`56c942fe`, MIT) open-source ink reader ensembles used directly inside `rectocube3d`.
- **[`scrollprize/ink_3d_dino_guided`](https://huggingface.co/scrollprize/ink_3d_dino_guided)**, **[`scrollprize/ink_9um`](https://huggingface.co/scrollprize/ink_9um)** & **[`scrollprize/dinovol`](https://github.com/ScrollPrize/villa/tree/main/dinovol)** — Public 3D and 2D ink baselines.
- **[Neural Deformable Optimizer (`zhojyu/nedo`)](https://github.com/zhojyu/nedo)** (`50b39c71`, Apache-2.0) — Jingyu Zhou, Chenyang Zhou, Junjie Cao, Miles Macklin, and Anka He Chen, authors of the optimizer we compared against a classical solver on December 11.
- **The Vesuvius Papyrology Team, Annotation Team & Discord Community** — For the ink labels, umbilicus centerlines and segments that make evaluation possible.

See [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) and [`reports/UPSTREAM-ATTRIBUTIONS.md`](reports/UPSTREAM-ATTRIBUTIONS.md) for full pinned commit SHAs, SHA-256 weight digests, and license notices.

---

## License

Original code, Lean 4 proofs and documentation in this repository are released under the [MIT License](LICENSE), **except** [`packages/vc3d-review-rc/`](packages/vc3d-review-rc/), whose license is still a draft and grants no rights yet. Upstream weights, datasets, and rendered EduceLab CT imagery remain governed by their respective upstream licenses (including CC BY-NC 4.0 and Apache-2.0).
