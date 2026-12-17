# Negative Controls and Retired Ideas (December 11–17, 2026)

What we tried and dropped, with the measurement that decided it. The raw outputs are not in this repository.

| Date | Idea | What we hoped | What we measured | Decision |
|---|---|---|---|---|
| Dec 11 | **NeDO, a pretrained neural optimizer, vs a classical solver (PCG)** on fragments F1 and F3 | Better ink ranking | AP 0.665228 vs 0.665134 (F1) and 0.642437 vs 0.642264 (F3), under 0.0002 apart. A misleading but consistent neighbour fooled NeDO at 2,195 of 2,200 unsupported positions | Keep PCG |
| Dec 12 | **Subtracting neighbouring samples** to remove false alarms on blank papyrus | 0% false alarms | The 0% came from an error in our synthetic generator, which copied each neighbour's noise and shrank it 22.4×. With independent noise, false alarms were 100% | Dropped; error documented |
| Dec 12 | **Pooling many small (`33³`, 107 µm) samples** | Recover ink signal from small cubes | 0 of 574 settings passed; adjacent blanks correlate at 0.867; descriptors near chance (AUROC about 0.53) | Dropped; use `256³` crops |
| Dec 12 | **A 12-region human trial** | Confirm a gain in mark placement | Power analysis: 6.4% chance of a conclusive result (48.7% for a larger 12-person design) | Not run |
| Dec 14 | **Virtual neighbouring sheets** in the `sheetlock2d` solver | Fewer wrap jumps | Worse than one sheet: better/worse on 22/42 patches with CT and 21/33 with model surfaces | Cut |
| Dec 14 | **CT-guided repair of four-sided holes** | Beat analytic interpolation | Lost to the analytic Coons patch at 80, 120 and 160 vox (71.6% vs 88.2%) | Cut; `repair-holes` uses Coons |
| Dec 14 | **Re-centring surface volumes** before `ink_9um` | Better flat ink detection (`F0.5`) | 37.6% vs 39.0% for a simple depth shift, on 5 held-out `PHercParis4` segments | Cut |
| Dec 15 | **A 3D U-Net trained from scratch** | Beat local flattening | AP 0.285 and 0.242 on `PHerc0841 seg1` and `seg2`, where chance is 0.213 and 0.227; strong bleed from neighbouring sheets (+0.31 and +0.35) | Stopped |
| Dec 15 | **Extra calibration and alternative sheet solvers** for `rectocube3d` | Higher AP | Between 0.0035 and 0.0137 lower AP, or no clear difference, at up to twice the run time | Keep `v3.0-FAST` |
| Dec 16 | **Searching 11 candidate sheets, and copying edits automatically** | Fewer tracing errors | 1.24% gain against a 10% target; automatic copying fixed 136 positions and spoiled 47 | Not adopted; edits stay reversible |
| Dec 17 | **Doubling the sheet cap (44 → 88)** in `rectocube3d` | Higher AP | +2.3 AP points on `PHerc0841 seg1`, but false layers in synthetic tests and 1.9× the cost | Not adopted |
| Dec 17 | **Averaging linear interpolation with the pinned decoder** | Better transfer to 7.91 µm scrolls | Error on 52 patches fell from 2.111 to 1.408 vox, but with two new large errors (one patch 2.99 → 27.68 vox), and ATLAS got worse (0.420 → 1.303 vox) | Not adopted; kept for comparison |
