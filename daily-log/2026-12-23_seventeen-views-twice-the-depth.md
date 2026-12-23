# Seventeen views, twice the depth

**Wednesday, December 23, 2026 · Through 10:10 a.m. ET** · [Illustrated Day 12](https://usaxsi.com/scrollprize/story/#day-12) · [Previous report](2026-12-21_the-eleven-gaps-we-should-have-left-alone.md)

On Monday, a repair program joined marks that a writer had left apart. Before trying another repair, we asked how to give the reader a better look at the surviving ink. This report covers completed tests after 11:30 p.m. ET on December 21 through 10:10 a.m. ET on December 23.

## December 22 · A smaller second pass

On seven familiar OneSheet views, revisiting five of eight eligible squares instead of six saved time in six of eleven completed comparisons for Reader and eight for Argus. The median savings were 0.02% and 3.76%, down from 6.22% and 6.45% in the prior 21 comparisons. The two choices shared the first pass. We excluded four interrupted timing pairs.

In 15 separate simulations, reusing the previous round’s retry choice cost an extra 3.076% to 3.224%, below a fixed estimate of 3.283% each time. In PHerc1667, apparent spacings of 160 to 450 micrometers could not identify individual sheets.

## December 23 · Seventeen slices at a time

A reader with room for 17 slices can see twice as far into the scan by skipping every other slice. At a fixed center (layer 32), that helped on every piece. Average precision measures how well ink ranks against a reference tracing. It tells us nothing about the proportion of text recovered. Figures are approximate.

| Fragment | Adjacent | Smoothed | Double span, smoothed | Every other | Double span, half size |
|---|---:|---:|---:|---:|---:|
| 1 | 45.5% | 45.9% | 56.2% | 56.3% | 59.6% |
| 3 | 27.4% | 27.2% | 46.9% | 47.7% | 37.0% |
| 5 | 17.2% | 16.5% | 22.5% | 25.5% | 55.3% |
| 6 | 23.5% | 22.8% | 45.2% | 45.1% | 49.7% |
| Equal mean | 28.4% | 28.1% | 42.7% | 43.6% | 50.4% |

Halving the image width and height while doubling the span and smoothing gave the best mean. Without Fragment 5, full-size alternate slices led 49.7% to 48.8%. Both readers had seen other parts of Fragment 5’s scroll during earlier training.

Separately, on Fragment 3 at the original scale and center 30, overlapping squares with extra weight at their centers raised average precision from 27.2% to 29.4%. Four flipped or rotated views scored 27.0%. The best exploratory center with overlap was 28 at 31.1%. Seven of eight settings finished.

## A lesson from the other three pieces

We used the half-size setting selected on these same four pieces. We kept Reader v4 unchanged at 45% of the vote and gave Reader v3 the remaining 55%. For each row we trained v3 on the other three fragments twice. A separate trial deliberately shifted the labels. The three-view comparison averages the unchanged readers’ scores across three scales before ranking.

| Fragment | Unchanged | Three views | Run 1 | Run 2 | Shifted labels |
|---|---:|---:|---:|---:|---:|
| 1 | 59.6% | 61.7% | 65.7% | 65.0% | 52.2% |
| 3 | 36.9% | 41.8% | 60.2% | 58.0% | 26.0% |
| 5 | 55.3% | 52.3% | 50.1% | 50.5% | 39.9% |
| 6 | 49.7% | 55.1% | 67.6% | 67.3% | 36.0% |

On Fragments 1, 3 and 6 both runs beat all three comparisons. Fragment 5 lost about five points against the unchanged pair both times. Blending original and trained weights halfway in one exploratory trial left it about level. That idea came from seeing the loss.

Fragment 1 had the smallest advantage over three views. We had seen its first score before setting the success rule. Of 41 areas with over 2% ink coverage, 27 improved and 14 worsened. Fragment 3 gained about 10 to 12 points against its best previous setting (47.7%). The training sets overlap. Uncertainty estimates cover sampled areas, without accounting for new scrolls or new training runs. A repeat will require retraining.

## Finding a neighbor along a tear

We hid 0.207 mm strips on flat fragment scans. The first three columns show how often the correct partner ranked first among 61 choices on clean cuts. The fourth introduces a 13-micrometer depth error at the longest edge length.

| Fragment | 2.07 mm | 4.15 mm | 8.29 mm | 8.29 mm with error |
|---|---:|---:|---:|---:|
| 1 | 30% | 47% | 62% | 22% |
| 3 | 39% | 55% | 75% | 30% |
| 5 | 11% | 18% | 24% | 9% |
| 6 | 22% | 33% | 50% | 19% |

A separate four-choice texture test with a 104-micrometer gap scored 48.2% for the trained method and 41.1% for tuned correlation.

With damaged 8.3 mm edges, the matcher knew the position to within about half a millimeter. It had to rank the right partner first and locate it within 52 micrometers. We tried a five-layer offset and a depth error that varied along the edge.

| Fragment | Offset, fixed | Offset, search | Varying, fixed | Varying, search |
|---|---:|---:|---:|---:|
| 1 | 3.3% | 41.2% | 21.7% | 44.2% |
| 3 | 1.1% | 43.7% | 24.0% | 38.8% |
| 5 | 0.8% | 9.2% | 2.5% | 5.8% |
| 6 | 2.5% | 23.8% | 10.0% | 28.3% |

The search cleared the test for both errors on Fragments 1, 3 and 6. Fragment 1 relied heavily on one cut direction. Fragment 5 remained inconclusive. Repeated cuts share limited independent areas. With the offset and starting uncertainty of ±0.05, 0.13, 0.26 and 0.50 mm, success fell from 56.8% through 54.1% and 48.6% to 43.7% on Fragment 3. On Fragment 6 it fell from 37.9% through 31.2% and 27.5% to 23.8%.

## When no partner fits

We set each rule to accept at most 2% of missing-partner cases. On Fragment 1, checking the lead over the runner-up from both sides appeared to raise true acceptance from 10.4% to 24.7% across three depth conditions. Setting separate cutoffs by cut direction after seeing the results gave 27.9% and 28.1%. The advantage disappeared. No acceptance rule earned adoption.

## Which changes should carry forward?

A plain average of three views scored 52.7% across four fragments. A learned combination of 11 settings scored 50.9%, and adding surface features scored 49.3%. This comparison kept the readers themselves unchanged. The equal average used full and half size at double depth and one-third size at triple depth.

In 102 further simulated sheet tests, 93 stayed within five false joins per group of 512 missing-piece trials. The worst group had six in seven repeats and seven in two. In the last completed test, 409 correct connections against 299 reached 53 distinct scenes against 50. These related simulations do not estimate real-world accuracy.

On Fragment 1, none of 484 additional repairs improved ink ranking and stroke continuity on both halves without adding false joins. Automatic repairs stay off. The next test should fix the settings before examining unfamiliar papyrus. No new word was verified.

## Sources and acknowledgments

Data used in the preparation of this article were obtained from the EduceLab-Scrolls dataset for the detached fragments scanned at Diamond Light Source. Our four pieces are Fragment 1 (PHercParis2Fr47, Institut de France), 3 (PHercParis1Fr34), 5 (PHerc1667Cr1Fr3) and 6 (PHerc51Cr4Fr8). See Parsons, S., Parker, C. S., Chapman, C., Hayashida, M., & Seales, W. B. (2023). [EduceLab-Scrolls: Verifiable Recovery of Text from Herculaneum Papyri using X-ray CT](https://doi.org/10.48550/arXiv.2304.02084). EduceLab/The University of Kentucky, [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).

For newer scans, Giorgio Angelotti, Stephen Parsons, Sean Johnson, Elian Rafael Dal Prà, Johannes Rudolph, Paul Tafforeau, Alessandro Mirone, Paul Henderson, Hendrik Schilling, Forrest McDonald, David Josey, Youssef Nader, C. Seth Parker and W. Brent Seales. [Vesuvius Challenge – CT Scans of Herculaneum Papyri](https://scrollprize.org/data#how-to-cite). Vesuvius Challenge.

Further reading and software include the [PHerc. 358 project](https://github.com/l-pommeret/PHerc0358-first-letters), [OneSheet benchmark](https://github.com/praysimanjuntak/onesheet/tree/7a6afc3e5a8605263a2b0b37460a94c3da871a27), [Reader V3](https://github.com/DomRusso2/reader-v3), [Argus V3](https://huggingface.co/ruiconte/argus-v3), [SharpMeow’s predicted fibers](https://huggingface.co/datasets/SharpMeow/pherc1667-afv-fibers/tree/72f4a031d032cadb2f5b11c91024325c2383ad51) and [3D recto STOS](https://github.com/ericnyt/vesuvius-3d-recto-stos).

We compared [Reader v3](https://huggingface.co/domenicor046/reader-v3) and [Reader v4](https://huggingface.co/domenicor046/reader-v4) in combination using [Herculaneum ink labels](https://huggingface.co/datasets/vincentl065/herculaneum-ink-labels). Prior training may have included related material.
