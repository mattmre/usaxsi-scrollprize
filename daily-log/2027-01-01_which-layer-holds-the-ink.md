# Which layer holds the ink?

**January 1, 2027** · [Illustrated Day 15](https://usaxsi.com/scrollprize/story/#day-15) · [Previous report](2026-12-25_half-a-sheet-away.md)

We reviewed completed comparisons after December 25 at 9:20 p.m. through January 1 at 7:30 p.m. Eastern time. The January recheck used existing predictions. We also made a new cross section from the published surfaces to show the limits of a fixed depth test.

## How far apart are the lines?

![Seven traced surfaces in a cross section of Herculaneum scroll PHerc0139, with traces 43 and 44 in rust and teal.](../visuals/day15-pherc0139-traces.png)

Each line shows where a published surface crosses the same plane in the scan. Rust follows trace 43 and teal follows 44. Some gray traces overlap. The dashed box marks the area enlarged below.

We intersected the public PHerc0139 surface grids numbered 41 through 47 with scan plane z = 6000 in the 9.362 µm volume dated July 28, 2025. Each valid grid cell was split along its upper-left to lower-right diagonal. Straight segments connect the interpolated intersections on each triangle. At three rows we measured the difference between the rightmost x coordinates of traces 43 and 44, multiplying by 9.362 µm per voxel.

![Three horizontal spans between traces 43 and 44 measure 389, 139 and 106 micrometers.](../visuals/day15-pherc0139-detail.png)

Read the short black lines between the dots. The dotted lines lead to the labels. We measured horizontally across the image. The angle of the papyrus affects the result.

| Position | Scan row | Horizontal distance |
|---|---:|---:|
| A | 3000 | 389 µm |
| B | 3300 | 139 µm |
| C | 3600 | 106 µm |

These are illustrative horizontal spans in one cross section. Slope, overlap and uncertainty in the traces prevent us from inferring sheet thickness, the nearest surface or a perpendicular distance. Close traces can represent overlapping reconstructions. Counting them does not give a physical page count.

We used a fixed shift of 84.3 micrometers in the scan. We did not verify that the shift landed on the next sheet at every point. The average change met our limit, but that does not establish zero bleed-through. The two test areas were set aside for this comparison and may have been familiar to the readers during training.

## What changes when we move the reader?

![Four views of the same area on wrap 44 show reference marks, two ink predictions and a prediction after shifting the reader deeper.](../visuals/day15-pherc0139-ink.png)

A shows model-assisted reference marks. B and C show how strongly two readers predict ink. D combines their predictions after shifting the sampling center 84.3 micrometers deeper. Gray areas were excluded. These are maps made from scan data.

The panel repeats the Day 14 detail of trace 44 so readers can compare the two programs separately. The color scale for B–D is the logistic transform of each saved score. Panel D changes both the sampling position and the combination of readers relative to B or C. It illustrates the control. We used the same reader combination at both positions for the numerical comparisons. The crop is illustrative and is not registered to the section above. The labels are model-assisted and previous exposure in training is possible.

## Late December 25 · Fragment 1

On the detached piece, four reflected views together scored 62.8% average precision compared with 61.5% for four rotations. Reflections won 18 of 32 regions. In a separate series using a different reader and a single reflected orientation, centers 26, 28, 30, 32 and 34 scored 48.2%, 49.1%, 50.3%, 51.7% and 52.9%. The best score was at the endpoint. A peak has yet to be established. Average precision measures ranking against reference marks, not the fraction of a text recovered.

## January 1 · Same scroll, five areas

Giving the first reader more influence raised the estimated difference between the target and displaced scores on five previously studied areas. We divided each area into blocks, resampled blocks together for both choices 2,048 times, and took the middle 95% of paired differences. “Clear” means that the lower endpoint exceeded zero.

| Trace | 4 × 4 grid | 8 × 8 grid | 16 × 16 grid |
|---|---:|---:|---:|
| 35 | Clear | Clear | Clear |
| 39 | Unclear | Unclear | Unclear |
| 40 | Clear | Clear | Clear |
| 41 | Unclear | Unclear | Unclear |
| 44 | Unclear | Clear | Clear |

Only two estimates stayed clear across all three partitions. The recheck compares two ways of combining saved predictions. It does not establish an improvement over every earlier setting or transfer to another scroll.

## Sliding the reference marks

Across four exposed fragments the estimated gain was positive at the main depth and the two nearby depths. We then subtracted the gain still present when the reference marks were displaced sideways on the page. For each direction we scored only pixels valid in both positions, without wrapping edges. The table counts comparisons with a positive lower endpoint on each grid for the main depth. Steps are per coordinate in reduced image pixels.

| Shift | Checks | 8 × 8 grid | 4 × 4 grid |
|---|---:|---:|---:|
| 64 or 160 | 64 | 18 | 17 |
| 8, 16 or 32 | 96 | 19 | 20 |
| 1, 2 or 4 | 96 | 5 | 6 |

On the 8 × 8 grid, Fragment 3 accounted for 18 of 19 clear medium-shift results. Small shifts can still overlap the original stroke. These comparisons reuse the same images and their intervals are descriptive. The counts are neither independent trials nor a measure of reading accuracy. We excluded unfinished comparisons.

## Decision

No change to the reader or automatic joins. We need an independent reference and a local check on where the adjacent surface lies. No new word was verified.

## Sources and image credits

Figures 1–3 and the cover were plotted by USA Nexus Super Intelligence (USAXSI) from [Vesuvius Challenge – CT Scans of Herculaneum Papyri](https://scrollprize.org/data#how-to-cite), Giorgio Angelotti, Stephen Parsons, Sean Johnson, Elian Rafael Dal Prà, Johannes Rudolph, Paul Tafforeau, Alessandro Mirone, Paul Henderson, Hendrik Schilling, Forrest McDonald, David Josey, Youssef Nader, C. Seth Parker and W. Brent Seales. PHerc0139, published surface coordinates and ink references, [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). We intersected the surfaces with a plane, selected a detail, added measurements and mapped reader scores to color. The ink comparison uses [Reader v3](https://huggingface.co/domenicor046/reader-v3) and [Reader v4](https://huggingface.co/domenicor046/reader-v4).

Data used in the preparation of this article were obtained from the EduceLab-Scrolls dataset for the detached fragments scanned at Diamond Light Source. See Parsons, S., Parker, C. S., Chapman, C., Hayashida, M., & Seales, W. B. (2023). [EduceLab-Scrolls: Verifiable Recovery of Text from Herculaneum Papyri using X-ray CT](https://doi.org/10.48550/arXiv.2304.02084). EduceLab/The University of Kentucky, [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). The fragment figures use aggregate scores and an invented stroke.
