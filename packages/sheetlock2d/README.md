# `sheetlock2d` — Boundary-Pinned Sub-Voxel 2D Topological Bridger, Multi-Cube Corridor Solver & Disagreement Safety Certificate for Vesuvius `.tifxyz` Surfaces

**Drop-in post-processing, wide-corridor bridging, Coons closed-hole repair, and zero-parameter abstention certification for official `scrollprize/winding_surface_model` (`AtlasSurfaceModel`) and Volume Cartographer (`VC3D`) `.tifxyz` segments.**

> **Release status:** Release candidate (`0.1.0`, frozen config SHA-256 `5e7dc4c829a4...` / fresh replay `f95f6d135156...`). Zero training required; uses strictly frozen upstream weights (`atlas_joint_192_v4_step9000.pt`, SHA-256 verified on load) and enforces the full 13-scroll G13 3D-Ink / Grand Prize spatial firewall on every volume read.

---

## Why `sheetlock2d`?

Official neural surface decoders (`AtlasSurfaceModel.decode_windings`) produce accurate interior surfaces inside a single `192^3` cube, but leave three practical failure modes when stitching real VC3D `.tifxyz` segments:

1. **Boundary seam discontinuities (`mean 1.961 vox`):** Unpinned decoded patches do not meet existing `.tifxyz` segment borders cleanly. Naive post-hoc edge pinning (`official_wsm_decoder_pinned`) forces `0.000 vox` seams but degrades interior accuracy (`MAE 0.459 -> 0.492 vox`) by smearing seam residuals inward.
2. **Single-cube `192^3` physical reach ceiling:** Gaps wider than `~160 vox` cannot fit inside a single `192^3` WSM cube.
3. **Silent wrap-jump failures (`8–9%` `ew>8` on ATLAS, `29–37%` on unseen `7.91 um` scrolls):** Neither the official decoder nor C++ `FoldBridge` emits a calibrated reliability signal to warn VC3D users before accepting a sheet jump.

`sheetlock2d` solves all three without retraining any neural weights:
- **Boundary-pinned 2D Huber coordinate-DP + parabolic sub-voxel refinement** over frozen `AtlasSurfaceModel` fields (`band_p`, `normal_zyx`, 32-D `embedding`, `phase`), guaranteeing **bit-exact `0.000000 vox` seams** in all 3 axes while improving interior accuracy over both unpinned and pinned official decoders.
- **2-Cube Overlapping Corridor Solver (`--multicube`)** blending gauge-invariant per-cube scalar costs into a single global 2D solve to bridge **`220–240 vox` gaps** (well beyond the `192^3` single-cube ceiling).
- **Zero-parameter Single-Feature Disagreement Certificate (`P90(|w_graph - w_decoder|)`):** Flags catastrophic `ew>8` wrap jumps out-of-sample on **both** `SheetLock-2D` and the official `AtlasSurfaceModel` decoder (`AUROC 0.8585` on 99 fresh ATLAS patches; `AUROC 0.8692` on 52 unseen `7.91 um` patches).
- **Analytic float64 Coons Patch Repair (`repair-holes`):** Exact `0.000000 vox` repair for fully bounded 4-sided interior `.tifxyz` holes (where development testing proved analytic Coons outperforms CT-driven 4-edge solvers on legacy `scale=0.05` meshes).

---

## Frozen-Configuration Results

### 1. Fresh Frozen-Config ATLAS-15k Replay (`n = 99` patches, `26` scrolls, strictly `>=250 vox` from all 111 dev patches)

Pre-registered config SHA-256 `f95f6d13515661c9ce97eeb69ead2b451044e6d5889b8bc5de2ae4daaaf62674`. True end-to-end randomized-interior invariance (`N(0, 5000)` + `NaN` corruption before entering the full pipeline) verified at **`max_diff = 0.0`**. All baselines run on identical anchor-only frames; `official_cpp_fb_rawct_2edge` runs **literal compiled C++20 `ScrollPrize/villa@400ed8b7` `FoldBridgeCore::forRawCT()`**; `official_wsm_decoder_*` uses exact Delaunay barycentric resampling (no `k=4` IDW handicap).

| Method | Mean MAE (vox) | Median MAE | `hit@1` | `hit@2` | `jump>6` | `ew>8` | Max Seam L2 (vox) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `linear_2edge` | 2.369 | 2.009 | 33.9% | 56.0% | 7.50% | 33/99 (33.3%) | 0.000000 |
| `official_cpp_fb_rawct_2edge` (`400ed8b7`) | 1.887 | 1.577 | 50.2% | 70.9% | 6.35% | 45/99 (45.5%) | 0.000000 |
| `official_wsm_decoder_pinned` (fair Coons pin) | 0.492 | 0.388 | 89.4% | 96.3% | 0.35% | **7/99 (7.1%)** | 0.000000 |
| `official_wsm_decoder_unpinned` (barycentric) | 0.459 | 0.343 | 91.5% | 96.7% | 0.54% | 9/99 (9.1%) | 1.961 *(mean)* |
| `sheetlock_2d_subvoxel` (pure 2D graph) | 0.422 | 0.350 | **93.0%** | **97.9%** | 0.46% | 9/99 (9.1%) | 0.000000 |
| **`sheetlock_2d_hybrid_subvoxel`** | **0.420** | **0.344** | 92.9% | 97.7% | 0.43% | 8/99 (8.1%) | **0.000000** |

**Two-level scroll-clustered 95% bootstrap CIs (`sheetlock_2d_hybrid_subvoxel` vs comparators, 4,000 resamples):**
- vs `official_wsm_decoder_pinned`: **`72W–26L`**, `med = +0.0390 vox`, **MAE `+0.0712` CI `[+0.0327, +0.1289]`**, **`hit@1 +3.48 pp` CI `[+1.75, +5.57 pp]`**
- vs `official_wsm_decoder_unpinned`: **`62W–36L`**, `med = +0.0080 vox`, **MAE `+0.0386` CI `[+0.0025, +0.1281]`**, **`hit@1 +1.34 pp` CI `[+0.39, +3.28 pp]`**, plus `1.961 -> 0.000 vox` seam elimination
- vs compiled C++20 `FoldBridgeCore::forRawCT()`: **`98W–1L`**, **MAE `+1.4642` CI `[+1.1238, +1.9015]`**, **`ew>8 -37.1 pp`**
- vs `linear_2edge`: **`99W–0L`**, **MAE `+1.9489` CI `[+1.6439, +2.3114]`**, **`ew>8 -25.1 pp`**

> **Caveat (ATLAS overlap):** `atlas_joint_192_v4_step9000.pt` metadata does not list per-scroll train/val splits, so all 28 ATLAS-15k scrolls must be treated as in-distribution for the frozen WSM backbone. The held-out set verifies zero post-hoc overfitting of `SheetLock-2D` hyperparameters across spatially disjoint (`>=250 vox`) fresh patches; out-of-distribution generalization is evaluated strictly on the 3 non-ATLAS `7.91 um` scrolls below.

### 2. Multi-Cube Wide Corridor (`n = 16` real ATLAS sheets, mean span **`228.4 vox`** > `192^3` limit)
- `linear_2edge`: MAE **`4.152 vox`**
- **`MultiCube-SheetLock-2D`**: MAE **`0.429 vox`** (**9.7x reduction**), **`hit@2 = 98.2%`**, **`ew>8 = 1/16 (6.2%)`**, **`seam = 0.000000 vox`**

### 3. Out-of-Sample Single-Feature Disagreement Certificate (`P90(|w_graph - w_decoder|)`)
Thresholds frozen strictly on development patches (`tau_85 = 0.777`, `tau_75 = 0.550`) and applied unchanged to held-out fresh patches:

| Cohort & Protected Arm | OOS `AUROC (ew>8)` | Unfiltered MAE / `ew>8` | Filtered MAE / `ew>8` (kept) |
|---|---:|---|---|
| Fresh ATLAS (`n=99`) · `sheetlock_2d_hybrid` | **0.8585** | `0.420` / `8/99 (8.1%)` | `0.351` / `3/84 (3.6%)` at frozen `tau=0.550` (`84.9%`) |
| Fresh ATLAS (`n=99`) · `official_wsm_decoder_pinned` | **0.8385** | `0.492` / `7/99 (7.1%)` | `0.392` / `3/84 (3.6%)` at frozen `tau=0.550` (`84.9%`) |
| Unseen `7.91 um` (`n=52`) · `sheetlock_2d_snapped_hybrid` | **0.8692** | `2.124` / `19/52 (36.5%)` | `1.833` / `5/36 (13.9%)` at `70%` keep |
| Unseen `7.91 um` (`n=52`) · `official_wsm_decoder_pinned` | **0.7495** | `1.866` / `15/52 (28.8%)` | `1.665` / `7/36 (19.4%)` at `70%` keep |

### 4. Unseen Non-ATLAS `7.91 um` Real VC3D `.tifxyz` Scrolls (`n = 52` patches: `PHerc0332`, `PHerc1667`, `PHercParis4`)

**Honest out-of-domain findings:** Legacy 2023 `7.91 um` `.tifxyz` meshes (`scale=0.05`, 1 vertex per 20 vox, tension-smoothed by `flatboi`/`khartes`) cut dark inter-lamina air on **`22.1%`** of vertices (`SNR = +0.929`). Physical unshifted `SheetLock-2D` locks onto the CT papyrus recto crest (**`airCut = 5.3%`**, **`SNR = +1.618`**, **4.2x lower air-cutting than legacy GT**), which creates a `~1.4–2.1 vox` offset against legacy GT chords. Consequently:
- To **match legacy `7.91 um` mesh conventions**, use `--mode decoder_pinned` (`MAE 1.866`, beating both unpinned WSM `2.674` and linear `2.111`).
- To **lock onto the physical CT papyrus crest**, use `--mode hybrid` or `--mode subvoxel` (`SNR +1.618`, `airCut 5.3%`).

| Scroll (`n`) | `gt_legacy` (`SNR`/`airCut`) | `linear_2edge` MAE | `wsm_unpinned` MAE | `wsm_pinned` MAE | `sheetlock_sub` MAE | `sheetlock_hyb` MAE |
|---|---:|---:|---:|---:|---:|---:|
| `PHerc0332` (`16`) | `+0.791` / `25.8%` | 2.557 (`6/16 ew>8`) | 2.337 (`7/16`) | 2.267 (`6/16`) | **2.134 (`4/16`)** | 2.178 (`6/16`) |
| `PHerc1667` (`18`) | `+1.127` / `20.6%` | 2.287 (`3/18 ew>8`) | 3.294 (`7/18`) | **1.707 (`5/18`)** | 1.940 (`8/18`) | 2.056 (`7/18`) |
| `PHercParis4` (`18`) | `+0.853` / `20.3%` | **1.539 (`2/18 ew>8`)** | 2.354 (`5/18`) | 1.669 (`4/18`) | 2.136 (`5/18`) | 2.145 (`6/18`) |
| **All 3 scrolls (`52`)** | **`+0.929` / `22.1%`** | **2.111 (`11/52`)** | **2.674 (`19/52`)** | **1.866 (`15/52`)** | **2.068 (`17/52`)** | **2.124 (`19/52`)** |

---

## Honest Failure Cases & Retired Branches

### Worst Fresh-Patch Failures
Even in-distribution, `8/99` (`8.1%`) fresh patches experience localized `>8 vox` errors (`PHerc1545-x03713-y03689-z10852`: `MAE 2.151`, `max 9.69`, flagged `risk = 1.05 > tau_85`; `PHerc0483A-x01561-y03662-z03905`: `MAE 1.487`, `max 10.61`, flagged `risk = 2.69`; `PHerc0343-x04760-y02256-z13538`: `MAE 1.077`, `max 11.54`, flagged `risk = 0.62 > tau_75`). Always run with `--abstain-above 0.55` or `0.777` in automated pipelines and inspect abstained tiles in VC3D.

### Falsified & Retired Branches (Negative Results Kept Transparently)
- **Virtual ghost sheets (`K=3` / `K=5`):** Lost to `K=1` under zero-leakage testing on both CT (`22W–42L`) and neural `m7` (`21W–33L`). Cut.
- **Mode-2 surface-volume re-locking (`relock-sv`) for `ink_9um`:** Failed to improve F0.5 over raw or trivial per-tile argmax on 5 held-out human-labelled `PHercParis4` segments. Cut.
- **Pure-CT 2D bridging & curved-frame C2F:** Lost to compiled C++20 `FoldBridgeCore::forRawCT()` (`2.105` vs `1.930`). Cut.
- **Standalone bounded `surface_m7_nnunet + CT`:** Worked on `9.36 um` ATLAS (`1.53–1.69 vox`) but failed on unseen `7.91 um` scrolls (`2.393` vs `linear 2.111`). Cut.
- **4-sided CT hole bridging:** Lost to analytic `coons_4edge` at all three widths (`80/120/160 vox`) on legacy `scale=0.05` meshes; shipped `repair-holes` with exact float64 Coons instead.

---

## Installation & Quickstart

```bash
python -m pip install ".[dev]"  # from packages/sheetlock2d
python -m pytest
```

### Real-data replay

In an activated virtual environment, run `bash replay.sh` from this directory.
It installs the package with test dependencies, checks a pinned
[ScrollPrize/villa](https://github.com/ScrollPrize/villa) checkout, runs the
tests and downloads model weights and public data for the gallery. Set
`VILLA_ROOT` to reuse a clean checkout at the revision below. By default
the script clones into `villa/` and writes to `out_replay_demo/`. Pass a
new output directory as the first argument to keep previous results.

The archived [receipt](gallery/clean_replay_receipt.json) uses filenames
relative to the replay output directory. The configuration version string
is preserved because it is part of the SHA-256 input. To verify the
distributed files before installing, run `sha256sum -c SHA256SUMS`.

### Drop-in VC3D `.tifxyz` CLI

```bash
# 1. Inspect frozen config SHA-256, G13 firewall coverage, and pinned upstream commits
sheetlock2d info

# 2. Repair fully bounded 4-sided interior holes (exact float64 Coons, 0.000000 vox seams)
sheetlock2d repair-holes input.tifxyz repaired.tifxyz --overwrite

# 3. Bridge a two-edge ROI in a VC3D .tifxyz surface with abstention certification
sheetlock2d bridge-tifxyz \
  --in-tifxyz seg.tifxyz \
  --out-tifxyz bridged.tifxyz \
  --volume https://data.aws.ash2txt.org/samples/PHercParis4/volumes/20230205180739-7.910um-54keV-masked.zarr/0 \
  --scroll PHercParis4 \
  --voxel-um 7.91 \
  --roi 100 124 200 224 \
  --mode decoder_pinned \
  --abstain-above 0.777 \
  --overwrite

# 4. Evaluate single-feature disagreement certificate on your own benchmark JSON containing a patches list
sheetlock2d certify benchmark.json --arm sheetlock_2d_hybrid_subvoxel
```

---

## Pinned Upstream Provenance & G13 Spatial Firewall

| Dependency | Repository / Dataset | Pinned Revision | Weight / Header SHA-256 |
|---|---|---|---|
| `ScrollPrize/villa` | `https://github.com/ScrollPrize/villa.git` | `e1fc3e4328d60b4e46c02f604e4ad1378db816dd` | — |
| `FoldBridgeCore.hpp` | `ScrollPrize/villa` | `400ed8b72d6e7c418981f3f0d6b523ce5d193724` | `8b96b64a26a7d818bcd38ace9c873723b5bdda0088a25fd27c75ee8426885330` |
| `ATLAS-15k` | `Qualzz20/ATLAS-15k` | `fabd0c5496d5584a5f4c5783ee60d471198e182f` | — |
| `winding_surface_model` | `scrollprize/winding_surface_model` | `dcd02fe36a8dcc9bdda35c8b0b70106681e73992` | `812916b7b79d3755b71c7185bc6e80f5b454dcc01baed17cad4da55a0db8afb9` |

`FirewallZarrVolume` blocks sealed Fragment 4 (`F4`) and any fetch whose chunk-rounded physical extent intersects `[floor(2*Z/3), Z)` across all 13 Grand Prize protected volumes (`PHerc0125`, `PHerc0191`, `PHerc0211`, `PHerc0257`, `PHerc0268`, `PHerc0358`, `PHerc0800`, `PHerc0813`, `PHerc0826`, `PHerc1203`, `PHerc1218`, `PHerc1447`, `PHerc1545`).

---

## License

Code in `sheetlock2d` is released under the MIT License (`LICENSE`). Upstream weights (`scrollprize/winding_surface_model`), `ScrollPrize/villa`, `Qualzz20/ATLAS-15k`, and EduceLab/Vesuvius CT volumes remain governed by their respective upstream licenses and terms of use.
