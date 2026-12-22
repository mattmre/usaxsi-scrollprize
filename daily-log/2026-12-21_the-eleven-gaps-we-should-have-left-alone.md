# The eleven gaps we should have left alone

**Monday, December 21, 2026 · Through 11:30 p.m. ET** · [Illustrated Day 11](https://usaxsi.com/scrollprize/story/#day-11) · [Previous report](2026-12-20_the-line-that-moved-with-the-grid.md)

On Sunday the grid used to look for ink left a line of its own. Smoothing that line sometimes joined marks across real gaps. Could we tell which gaps to leave alone? We tested both cutting and joining on Fragment 1, a detached piece of papyrus with an infrared tracing.

## Four cuts and a second look

Four cuts chosen together removed 73 pixels from the predictions. Of those, 69 fell on the tracing. We also tried using changes in X-ray brightness and estimates of the papyrus texture to help the reader separate ink from its background. Neither improved the ink ranking consistently across both halves.

Combining the original grid with three shifted grids raised average precision from 37.67% to 42.33% for Reader and from 40.45% to 44.08% for Argus. These are averages over four detached fragments from three parent objects. The estimated cost rose from 293 to 1,017 calls per reader.

We then revisited the busiest 62.5% of eligible squares on eight familiar OneSheet views. For each 100 pixels removed from the ink predictions we allowed up to 43 additions. The four objects have equal weight. Changes are in percentage points against a single grid.

| Program | Share of marked ink found | Share of blanks called ink |
|---|---:|---:|
| Reader V3 | +1.088 | −1.897 |
| Argus V3 | +0.761 | −1.471 |

Neither measure worsened on any view for either model. We chose the settings using these views. They still need a test on unfamiliar material.

## The answer under the strip

Two apparently plausible curves made opposite mistakes. The brightness check accepted one with none of 155 new pixels on traced ink. It rejected another with all 234 on ink. To see how much the uncertain ends mattered, we hid strips of the tracing and used the visible marks on either side to predict the missing part.

| Hidden width in reduced pixels | Pairs tested | Pairs without a path | Straight lines wholly on ink | Curves wholly on ink |
|---|---:|---:|---:|---:|
| 8, 16 and 32 combined | 90 | 0 | 88 | 82 |
| 64 | 50 | 11 | 30 | 21 |

Both unrestricted methods joined all 11 disconnected pairs. A strict rule rejected all 50 wide crossings, including 39 connected pairs. Connectivity was checked within each strip and its boundary columns, allowing diagonal steps. The tests overlap. They measure recovery of known marks.

On 4,437 candidate pairs, a rule trained on the opposite half of the tracing chose 120 disconnected pairs among 3,752, compared with 235 for matching nearby ends. On 28 routes from actual scan predictions the rule chose 16, of which seven followed ink throughout. The shortest 16 matched by half gave eight.

## Following the right sheet

When two simulated views shared a swap, they agreed on 1,101 wrong routes across repeated tests of 512 scenes. On PHerc1667, ten pairs of predicted traces appeared to line up almost as closely with nearby comparison surfaces as with the surface at their location. Physical sheet identity remains unresolved.

We then expanded the depth search on Fragment 1 to 33 X-ray layers across the exposed surface. The reader sampled 17 layers at a time. Scores below are average precision on 1,816,761 valid four-by-four cells.

| Sampling method | Full surface | Outside the earlier crop |
|---|---:|---:|
| Fixed depth | 46.76% | 41.63% |
| One moving band | 42.84% | 38.45% |
| Three weighted bands | 44.31% | 39.02% |
| Weights shifted sideways | 43.95% | 38.78% |
| Fixed when uncertain | 46.01% | 40.71% |

These are competing guesses about depth on one detached fragment. The fixed view scored best, even away from the original patch.

## What held up by nightfall

- The 62.5% second pass took less CPU time than the 75% pass in 20 of 21 comparisons for each reader. Median savings were 6.22% for Reader and 6.45% for Argus. Seven views appeared three times each.
- A separate retry simulation used measured costs and invented outage histories. The previous round’s choice cost less than using a fixed error estimate in 21 of 21 rounds. This measures modeled cost, not production throughput.
- Of 98 new broader retests on simulated sheets, 94 passed. The other four exceeded the five-per-512 limit on false connections when a piece was missing. The last comparison rose from 277 to 394 correct connections over 47 and 51 distinct scenes respectively. Methods changed between tests.
- None of 312 additional repair variations improved both ranking and stroke continuity without more false joins in both halves of Fragment 1. These tests reused predictions on the same fragment.

We kept fixed sampling and left automatic repairs off. The next test needs a mixture of genuine breaks and hidden strokes on previously unseen material. No new word was verified.

## Sources and acknowledgments

Data used in the preparation of this article were obtained from the EduceLab-Scrolls dataset for the detached fragments scanned at Diamond Light Source. The restoration study used Fragment 1 (PHercParis2Fr47, Institut de France). See Parsons, S., Parker, C. S., Chapman, C., Hayashida, M., & Seales, W. B. (2023). [EduceLab-Scrolls: Verifiable Recovery of Text from Herculaneum Papyri using X-ray CT](https://doi.org/10.48550/arXiv.2304.02084). EduceLab/The University of Kentucky, [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).

For newer scans, Giorgio Angelotti, Stephen Parsons, Sean Johnson, Elian Rafael Dal Prà, Johannes Rudolph, Paul Tafforeau, Alessandro Mirone, Paul Henderson, Hendrik Schilling, Forrest McDonald, David Josey, Youssef Nader, C. Seth Parker and W. Brent Seales. [Vesuvius Challenge – CT Scans of Herculaneum Papyri](https://scrollprize.org/data#how-to-cite). Vesuvius Challenge.

Further reading and software include the [PHerc. 358 project](https://github.com/l-pommeret/PHerc0358-first-letters), [OneSheet benchmark](https://github.com/praysimanjuntak/onesheet/tree/7a6afc3e5a8605263a2b0b37460a94c3da871a27), [Reader V3](https://github.com/DomRusso2/reader-v3), [Argus V3](https://huggingface.co/ruiconte/argus-v3), [SharpMeow’s predicted fibers](https://huggingface.co/datasets/SharpMeow/pherc1667-afv-fibers/tree/72f4a031d032cadb2f5b11c91024325c2383ad51) and [3D recto STOS](https://github.com/ericnyt/vesuvius-3d-recto-stos).

Additional sources include the [ScrollPrize/villa](https://github.com/ScrollPrize/villa) software for Koine and the [Herculaneum ink labels](https://huggingface.co/datasets/vincentl065/herculaneum-ink-labels). The depth study used Koine versions 3 and 4. We cannot rule out previous exposure to these objects during model training.
