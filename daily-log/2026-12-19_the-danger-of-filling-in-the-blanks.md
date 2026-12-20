# The danger of filling in the blanks

December 19, 2026 · Through 7:28 p.m. ET · [Illustrated journal](https://usaxsi.com/scrollprize/story/#day-9)

Yesterday’s tests showed how strongly the texture of papyrus repeats through neighboring slices of an X-ray scan. Today we asked what happens when several views seem to agree on a line of writing.

On the rolled scroll PHerc0343, a new map placed 27,232 of 39,840 points in one strip, up from 9,208. Following a continuous path was harder. In that strip, three depth bands agreed at 740 positions when lined up and 749 when deliberately misaligned. We could see fragments of shapes. We couldn’t verify a word.

To find out what might fool us, we turned to a detached fragment from EduceLab-Scrolls whose ink is visible in infrared light. Correcting the seams between image tiles reduced artificial jumps in shade. Smoothing the whole picture also raised the ink score, but it filled blank spaces. In the upper half of a reduced image, the number of falsely connected stretches rose from 600 to 1,186 out of 1,774. The stretches overlap. They don’t represent individual letters.

By evening, estimating one hidden X-ray layer from four neighboring layers cut reconstruction error by about 60% compared with copying the nearest layer. Separately, a simulated sheet repair found correct connections in 47 distinct scenes out of 512, up from 38. That gives us two ideas to test against known writing. Neither result establishes a new reading. Automatic joining remains off.

**What to look for next.** Can a repair preserve both a genuine pen stroke and the blank space immediately beside it?

## Measurements behind the story

| Test | First comparison | Second comparison |
|---|---|---|
| PHerc0343 wider view, 604,620 positions | Aligned agreement 33,344 | Shifted agreement 14,692 |
| PHerc0343 target strip, 39,840 positions | Aligned agreement 740 | Shifted agreement 749 |
| Fragment 1 upper half, 1,774 tested gaps | 600 falsely joined before smoothing | 1,186 after smoothing |
| Fragment 1 lower half, 975 tested gaps | 223 falsely joined before smoothing | 535 after smoothing |
| Hidden first X-ray layer, mean absolute error in scan intensity units, upper / lower | Copy nearest 2,763.6 / 2,912.3 | Estimate from four neighbors 1,118.3 / 1,164.9 |
| Simulated paths across repeated tests on 512 scenes | 234 correct accepts across 38 scenes | 361 across 47 scenes |

The gap test used overlapping 17-pixel stretches on a quarter-size image, marking the strongest 30% of usable pixels in each half. One stroke may affect several counts. The halves belong to one specimen and previous model exposure is possible. The synthetic scenes test geometric connections separately from ink detection.

## Sources

Data used in the preparation of this article were obtained from the EduceLab-Scrolls dataset for Fragment 1 (PHercParis2Fr47, Institut de France, Diamond Light Source).

- Parsons, S., Parker, C. S., Chapman, C., Hayashida, M., & Seales, W. B. (2023). [EduceLab-Scrolls: Verifiable Recovery of Text from Herculaneum Papyri using X-ray CT](https://doi.org/10.48550/arXiv.2304.02084).
- Giorgio Angelotti, Stephen Parsons, Sean Johnson, Elian Rafael Dal Prà, Johannes Rudolph, Paul Tafforeau, Alessandro Mirone, Paul Henderson, Hendrik Schilling, Forrest McDonald, David Josey, Youssef Nader, C. Seth Parker and W. Brent Seales. [Vesuvius Challenge – CT Scans of Herculaneum Papyri](https://scrollprize.org/data#how-to-cite). Vesuvius Challenge. PHerc0343.
