# 2026-12-13 · The Simulated Air-Gap Cliff Before Crushed Papyrus Layers Blur Together

## Why This Matters
When Mount Vesuvius buried the Herculaneum library, tightly wound papyrus sheets pressed flush against each other. As long as a sliver of dark air separates two sheets, X-rays distinguish them cleanly; once the gap vanishes, two faces merge into one bright stripe. On December 13, simulated contact profiles and historical tracing diagnostics quantified how rapidly source separation breaks down — and tested two tempting shortcuts that failed.

## Key Findings
- **Simulated air-gap cliff (163,840 controlled profiles):** When only one of two touching faces carries ink, one-sided **average precision** fell to a coin flip at **9.5 voxels** (**50.51%** under exact coincidence; **51.16%** under variable depth and blur), climbed through **67.14%** at **11.0 voxels** and **84.20%** at **12.0 voxels**, and reached **98.64%** at **14.0 voxels**.
- **Historical jump risk:** In separate historical three-sheet traces across 29 crops, wrong-layer jumps occurred **4.6× more often** in the tightest compressed regions.
- **Retired shortcuts:** Snapping trace estimates to the brightest local CT peak lowered accuracy from **68.42% to 54.99%** as paths drifted onto brighter neighboring wraps, while a modeled pressure-pulse heuristic scored 720 correct against 725 for a shuffled signal.

## Takeaway
No shortcut can invent physical separation once X-rays blur touching sheets together. Surface tools should focus on the last open strip before contact and flag compressed regions for human inspection — directly motivating `sheetlock2d`'s disagreement risk ranking on December 14.
