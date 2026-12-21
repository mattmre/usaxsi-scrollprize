# The line that moved with the grid

**Sunday, December 20, 2026 · Through 11:10 p.m. ET** · [Illustrated Day 10](https://usaxsi.com/scrollprize/story/#day-10)

Yesterday we found a way to make a damaged stroke look whole. We also found that the same treatment could draw a line through a gap. On Sunday we moved the grid that divides an X-ray image into small squares, leaving the papyrus exactly where it was.

## Follow the line

On two strips of EduceLab-Scrolls Fragment 1, the largest jump in predicted ink scores followed a tile boundary in every placement. Here are the row numbers in the fragment image, increasing downward.

| Vertical shift in pixels | 0 | 64 | 128 | 192 |
|---|---:|---:|---:|---:|
| Lower strip | 1,792 | 1,600 | 1,664 | 1,728 |
| Upper strip | 768 | 576 | 640 | 704 |

A 192-pixel shift on the lower strip cut the share of gaps falsely joined from 34.35% to 9.99% and raised intact paths from 53.71% to 70.74% at 30% coverage. None of the shifts improved both measures on the upper strip.

Letting tiles overlap and trusting the center more than the edge made the seam fade. Yet it also filled more of the gaps between strokes in the upper strip.

| Fragment 1 measurement | One grid | Weighted overlap |
|---|---:|---:|
| Lower peak jump relative to the median | 41.43× | 2.12× |
| Upper peak jump relative to the median | 38.81× | 1.35× |
| Upper traced paths kept intact | 51.56% | 57.49% |
| Upper gaps falsely joined | 23.09% | 39.47% |

The path checks mark the strongest 30% of the usable area in both versions. Overlapping 65-pixel stretches are correlated. The two strips come from the same fragment. Earlier tests also found that estimating a hidden X-ray layer from four neighbors reproduced the original reader output more closely than copying the next layer. Extrapolating beyond the available stack still caused extra false joins.

## Keep track of the sheet

At a fold, neighboring turns can nearly touch. With a stable clue to sheet identity, a tracker cut crossing errors from 275 to 97 in 1,024 simulated starts. Both methods still ended on the wrong sheet 62 times. In PHerc1667, nine promising groups of points among 213 led back to two predicted fibers. Both favored the marked front face when we removed nearby markings. The fibers are predictions. They cannot independently prove that we followed the right sheet.

In 140 broader retests on simulated sheets after the December 19 article, 125 met the criteria for avoiding wrong joins while retaining enough correct ones. Conditions changed across repeats. The last comparison found 439 correct connections against 317, spread over 57 versus 51 distinct scenes. In a separate stress test that swapped neighboring candidates and introduced a more complicated bend, both rules missed the limit of five false connections per 512-case missing-part panel. The worst counts were 18 and 19. Automatic joining stays off.

## Compare the readers

On eight published OneSheet views of four objects, Argus made fewer false alarms than the stock reader when both found 80% of the marked ink. At the same numerical cutoff it found more ink but also called more blank pixels ink. Scores give each object equal weight.

| Share of blank pixels marked as ink | Stock reader | Argus |
|---|---:|---:|
| At 80% ink recall | 19.99% | 17.16% |
| At a score cutoff of 0.5 | 9.94% | 21.71% |

On Fragment 6, the same patch could get a different prediction at a tile corner and at its center. Center weighting raised Argus average precision from 46.75% to 49.60% over the fragment test. On 12 selected sparse windows from three other objects, Reader improved from 47.60% to 52.33% while Argus fell from 59.82% to 57.11%. These are different panels. On four PHerc1447 windows the Argus loss persisted even with shared brightness scaling.

In a separate simulation with one persistent fault among 16 items, splitting failed batches took fewer calls than retrying items individually (9 versus 17), but processed more items including repeats (46 versus 32). Timing trials were still running at the cutoff.

## Let the reader leave a gap

On 24 proposed repairs of Fragment 1, checking both width and openings raised the number of added pixels on traced ink from 107 to 140 out of 168. Of the 24 repairs, 17 matched fully, four partly and three missed completely. Declining seven repairs spared one wholly wrong stroke at the cost of four fully correct ones. When we counted each wrong pixel as three times the cost of a right pixel, 149 of 999 size-matched random selections did at least as well as the selective rule.

These experiments used previously studied material and overlapping tests. No change to the default reader and no verified new word. The next test is whether a repair stays put when the grid moves on a new piece of papyrus.

## Sources and acknowledgments

Data used in the preparation of this article were obtained from the EduceLab-Scrolls dataset for Fragment 1 (PHercParis2Fr47, Institut de France) and [Fragment 6 (PHerc51Cr4Fr8, labels distributed by vincentl065)](https://huggingface.co/datasets/vincentl065/herculaneum-ink-labels/tree/e5db4e3708dcc9d2377953e48ec13173981775a6/Fragments/PHerc51Cr4Fr8/Frag6). Both were scanned at Diamond Light Source. See Parsons, S., Parker, C. S., Chapman, C., Hayashida, M., & Seales, W. B. (2023). [EduceLab-Scrolls: Verifiable Recovery of Text from Herculaneum Papyri using X-ray CT](https://doi.org/10.48550/arXiv.2304.02084). EduceLab/The University of Kentucky, [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).

For newer scans, Giorgio Angelotti, Stephen Parsons, Sean Johnson, Elian Rafael Dal Prà, Johannes Rudolph, Paul Tafforeau, Alessandro Mirone, Paul Henderson, Hendrik Schilling, Forrest McDonald, David Josey, Youssef Nader, C. Seth Parker and W. Brent Seales. [Vesuvius Challenge – CT Scans of Herculaneum Papyri](https://scrollprize.org/data#how-to-cite). Vesuvius Challenge.

Further reading and software include the [PHerc. 358 project](https://github.com/l-pommeret/PHerc0358-first-letters), [OneSheet benchmark](https://github.com/praysimanjuntak/onesheet/tree/7a6afc3e5a8605263a2b0b37460a94c3da871a27), [Reader V3](https://github.com/DomRusso2/reader-v3), [Argus V3](https://huggingface.co/ruiconte/argus-v3), [SharpMeow’s predicted fibers](https://huggingface.co/datasets/SharpMeow/pherc1667-afv-fibers/tree/72f4a031d032cadb2f5b11c91024325c2383ad51) and [3D recto STOS](https://github.com/ericnyt/vesuvius-3d-recto-stos).
