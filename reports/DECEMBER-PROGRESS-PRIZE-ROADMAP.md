# December 2026 Progress Prize: Release Plan

**Deadline:** December 31, 2026, 11:59pm Pacific · **Rules:** [scrollprize.org/prizes](https://scrollprize.org/prizes)

The rules favour work that is released early, used by the community, improves results on real data, compares methods side by side on several scrolls, and works with VC3D and standard formats. They also ask for separate submissions unless contributions are closely coupled. We therefore plan two:

1. **`sheetlock2d`** (main submission): bridging and hole repair for VC3D `.tifxyz` surfaces.
2. **`rectocube3d`** (separate submission): crop-local 3D ink detection.

The Lean proofs and `vc3d-review-rc` are supporting material.

## Where things stand (December 17)

| Item | Done | Still needed | Target |
|---|---|---|---|
| **`sheetlock2d` v0.1.0** | 99-patch ATLAS benchmark with frozen settings; 52-patch test on three unseen scrolls; synthetic replay with receipt; 18 unit tests | Install on a clean machine by someone else; open results in the VC3D desktop app and record it; publish per-patch benchmark outputs; make wide gaps respect `--abstain-above` | Dec 22 |
| **`rectocube3d` v0.1.0rc2** | Runs on the open `PHerc0211` volume; compared with `ink_3d_dino_guided` on 158 cubes; interrupted runs resume exactly; 10 unit tests | Explicit volume origin for cutouts; a reserved-region check or warning; one manifest covering all benchmark outputs | Dec 24 |
| **Use by others** | Contributing guide written | Public release, then feedback from segmenters. **No outside use yet** | Dec 18–30 |
| **Licenses and provenance** | MIT applied across all USAXSI packages; upstream revisions pinned in [`THIRD_PARTY_NOTICES.md`](../THIRD_PARTY_NOTICES.md); automated package tests passing | Ask about the undeclared `winding_surface_model` license; final link check | Dec 28–30 |

## Commitments

1. We will not claim newly read letters, or a qualifying 3D Ink region, without independent verification.
2. Failures are published next to successes in [`daily-log/`](../daily-log/) and the [retired-ideas list](NEGATIVE-CONTROLS-AND-RETIRED-BRANCHES.md).
3. Every upstream dataset, model and codebase is credited.
