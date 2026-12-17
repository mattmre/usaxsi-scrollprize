# RectoCube-3D (`v0.1.0rc2` — Release Candidate)

Crop-local (`<= 2.5 mm`, e.g. `256³` at `8.64–9.366 µm`), umbilicus-aware 3D sheet-rectification and single-sheet ink detection for Herculaneum micro-CT scrolls — **with zero global segmentation during inference**.

> **Honest Scope, Evaluation & Limitation Disclosures:**
> - **Inference is 100% crop-local and mesh-free:** Each `256³` cube is processed independently using only in-cube CT voxels, Exception-1 umbilicus direction (or volume-center fallback), and Exception-2 `Hann³` overlap blending.
> - **Evaluation is mesh-assisted:** Quantitative benchmark scores below project the already-computed crop-local 3D ink probability volume onto reference `.tifxyz` meshes and compare against matched-depth full-mesh Oracles (or human `inklabels.zarr` where available).
> - **Oracle self-consistency disclosure:** On scrolls without human `inklabels`, the matched Oracle uses the same `reader-v4 + reader-v3` ensemble on the reference `.tifxyz` mesh; Pearson `r` therefore measures mesh-free self-consistency with the mesh reader, **not** independent ink ground truth.
> - **Precision disclosure:** Throughput benchmarks on NVIDIA L4 (`SM89`) were measured in `bf16` (parity vs. `fp32` `pearson_r = 0.999998`, `mean_abs_diff = 2.14e-4`), whereas quality tables below were run on Tesla T4 (`fp16` m7 + `fp32` Koine).
> - **Dataset reuse disclosure:** `PHerc0841` (`seg1`, `seg2`), `PHerc0211`, `PHerc0343`, and `PHerc1447` were used during engine selection; the geometric benchmark reports fixed geometric-center strips selected without peeking at ink outputs, and the legibility study adds a pre-committed true-aspect multi-line legibility benchmark against an external 3D U-Net baseline (`scrollprize/ink_3d_dino_guided`) plus the engine's own flipped-polarity null.

---

## Single Frozen Engine (`rectocube3d_v3.0_fast`)

Every CLI run uses the exact same shipped `RectoCubeConfig` (`v3.0-FAST`):
1. **Local Frame & Frozen Polarity:** Apache-2.0 `scrollprize/surface_m7_nnunet` midplane probabilities (`192³` Hann-blended patches) define the cube's dominant sheet normal `e_n`, oriented strictly `toward_umbilicus` via the Exception-1 umbilicus axis (fixed volume-center fallback when no umbilicus file is supplied).
2. **Dipolar Sheet Potential:** Combines `0.65 * p_m7 + 0.35 * d_prob` on a `S_uv=320, G=32, N_SPAN=320` local grid, where `d_prob` is an umbilicus-signed papyrus-to-air dipolar matched filter.
3. **GPU-Vectorized 2D Coupled DP Sheet Peeling:** Vectorized `unfold` dynamic programming (`max_step=2`, `dw_penalty=0.12`, `huber_weight=0.65`, `couple_weight=0.70`, `max_sheets=44`). Exact `0.0` max path diff vs. the explicit-loop reference was verified across `20/20` synthetic trials (`6.3×` DP speedup); real-cube `10`-sheet parity was verified on the same DP operator (`v3.2` settings).
4. **In-Cube Masked Slab Normalization + Matched Ink Reader Ensemble:** Extracts `17`-slice rectified slabs (`[-8..+8]` along local sheet normals), applies strictly in-cube-masked robust MAD normalization, and runs 2-way `90°` TTA with MIT `domenicor046/reader-v4` (`0.45`) + `domenicor046/reader-v3` (`0.55`).
5. **Smooth `2×2×2` Trilinear 3D Splat:** Accumulates raw `ink * wt` and `wt` smoothly over `dw ∈ {-1.0, -0.5, 0.0, 0.5, 1.0}` (`sigma=0.50`) and divides once globally after `Hann³` cube blending into bounded-RAM OME-Zarr v0.4 (`uint8` + `float32`). Because splatting spans `±1 vox` around a medial-biased surface, we report both exact `o=0` and preferred `±2 vox` (`~18 µm`) `max[-2..+2]` readout.

---

## Same-ROI Paired Ablation (Shipped `v3.0-FAST` vs. `v3.2-Smooth`)

All arms shared identical `surface_m7` cubes and matched-depth Oracles (`o=0` and `max[-2..+2]`, 1000× `128×128` tile bootstrap including blank tiles):

| Scroll / ROI | Metric | Matched Oracle (`o=0` / `m2p2`) | **`v3.0-FAST` (Shipped)** (`o=0` / `m2p2`) | `v3.2-Smooth` (`o=0` / `m2p2`) | `v3.0` HP Bleed (`o=-3` / `o=+3`) |
|---|---|---:|---:|---:|---:|
| `PHerc0841 seg1` (`174252`) | AP vs `inklabels` | `0.7282` / `0.7222` | `0.5803` (`79.7%`) / `0.6206` (`85.9%`) | `0.5842` / `0.6173` | `+0.013` / `+0.043` |
| `PHerc0841 seg2` (`144552`) | AP vs `inklabels` | `0.6665` / `0.6661` | `0.5349` (`80.3%`) / `0.5988` (`89.9%`) | `0.5637` / `0.5923` | `+0.036` / `+0.001` |
| `PHerc0211` (GP lower-2/3, official umbilicus) | Pearson `r` vs Oracle | — | `0.6316` / `0.7681` | `0.6631` / `0.7470` | `+0.012` / `+0.033` |
| `PHerc0343 w047` (`8.64 µm`) | Pearson `r` vs Oracle | — | `0.7227` / `0.7563` | `0.6570` / `0.6942` | `+0.032` / `+0.015` |
| `PHerc1447 w062` (GP lower-2/3, `8.64 µm`) | Pearson `r` vs Oracle | — | `0.4639` / `0.6942` | `0.2273` / `0.5091` | `+0.016` / `+0.025` |

- On `max[-2..+2]`, `v3.0-FAST` had the higher point estimate on `5/5` ROIs; on exact `o=0`, `v3.2-Smooth` scored higher on `3/5` (`0841 seg1/seg2`, `0211`), while `v3.0-FAST` delivered the only statistically significant win (`PHerc1447`: `+0.231` `o=0` `r`, 95% CI `[+0.089, +0.379]`), eliminated horizontal row-jump striations, and runs ~`2×` faster.

### True-Aspect (`1:1`), Scale-Barred External-Baseline & Chirality Benchmark (Shipped `v0.1.0rc2` Wheel)
On pre-committed non-reserved Oracle-readable strips (`158` shared `256³` cubes, `0` failed chunks), we compared shipped **`rectocube3d` (`v3.0-FAST`, ZERO mesh)** directly against the **external official 3D baseline (`scrollprize/ink_3d_dino_guided`, 142M 3D U-Net)** and **`rectocube3d`'s OWN flipped-polarity (`away_from_umbilicus`) NULL control** on identical raw cubes:

| Strip (`mm`, 1:1 true aspect) | Metric | External 3D U-Net (`ink_3d_dino_guided`) (`o=0` / `m2p2`) | `rectocube3d` OWN Flipped-Polarity NULL (`o=0` / `m2p2`) | **Shipped `rectocube3d` (`v3.0-FAST`, ZERO Mesh)** (`o=0` / `m2p2`) | HP Bleed at `o=±4v` (`ink_3d_dino` vs **`rectocube3d`**) |
|---|---|---:|---:|---:|---:|
| `PHerc0343 w047` (`5.53 × 13.27`) | `r` vs Oracle | `+0.0783` / `+0.0902` | `+0.1805` / `+0.1739` | **`+0.8685` / `+0.9094`** | `+0.430/+0.388` vs **`+0.032/+0.028`** |
| `PHerc0211` GP lower-2/3 (`5.99 × 14.38`, official umb.) | `r` vs Oracle | `+0.4144` / `+0.4373` | `+0.3339` / `+0.4187` | **`+0.4028` / `+0.6195`** | `+0.520/+0.488` vs **`-0.041/-0.038`** |
| `PHerc0841 seg1` (`5.99 × 8.39`, prev `0.213`, Oracle `0.728`) | **AP vs `inklabels`** | `0.2577` / `0.2718` | `0.2471` / `0.2284` | **`0.5711` / `0.6117`** | `+0.241/+0.265` vs **`-0.021/-0.012`** |

- **External 3D U-Net comparison:** On `PHerc0841 seg1`, `rectocube3d` delivers **`6.8×` higher AP lift over chance** (`+0.399` vs `+0.059`) while eliminating `ink_3d_dino_guided`'s severe cross-wrap bleed (`+0.24–0.52` at `±4 vox` vs `-0.04` to `+0.03` for `rectocube3d`).
- **Engine-level chirality proof:** On `PHerc0841 seg1`, flipping `rectocube3d`'s own polarity drops AP to chance (`0.2284` vs `0.2132` prevalence); on `PHerc0343 w047`, true-aspect galleries recover crisp Greek letters at exact `o=0` (`r = +0.869`) that vanish under flipped polarity (`r = +0.174`).

### Fixed Geometric-Center Multi-Scroll Replay (Shipped `rectocube3d` Package)
Every strip is the geometric center `(512 × 1536 px ≈ 4.5 × 13.5 mm)` of the segment's valid bounding box, run via `rectocube3d.engine.infer_single_cube` (`0` failed chunks across `155` cubes; note these 3 scrolls were previously used during engine selection, and `Oracle Flipped-Depth` flips the Oracle's mesh slab rather than the engine's polarity):

| Scroll / Strip | Size (`mm`) | Cubes | Official Umbilicus | Cov (`o=0`) | **`o=0` `r`** | **`max[-2..+2]` `r`** | Oracle Flipped-Depth `r` | All-Sheet HP Bleed (`o=±3` / `±4`) |
|---|---|---:|:---:|---:|---:|---:|---:|---:|
| `PHerc0211` (GP lower-2/3) | `4.79 × 14.38` | 52 | Yes | `90.3%` | `+0.3963` | `+0.7113` | `-0.0025` | `+0.012 / +0.014` (`-0.026 / -0.023`) |
| `PHerc0343 w047` (`8.64 µm`) | `4.42 × 13.27` | 56 | Fallback | `96.6%` | `+0.8313` | `+0.8646` | `+0.1634` | `+0.065 / +0.080` (`+0.023 / +0.045`) |
| `PHerc1447 w062` (GP lower-2/3) | `4.42 × 13.27` | 47 | Fallback | `93.1%` | `+0.6022` | `+0.7830` | `+0.0173` | `+0.026 / +0.030` (`-0.015 / +0.005`) |

*Honest visual note:* On `PHerc0343`, 4–5 partial letter shapes along the top edge match the Oracle; on `PHerc0211` and `PHerc1447`, geometric-center strips show partial stroke agreement plus localized seam/crease artifacts (`o=0` lag of `1–2 vox` recovered within `±2 vox`), and **do not yet demonstrate `>= 10` consecutive legible letters** (the Oracle itself shows no 10-letter run inside these fixed-center crops).

### Documented Negative Results (Excluded from Shipped Release)
- **From-scratch 3D U-Net (`DinoRectoUNet-3D v2`):** Evaluated on `PHerc0841 seg1/seg2` (`0.285 / 0.242 AP` vs. `0.214 / 0.227` prevalence, `verso ≈ recto`, `+0.31/+0.35` bleed at `±3 vox`). Terminated.
- **`RectoCalib-v2` (dual-polarity 2D calibrator):** Reduced Verso mean output `7×–16×` on mesh slabs but did not improve AP over `reader-v4+v3` (`-0.0035 [-0.030, +0.022]`, `-0.0137 [-0.041, +0.015]`). Held out of defaults and package.
- **Transpose-split + per-cell Recto-Snap (`v3.3`):** Regressed across all 5 ROIs with island dropouts and higher `±3v` bleed on 4/5 ROIs (slightly lower at `o=-3` on `0343`: `0.021` vs. `0.032`). Rejected.
- **Relaxed `step=3` Tikhonov DP (`v3.1`):** Higher peel recall/coverage, but point-estimate drop on `PHerc1447` (`0.4065` vs. `0.4639` `o=0`, 95% CI spanning zero `[-0.160, +0.070]`) and statistically tied on `PHerc0211`/`PHerc0841`. Rejected in favor of simpler, faster `v3.0-FAST`.
- **Reserved-Third Flat-Viewer Inspection (`PHerc0813`, `PHerc0800`, `PHerc1203` `9.362 µm`):** Frozen `eval_only` probing (`40` cubes; `35/40` hit the `44`-sheet cap) + `131` render cubes showed single-sheet localization (`bleed_hp(±4v) = -0.065..+0.021`), but **zero legible letters** — flat `±20`-vox viewing clipped curved wraps (`~65`-vox sagitta over `1024 vox`) and bright regions followed folds/delaminations.

---

## Verified Systems, Parity & Throughput Receipts

- **Clean-Wheel Live S3 CLI Replay (`rectocube3d-0.1.0rc2-py3-none-any.whl`, real `PHerc0211` `320³` + official S3 umbilicus, Tesla T4):**
  - Clean `pip install rectocube3d-0.1.0rc2-py3-none-any.whl` with full dependency resolution (`numcodecs>=0.12,<0.16`, `zarr>=2.16,<3`, pinned `ScrollPrize/villa @ 47a9c37f`).
  - **All 4** pinned HF files verified against [weights.lock.json](src/rectocube3d/weights.lock.json) SHA-256 digests prior to load (including `plans.json` `5358b697...`); understated `--voxel-um 5.0` rejected against `.zattrs`.
  - Full `320³` (`8` overlapping `256³` cubes): `148.5s` (`18.6 s/cube` on T4, `0` failed chunks).
  - Non-aligned ROI `[73, 251)` vs. full volume: **`max_f32_diff = 1.19e-7`**, **`max_u8_diff = 0`** (golden `u8` SHA-256 `f1dc8c249547dc094b3d2f22480ef396a9949051ed3755f57c17a5d7b7c9e1d0`).
  - Deleted real `0/2/0/0` (`u8`) AND corrupted real `f32/2/0/0` (`f32`) BOTH recovered bit-identically by `--resume` (`max_f32_diff = 1.19e-7`, `max_u8_diff = 0`).
- **Measured Shipped-Wheel NVIDIA L4 (`SM89`, BF16) Throughput (`v3.0-FAST` on live S3 `PHerc0211`):** **`8.29 s/cube`** (`2.023 Mvox/s` GPU; `0.854 Mvox/s` nominal unique throughput at `stride=192`; `9.94 s/cube = 1.688 Mvox/s` wall including async live S3 fetch; `7.25 s/cube = 2.316 Mvox/s` `v4_only`).
- **Bounded Memory:** `--y-block 512` bounds rolling FP32 accumulators to `~11.9 GiB` on `PHerc0268` (`12,145` width, 4 accumulator pairs before temporaries) versus `~281 GiB` unbounded.
- **Next-Gen Research Preview (not yet enabled in `v0.1.0rc2`):** Coherence-gated `2×2×2` `160³` octant sub-cube peeling (`coherence < 0.88`) lifted `PHerc0211` crease `o=0` `r` from `0.631` → **`0.755`** (gating only `1/26` cubes) and `PHerc0841 seg1` exact `o=0` AP from `0.571` → **`0.676`** (**`92.9%` of Full-Mesh Oracle at exact `o=0`**), targeted for `v0.2.0` after crisp `σ=0.50` bleed tuning.

---

## Known Limitations
- **Peel recall (`@2v`):** Currently `40–70%` across varied scrolls (improving to `74–98%` at `±3 vox`); the `max_sheets=44` cap saturates on dense wraps (`35/40` reserved probes).
- **Steep folds (`> ~11°` per `10.3`-vox step) and tight vortex loops** still cause local Monge peeling tears.
- **Legibility (`>= 10` consecutive letters):** Not yet established on reserved upper thirds; see the true-aspect benchmark above for our pre-committed true-aspect non-reserved multi-line benchmark.
- **Throughput:** Full-scroll inference across all 13 Grand Prize volumes requires multi-GPU Z-slab sharding (e.g. organizer cluster evaluation).

---

## Installation & CLI Usage

Requires Python `>= 3.10`, PyTorch `>= 2.2`, `dynamic-network-architectures`, and `ScrollPrize/villa` pinned at commit `47a9c37f6f8e99afdab47bb46ad425aa726f5dc0` (providing `koine_machines` and `vesuvius`):

```bash
python -m pip install . pytest  # from packages/rectocube3d
python -m pytest
rectocube3d infer-zroi \
  --input https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0211/volumes/20250821151803-9.362um-1.2m-113keV-masked.zarr \
  --level 0 --voxel-um 9.362 \
  --z-start 7900 --z-stop 8220 \
  --umbilicus https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0211/representations/umbilicus/20250821151803-umbilicus-20260808112626.json \
  --crop 256 --stride 192 --y-block 512 \
  --output ./out_zroi --resume
```

---

## Provenance, Compliance & Permissive Licenses
- **Package code:** MIT (see [LICENSE](LICENSE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)).
- **Zero reserved-third training:** No weights in `rectocube3d` were trained, fine-tuned, or calibrated on any 2027 Grand Prize reserved upper third `[floor(2Z/3), Z)`.
- **Pinned upstream checkpoints (`src/rectocube3d/weights.lock.json`, all 4 SHA-256 verified before load):**
  - `scrollprize/surface_m7_nnunet` @ `cd83ccf7e1d58b70bd9074a9a7e158cd2c894f20` (`plans.json` SHA-256 `5358b697...`, `fold_0/checkpoint_best.pth` SHA-256 `17465b77...`, **Apache-2.0**)
  - `domenicor046/reader-v4` @ `56c942feb458384fc0c7848934f67f3c6d393aaf` (`reader-v4.pth`, SHA-256 `d3bf96b9...`, **MIT**)
  - `domenicor046/reader-v3` @ `aee1d64bced4eb35546348f3d276b9e2a0b99c46` (`reader-v3.pth`, SHA-256 `ea405417...`, **MIT**)
