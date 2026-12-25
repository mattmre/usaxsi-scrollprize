# Seeing through the page

**Thursday, December 24, 2026 · Through 9:15 p.m. ET** · [Illustrated Day 13](https://usaxsi.com/scrollprize/story/#day-13) · [Previous report](2026-12-23_seventeen-views-twice-the-depth.md)

On Wednesday morning, spreading 17 X-ray slices across twice the depth lifted ink ranking on all four detached fragments, while extra training helped three pieces and hurt the fourth. Between December 23 at 10:10 a.m. ET and December 24 at 9:15 p.m. ET, we ran eleven pre-registered tests to carry those ideas out of the four fragments and into real rolled scrolls, coarse scans, and strict safety controls.

## 1. Fragment fine-tuning failed out-of-scroll transfer (PHerc0841)

We locked the four-fragment fine-tuning recipe (`s2` at 6.48 µm, Reader v3 tuned, Reader v4 frozen at 45% / 55% blend, two seeds) and scored it once on three public segments of **PHerc0841** (`20260220213127`, `20260220214732`, `20260221022814`).

| Reader arm (PHerc0841, 3-segment mean AP) | Native | Three-view (`avg3`) | Half-size (`s2`) | Reader v3 alone (`s2`) |
|---|---:|---:|---:|---:|
| Unchanged original readers (frozen) | 75.7% | 73.4% | 69.6% | 70.7% |
| Fine-tuned Run 1 (all 4 fragments) | 66.2% | 68.6% | 66.4% | 61.5% |
| Fine-tuned Run 2 (all 4 fragments) | 65.6% | 68.0% | 65.7% | 60.9% |

**Verdict: NOT CONFIRMED.** Plain fragment fine-tuning lowered blend AP on all three strips (−3.2 and −3.9 points vs. frozen `s2`; −9.2 and −9.8 points on v3 alone), and unchanged native (`75.7%`) and `avg3` (`73.4%`) beat tuned models on every strip.

## 2. Safer tuning, alternate readers, and self-training

- **Safer fragment tuning (20 runs, 4 fragments, Reader v3 alone):** Letting the unchanged and plain-tuned readers cast an equal logit vote restored Fragment 5 (`57.4%` frozen → `46.7%`/`46.4%` tuned → `57.0%`/`57.2%` vote), raised the four-piece mean from `51.2%` (2-turn) / `52.1%` (4-turn) to `63.2%` / `62.7%`, and cut mean blank false ink at equal 80% recall from `34.4%` to `16.0%` / `17.2%`. Neither a KL forgetting penalty (`62.8%`) nor scroll-patch rehearsal (`60.3%`) beat the plain vote (`63.0%` two-seed mean). Verdict: **REPEAT ONLY** on development fragments; stopped adding fragment tuning tricks.
- **Independent public readers (4 fragments, 9.6 µm):** Swapping **Argus V3** into the pair changed mean AP by **`+0.02` points** (rank agreement with Reader v3 exceeded `0.96`; Argus was built from four fine-tunes of v3). Swapping in **Hecate 9.6 µm** changed mean AP by **`−4.02` points** at ~25× the compute per pass. Verdict: **FAIL** (closed; keep frozen `v3 + v4`).
- **Self-training on unread pieces (Fragments 3 & 5, 2.59 mm firewall split):** Tuning Reader v3 on the frozen `avg3` teacher’s most confident predictions (top 8% ink, bottom 50% blank) on one half and scoring the untouched opposite half yielded a mean change of **`−1.3` points** (`+1.4`/`+1.6` on Frag 3; `−3.9`/`−4.4` on Frag 5) while raising blank false ink on both fragments (`36.8% → 39.3%/39.2%` on Frag 3; `15.1% → 20.0%/20.6%` on Frag 5). Verdict: **SCREEN_FAIL** (closed).

## 3. Surface orientation audit across eight scrolls

We audited **279 published segments** (192,714 known 5 × 5 mm patches) across eight scrolls (`PHerc0139`, `PHercParis4`, `PHerc0841`, `PHerc0172`, `PHerc0814`, `PHerc1667`, `PHerc0500P2`, `PHerc0306B`), plus `PHerc0009B` (excluded from the pooled rule because only 1 of 16 slabs had a stable center).

- **0 of 275** readable layer stacks were reversed.
- Pooled wrong-side share was **`0.37%`** (95% CI `0.23%–0.53%`), balanced scroll mean **`0.95%`**, with `0.08%` clearly wrong and `0.54%` mixed.
- Every scroll fell below the 3.0% stop rule (`0.07%` on `PHerc0139` and `0.22%` on `PHercParis4` up to `2.07%` on `PHerc0306B`). Verdict: **STOP** (published surfaces already face the right way; no two-direction GPU reads needed).

## 4. Wider spans under depth wobble, real 7.91 µm scans, and beam energy

- **Depth error and surface distortion (4 fragments):** Deliberately shifting depth by ±4, ±8, and ±12 layers caused narrow native spacing to fall from `28.4%` at center to `16.5%` at `+8` layers (`+25.9 µm`). Both wide (`s2`) and three-view (`avg3`) held a full **±25.9 µm (±8-layer) cushion** (`avg3` stayed at `52.7%` at center and `53.3%` at `+8` layers) and `avg3` beat native on **4/4 fragments** at 4, 8, and 12 layers and under every ripple and tilt (`rip06`, `rip12`, `tilt12`). Verdict: **PASS**.
- **Real 7.91 µm coarse scans (Fragments 5 & 6):** Fixed micrometer spans (`avg3`) beat native narrow spacing on real coarse scans: Fragment 5 rose `8.6% → 18.5%` (`+9.9` pts, `31.6%` survival of the software-shrunk gain) and Fragment 6 rose `25.4% → 54.1%` (`+28.8` pts, `79.9%` survival). Verdict: **PASS**.
- **X-ray beam energy (Fragments 1, 3 & 6):** Averaging across energies fell slightly below the best single higher-energy scan on all three pieces (`−0.2`, `−0.7`, `−2.3` pts) — Verdict: **FAIL_SCREEN** for multi-energy averaging. However, the single **70–88 keV scan** beat the equal-call 53–54 keV control on **3/3 fragments** (`+1.8` pts on Frag 6 `61.4% vs 59.6%`, `+2.6` pts on Frag 1 `65.2% vs 62.6%`, `+9.0` pts on Frag 3 `50.9% vs 41.9%`).

## 5. Rolled-scroll found surfaces and the bleed-through catch (PHerc0139)

We evaluated frozen `avg3` vs. `native` on three public wraps of **PHerc0139** (`w035`, `w039`, `w040`) along label-free automatically found surfaces (`7.6–9.4 µm` RMS from published meshes) and a one-sheet-away control shifted `+84.3 µm` (`+9` layers) onto the neighboring wrap. PHerc0139 ink labels are model-refined and used strictly for matched differences on identical pixels.

| Wrap | Found native | Found `avg3` | Found `s2` (exploratory) | Control `+84.3 µm` native → `avg3` | Control `s2` / `s3` (exploratory) |
|---|---:|---:|---:|---:|---:|
| `w035` | 77.2% | 88.8% | 93.1% | 31.1% → 38.6% | 34.8% / 41.1% |
| `w039` | 65.0% | 87.1% | 93.7% | 28.1% → 31.3% | 29.6% / 33.7% |
| `w040` | 71.7% | 85.7% | 88.6% | 45.0% → 49.8% | 45.9% / 54.3% |

**Binding verdict: FAIL.** Although `avg3` gained **`+15.9` points** mean AP on the found surfaces, the one-sheet-away control rose by **`+5.2` points** (exceeding the `+1.0` point bleed ceiling). Post-hoc per-scale inspection showed that `s3` (`±77.8 µm`) scored worst on the target surface and drove nearly all neighbor bleed (`+5.6` to `+10.1` pts), whereas **`s2` alone (`±51.8 µm`)** reached `88.6%–93.7%` on all three found surfaces while reducing bleed 3× to 10× (`+0.9` to `+3.7` pts). Next pre-registered test: frozen `s2` alone on untouched `PHerc0139` wraps `w041`, `w043`, and `w044`.

## 6. Wrap matching, gap repair, automatic cutoffs, and background loops

- **Real consecutive wraps across gaps (`PHerc0172`, `PHerc0139`, `PHerc1667`, 3,254 sites):** After closing simulated flat cuts (Frag 1 `53% → 41%`, Frag 5 `19% → 9%` across `0.05–0.50 mm` position errors), real scroll wrap matching failed the 2.0 mm automatic-joining rule. Real X-ray cues beat geometry and moved-CT controls in ranking (AUC `0.792 / 0.882 / 0.886` vs. `0.726 / 0.725 / 0.727`), yet safe coverage at 0.00% false joins collapsed to **`0.8%` / `3.3%` / `0.6%`** at 2.0 mm (vs. **`34.7%` / `75.5%` / `81.6%`** at 0.5 mm). Verdict: **FAIL** (keep automatic wrap joining off).
- **Fresh two-edge gap repair (175 patches on `PHerc0139` and `PHerc0172`):** Grid-aligned knots cut median error **28.2%** (`1.306 → 0.937` voxels), cut >8-voxel jumps **`24 → 13`**, rescued **13** patches, and passed the displaced-CT control (`5.34` vox median error, `44/175` passes). However, it lost **2** patches that straight fill solved (`consensus` lost 1, `midpoint` lost 3), failing the strict zero-loss rule. Binding verdict: **KEEP STRAIGHT FILL** (non-binding softer view: `ALIGNED PASSES`).
- **Label-free yes/no ink cutoffs (4 fragments):** Off-surface and reversed-depth calibration yielded `3.33%` mean absolute error from the 5% blank target (vs. `3.23%` carried-over and `0.79%` top-fraction) with held-out recall of `8.0%–46.7%` (missing `60%–90%` on all four pieces). Verdict: **FAIL** (publish ink maps as continuous rankings only).
- **Continuous background stress tests:** In simulated sheet tracking (waves 341–440), **96 of 100** repeats stayed within five false joins per 512 missing-piece trials (3 hit six, 1 hit seven; latest wave 440 reached `434` correct connections across `59` distinct scenes vs. `281` across `49` baseline). On Fragment 1, **556 more** stroke-repair variants (waves 312–450) yielded **0** passes. Separately, local Fragment 1 checks confirmed smooth tile blending reduced peak grid jumps (`0.0431 → 0.0041`) while eight-way rotations added no gain, and a two-tile check showed global 43% capping altered target decisions in `24/24` neighbor-swap comparisons (rejected as non-local).

No automatic repairs were enabled, no reader defaults were changed, and **no new word was independently verified**.

## Sources and acknowledgments

Data used in this report come from the [EduceLab-Scrolls](https://doi.org/10.48550/arXiv.2304.02084) detached fragments (Fragments 1, 3, 5 and 6, [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)) and the [Vesuvius Challenge open-data CT catalog](https://scrollprize.org/data#how-to-cite) (public segments of PHerc0139, PHerc0172, PHerc0841, PHerc1667, PHercParis4, PHerc0500P2, PHerc0814, PHerc0306B and PHerc0009B). Open models evaluated include [Reader v3](https://huggingface.co/domenicor046/reader-v3), [Reader v4](https://huggingface.co/domenicor046/reader-v4), [Argus V3](https://huggingface.co/ruiconte/argus-v3), [Hecate 9.6 µm](https://huggingface.co/scrollprize/hecate), and [Winding Surface Model](https://huggingface.co/scrollprize/winding_surface_model), alongside [Herculaneum ink labels](https://huggingface.co/datasets/vincentl065/herculaneum-ink-labels). Prior training of public models may have included related material.
