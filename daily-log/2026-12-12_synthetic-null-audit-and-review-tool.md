# 2026-12-12 · How Auditing a "Too Good to Be True" 0% False-Alarm Score Saved the Project

## Why This Matters
A seemingly miraculous 0% false-alarm rate on blank papyrus would have derailed every experiment built on top of it. Independent scrutiny caught a hidden circular noise-copying flaw in the synthetic test generator before anyone trusted the result — and simultaneously proved that ancient Greek pen strokes require millimeter-scale 3D context (`256³`), not tiny `0.1 mm` patches.

## What we learned
- **An apparent breakthrough was an artefact.** Subtracting neighbouring samples seemed to give 0% false alarms on blank areas. An independent check found that our synthetic generator had copied each neighbour's noise with a circular shift (`np.roll`) and shrunk it 22.4×. With independent noise per neighbour, false alarms on blanks went from **0% to 100%**. We dropped the result.
- **Small local samples were not enough.** In our tests, `33³` descriptors (107 µm) stayed near chance (AUROC about 0.53). Pooling many sites did not help: adjacent blank samples were strongly correlated (0.867), and 0 of 574 settings passed. We moved to `256³` crops, which stay under the 2.5 mm 3D Ink Prize limit (up to 267 voxels per side at 9.362 µm).
- **A planned human trial was too small.** A power analysis gave a 12-region crossover trial a **6.4%** chance of a conclusive result, so we did not run it.

## Packaged
- [`packages/vc3d-review-rc/`](../packages/vc3d-review-rc/): a review tool with a synthetic selftest (15 named checks). On one Windows machine, repeated runs gave byte-identical output. Outside users have not tried it, and native VC3D import is unverified.
