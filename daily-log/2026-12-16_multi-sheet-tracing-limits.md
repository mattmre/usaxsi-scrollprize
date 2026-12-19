# 2026-12-16 · Why a Half-Degree Tilt Ruins Neighbor-Guided Scroll Tracing

## Why This Matters
Because papyrus sheets wind around a scroll like tight concentric rings, an already-traced turn ought to predict where its neighbor lies next. Testing that intuition on real scroll geometries revealed a sharp trade-off: known neighbors can cut forecasting error by a third, yet tiny angle mistakes or automatic edit copying do more harm than good — explaining why neighbor guidance belongs in human review overlays, not automated merges.

## Results
- **Known neighbours help on average.** On `PHerc0332` (455 of 510 histories qualified), using already-traced neighbouring turns cut the 2° forecast error by **34.6%** (5.171 → 3.382 vox). It improved 293 forecasts and worsened 162.
- **The gain is fragile.** A bearing error of only ±0.5° raised the error from 3.67 to 10.02 vox, worse than the 8.46 vox from using the target sheet's own history alone.
- **A wider search can pick the wrong sheet.** On 2,048 simulated objects, searching 11 candidates with a local fallback raised two-step accuracy from 57.68% to 71.34%. With a deliberately shifted start, it chose the wrong layer 88.48% of the time, against 72.61% for the local method. In the tightest packing, the two tied at 38.51%, and the local method used 59.5% fewer attempts.
- **Copied corrections also do damage.** On `PHercParis4`, propagating exact corrections raised completed lines from 36 to 44 of 175. It fixed 136 positions and spoiled 47 that had been right.

## Decision
No automatic joins. Forecasts stay visible as suggestions, and every edit must be reversible.
