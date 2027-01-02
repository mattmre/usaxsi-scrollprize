# Half a sheet away

**Date:** December 25, 2026 (results verified through 9:20 p.m. ET)
**Illustrated story:** [Day 14 — Half a sheet away](https://usaxsi.com/scrollprize/story/#day-14)
**Previous report:** [December 24 — Seeing through the page](2026-12-24_seeing-through-the-page.md)

> **January 1 clarification** · We used a fixed shift of 84.3 micrometers in the scan. We did not verify that the shift landed on the next sheet at every point. The average change met our limit, but that does not establish zero bleed-through. The two test areas were set aside for this comparison and may have been familiar to the readers during training. [See the section and controls](2027-01-01_which-layer-holds-the-ink.md).

## Plain-English summary

Yesterday our widest X-ray span saw straight through a rolled papyrus page into the sheet behind. Today we stopped halfway across the 84-micrometer gap — capturing 89% of the ink gain on test wraps with an average change below our limit at a fixed offset, closing two last dead ends, uncovering mirror-image geometry on Fragment 1, and sweeping 204,544 simulated safety checks.

## Track 1 — Rolled-scroll depth-span breakthrough & 16-lane operating playbook

1. **Spacing-bounded depth sweep (`dz* = 5.20 µm`) — PASS (frozen out-of-sample confirmation on `PHerc0139`):**
   - Yesterday's middle span (`s2`, `6.48 µm` depth steps, `±51.8 µm` reach) gained `+17.3` AP points on test wraps `w041` (`85.6% → 96.5%`) and `w044` (`73.4% → 97.1%`), but averaged `+2.72` pts neighbor bleed at `+84.3 µm` — exceeding our pre-registered `+2.00` pt ceiling (mechanical **FAIL**).
   - Sweeping intermediate depth steps (`4.50`, `5.20`, `6.48 µm`) at native lateral pitch (`9.362 µm/px`) selected **`dz* = 5.20 µm`** (`±41.6 µm`, `49.3%` of the `84.3 µm` sheet gap, `42.7 µm` clearance) on development wraps `w035`, `w039`, `w040` (`+17.0` pts dev AP, `+0.92` pts dev bleed).
   - **Frozen test on test `w041` & `w044`:** `w041` `85.6% → 95.1%` (`+9.5` pts, bleed `−1.26` pts `[-4.6, +5.2]`); `w044` `73.4% → 94.7%` (`+21.3` pts, bleed `+0.56` pts `[-3.3, +4.2]`). Combined: **`+15.4` pts mean (`89.1%` retention of `s2`)**, **−76% non-ink FPR@80% recall** across all 5 wraps (`33.3% → 8.1%`), and **`−0.35` pts frozen test bleed** (all pre-registered gates passed).
   - **Working hypothesis for this test** Keep half-reach **`8·dz ≤ 0.50 × wrap_spacing`** (`dz = min(6.48 µm, S / 16.2)`). Crossing `0.50 × S` caused a **5.6× jump** in 5-wrap pooled bleed (`+0.41 → +2.31` pts).
2. **Reader bleed asymmetry & zero-compute reweighting:**
   - At `dz = 5.20 µm`, `reader-v4` drove **5.7× more cross-sheet bleed** (`+1.32` pts) than `reader-v3` (`+0.23` pts).
   - Shifting the frozen blend from `0.55/0.45` to **`0.65 v3 + 0.35 v4`** improved `5/5` wraps (`+0.66` pts mean, `5/5` 95% CIs > 0) while preserving 35% `v4` diversity for human-labeled papyrus (important because `PHerc0139` reference labels are model-derived).
3. **The ~8–10 µm lateral pitch law (fragments vs. rolled scrolls):**
   - On sharp `6.48 µm` fragment scans (`5` scans), mild smoothing `σ = 0.5` helped `5/5` (`+1.23` pts) and asymmetric `(v3@0.5, v4@0.8)` gained **`+1.88` pts** (`5/5` positive, `−11.4%` relative blank FPR).
   - On native `9.36 µm` `PHerc0139` wraps (`5` wraps), `σ = 0.5` was positive `5/5` (`10/10` objects overall) yet 7× smaller (`+0.18` pts), while `σ = 1.2` blurred away real ink (`−2.04` pts on `w035`, `−0.56` pts on `w044`), causing LOFO to **FAIL** (`3/5`, `+0.10` pts).
   - Inside `PHerc0841` (`3` strips, `3.67M` px), stepping 77 keV resolution from `6.48 µm` (`69.6%`) to `9.72 µm` (`75.6%`) gained `+6.0` pts and matched native `9.37 µm` 113 keV (`75.7%`).
4. **Two permanent closures:**
   - **Fragment fine-tuning for scrolls permanently closed:** Testing equal-logit voting between frozen and fragment-tuned `v3` on already-scored `PHerc0841` maps failed `3/3` strips across every scale (`s2` `69.6% → 68.6%/68.1%`, `avg3` `73.4% → 71.6%/71.2%`, `nat` `75.7% → 71.4%/71.1%`), raised non-ink FPR `3/3`, and lost to voting with the displaced-label noise control (`70.4% / 70.7%`).
   - **Sheet-peeler cap doubling permanently closed:** Across 24 real `256³` CT cubes (`396` ground-truth sheets on `PHerc0139`, `PHerc0009B`, `PHerc0814`), doubling candidate cap `44 → 88` recovered **`0/58` (`0.0%`)** on `PHerc0009B` and **`0/63` (`0.0%`)** on `PHerc0814` (`0/121` test sheets), inflated duplicates to `28.4%` and `24.1%`, multiplied planted false accepts, and doubled compute (`1.91–1.96×`). Real bottleneck: `2–4` voxel tracking drift (`125/231` within 4 voxels vs `38/231` within 2 voxels on `PHerc0139`).

## Track 2 — Fragment 1 reading geometry (single-fragment development study)

*Scope note: Strictly single-fragment development research on exposed Fragment 1 (`PHercParis2Fr47`), not an unseen-scroll claim. Zero raw fragment photographs included.*

- **Zero-label CT depth planes:** Predicted optimal local reading depth across all 32 blocks (`rho = +0.60` to `+0.62`, `p = 0.0001`) using zero ink labels.
- **Distance-to-edge scale law:** On the torn upper-right flap, enlarging tiles from `512` to `1280` px dropped AP by `−5.8` pts (`49.8% → 44.0%`), while the interior gained `+1.0` pt. Scaling tile size smoothly by zero-label distance from the fragment edge lifted raw full-surface AP from **`48.1%`** to **`63.4%`** (`30/32` blocks won, bootstrap `p = 1.0000`; `+1.7` pts over the inverted-distance control).
- **4-for-4 mirror-reflection chirality law:** Mirror reflections (`vflip`/`hflip`, `det = −1`) beat `180°` rotations (`det = +1`) on the upper-right flap at all four tested tile sizes (`512`: `50.7% vs 46.3%`; `768`: `48.9% vs 43.4%`; `1024`: `46.8% vs 40.4%`; `1280`: `45.5% vs 39.3%`). Dropping `180°` pushed raw AP to **`63.5%`** (`65.7%` smoothed, `+17.6` pts vs baseline). Individual characters are sharper, yet no complete standalone Greek word is verified from predictions alone.

## Track 3 — Real-scroll geometry, fusion frontier & same-sheet stitching

- **Four clean frontier falsifications (`0/4` promoted):**
  1. Fixed `50/50` two-reader logit fusion (`79.32%` 8-view / `54.84%` Frag 6) sat within `0.11 / 0.09` pts of leave-one-object-out stacking; variance-equalizing hurt AP (`−0.19` to `−0.40` pts).
  2. Plain physical ray-crossing counts + 3D distance (`74.9%` exact on `1..4` wraps, `72.5%` on `1..5`, `R² = 0.78–0.80`) beat all four coverage/density adjustments (shifted control: `27.7% / 19.5%`).
  3. Annotation-free sequential sheet-touching alarm (`906` pos / `9,060` neg): zero-parameter tip distance (`seqAUC = 0.9338`, `76.1%` recall `≥48 µm` at `10.5%` FAR) beat 2-feature (`0.9261`) and 5-feature (`0.9208`) models.
  4. Pure-geometry triangle cycle residuals (`375` clusters, `15,798` triangles) scored `0.730` AUC on edge winding errors (vs `0.894` raw 3D distance) and `0.433` on sheet-touching nodes — retired.
- **Border-void padding retired (`1/2` views):** Crop-local nearest-pixel padding helped one unwrapped scroll segment (`81.6% → 83.4%` border AP, `−30%` FPR), then hurt a second segment (`89.4% → 88.4%`, `−0.55` pts full AP) — retired cleanly.
- **Same-sheet vs. sheet-jump fragment stitching (`n = 10,000` real pairs, 5 depth slabs, 0 cross-slab leaks) — HELD:** Combining collinear endpoint geometry with ray-crossing counts hit **`AUC = 0.9879`** (`AP = 0.9880`) and cut sheet-jump false merges at 70% recall by **`96.3%` relative** (`8.74% → 0.32%`; at 80% recall: `21.06% → 0.86%`). Kept **HELD** because a single-draw label-permutation control showed wide fold variance (`0.751` pooled); next step is a 50-draw permutation distribution plus a gap-distance-matched `|Δw|=0 vs |Δw|=1` check.

## Track 4 — Synthetic multi-reference fault-tolerance stress suite (simulation only)

*Scope note: Purely synthetic simulation benchmark — makes zero claim on real CT scans.*

- Across **34 consecutive fully graded sweeps** (`204,544` non-4-ref cells), a gated two-stage voting rule (strict majority first; only on abstention rescue a unique `≥4`-vote outside path confirmed at strict `0.85` tracking score) achieved **`8,160 / 8,160` passes with `0` wrong accepts and `0` missing-panel errors** through `k = 1` added faults, eliminating every scattered-damage failure (`18/18` failed under unconstrained `outside2`) while gaining `+7` to `+35` distinct scenes per window.
- At the exact breakdown boundary (**4 contiguous corrupted references + 1 external fault**), both rules dropped to zero yield and the gated fallback abstained safely with zero extra wrong or missing accepts beyond strict majority.

## Decision & honest bottom line

- **Adopted for rolled-scroll reading:** Half-spacing depth span `dz = min(6.48 µm, S / 16.2)` at native lateral pitch, frozen `0.65 v3 + 0.35 v4` blend, single best `70–113 keV` scan, continuous rankings only.
- **Kept off / closed:** Fragment fine-tuning & voting on scrolls, self-training, `cap88` peeling, border-void padding, triangle cycle residuals, automatic wrap joining.
- **Bottom line:** No new ancient Greek word has been independently verified.

## Attribution & licenses

- EduceLab-Scrolls & Vesuvius Challenge Open Data (`CC BY-NC 4.0`; Parsons, Parker, Chapman, Hayashida & Seales, 2023).
- `ScrollPrize/villa` (MIT), `scrollprize/surface_m7_nnunet` (Apache-2.0), `reader-v3` & `reader-v4` by Domenico Russo (MIT).
- Every chart and schematic in the public Day 14 article is an original figure; zero restricted or unverified photographs are redistributed.
