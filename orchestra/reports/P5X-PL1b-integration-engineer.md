# P5X-PL1b — integration-engineer: each code's W vs the Fix_W notebook's corrected W (D-247)

Cost: 164,069 tokens, 74 tool uses, 1,161 s.
Evidence: /home/danliba/bench-runs/p5x-pl1b-evidence/ (PL1b-report.md, pl1b_tables.md, pl1b_numbers.json, 5 PNGs). Conductor checks: viewed pl1b_profiles_top200.png and pl1b_map_maxdiff.png (m/s only, consistent with the text); no src/ change between the agent's HEAD 8757fbcd and main. Note (D-248 units rule): the agent's report has 2 lines with percentages; the conductor quotes m/s and ratios only.

# P5X-PL1b: does each code use the Fix_W notebook's corrected W? (October 2013, Peru box, native C-grid)

All files in `/home/danliba/bench-runs/p5x-pl1b-evidence/`. Nothing written in the repository.

## Figures (made first)
- `pl1b_profiles_full.png`, `pl1b_profiles_top200.png` (12 points, monthly mean, depth downward, reference thick grey under each code)
- `pl1b_section_12S.png` (j = 232, i = 193..287; reference + 4 codes on one W scale; code minus reference on one difference scale)
- `pl1b_map_maxdiff.png` (per column max |diff| over wet levels and all 31 days), `pl1b_map_maxdiff_monthly.png` (same on the monthly mean)

## Reference and mapping
- `W_2013-10fc_peru.nc`, variable `W_fixed` (time_counter 31, depthw 50, y 390, x 373), float32, sign of the raw `vovecrtz` (up positive); NaN where k > raw mbathy.
- Compared in W POSITIVE DOWN (the sign of the fork, KELP and stock): ref = -W_fixed. Confirmed on record 0: max |W - ref| 8.7e-5 vs max |W + ref| 1.6e-2 (fork).
- Mapping: no shift, no crop. The golden y, x (390 x 373) are the mesh's (j, i); reference level k = code level k (k = 0 surface w point ... 49). Checks: raw `mbathy_raw` == derived nlev at all 121,243 wet columns; `H_bottom` == fork H (max diff 0.0). Wet levels = k < nlev, k = 0 included. The fork/KELP hold 51 interfaces (k = nlev is the floor, 0); stock and the reference hold 50 (level 50 not compared).

## What each code holds
- Fork CPU: `_run._build_record` (default config: continuity + fixw), float64 (51, ny, nx). Fork GPU: `load_record` into a one-slot ring, `slot.w.copy_to_host()`. **CPU vs GPU: identical, 0 differing values of 7,418,970 on all 31 days.**
- KELP: `K_dayNN.npy` of P5X-PL1 confirmed: KELP's reader re-run for records 0, 13, 30 equals the files bit for bit; all 31 files (51, 390, 373) float64. Residual surface, no correction.
- Stock Parcels: `fs.W.data` (float32, time/depth/y/x, 50 levels) of the FieldSet built as `bench/case2._fieldset`; it equals -vovecrtz of the file (max |stock + file| = 0 over 31 records, `stock_info.json`), i.e. the raw file W, with no correction.

## Results (monthly-mean profiles; full per-point tables with daily ranges in `pl1b_tables.md`, `pl1b_numbers.json`)
Per point: max|diff| m/s (depth m) / RMS diff m/s / as fraction of the reference column max|W| / of its column RMS.

| point | fork CPU = GPU | KELP = (stock to 3 digits) |
|---|---|---|
| N3S-shelf | 9.2e-13 (20) / 3.9e-13 / 2.8e-8 / 1.8e-8 | 1.50e-8 (0) / 1.10e-8 / 4.5e-4 / 5.2e-4 |
| coast-5S | 8.9e-13 / 3.9e-13 / 3.0e-8 / 2.0e-8 | 1.10e-8 / 7.8e-9 / 3.7e-4 / 3.9e-4 |
| coast-9S | 3.0e-13 / 1.5e-13 / 1.4e-8 / 1.3e-8 | 7.18e-8 / 4.7e-8 / 3.3e-3 / 4.1e-3 |
| coast-12S | 6.1e-13 / 2.4e-13 / 9.6e-9 / 7.0e-9 | 4.23e-8 / 2.8e-8 / 6.7e-4 / 8.2e-4 |
| coast-14S | 4.0e-12 / 1.4e-12 / 5.1e-8 / 2.6e-8 | 3.55e-8 / 2.8e-8 / 4.5e-4 / 5.2e-4 |
| break-12S | 1.0e-12 / 5.4e-13 / 3.7e-8 / 4.2e-8 | 3.12e-8 / 2.6e-8 / 1.1e-3 / 2.0e-3 |
| break-14S | 1.9e-12 / 8.6e-13 / 2.8e-8 / 2.1e-8 | 2.09e-8 / 1.7e-8 / 3.2e-4 / 4.2e-4 |
| off-5S-85W | 1.5e-11 (2079) / 5.1e-12 / 1.8e-7 / 3.3e-7 | 2.55e-8 / 2.2e-8 / 3.2e-4 / 1.5e-3 |
| off-9S-85W | 2.0e-11 (3040) / 5.4e-12 / 9.8e-7 / 6.0e-7 | 5.92e-8 / 5.2e-8 / 2.9e-3 / 5.9e-3 |
| S27S-shelf | 3.2e-12 / 1.6e-12 / 2.4e-8 / 3.3e-8 | 1.70e-8 / 1.4e-8 / 1.3e-4 / 2.8e-4 |
| rule4-j111 | 2.73e-5 (27) / 1.41e-5 / 0.69 / 0.65 | KELP 2.09e-4 (0) / 1.51e-4 / 5.3 / 6.9; stock 5.9e-9 / 4.4e-9 / 1.5e-4 / 2.0e-4 |
| rule4-j117 | 3.15e-6 (4) / 2.15e-6 / 0.38 / 0.41 | KELP 1.26e-4 (0) / 8.1e-5 / 15 / 15; stock 5.6e-9 / 3.7e-9 / 6.9e-4 / 7.0e-4 |

Day by day, per point (min / median / max of the per-day max|diff|): fork 3e-13..5e-11 at the 10 standard points (medians 2e-12..1.3e-10; max over the 10 points 3.3e-10), rule4-j111 5.8e-6 / 3.3e-5 / 6.9e-5, rule4-j117 1.6e-7 / 3.2e-6 / 5.6e-6. KELP and stock at the 10 standard points: medians 0.9e-7..2.6e-7, max up to 7.7e-7 (fraction of that day's max|W|: median 2.4e-4..1.1e-2, max 5.7e-2); KELP at the rule-4 points 1.7e-5..6.3e-4 (j111), 2.0e-5..1.8e-4 (j117); stock there 2.3e-8..3.3e-7.

Whole box, 121,243 wet columns (monthly mean: median / max over columns of col max|diff|; col RMS diff; fraction of col max|ref|):

| code | col max abs | col RMS | fraction of max (median / max) | per-day box max (min / med / max), all-days max | median over columns of per-day col max (min / med / max) |
|---|---|---|---|---|---|
| fork CPU = GPU | 1.6e-11 / 3.96e-5 | 5.2e-12 / 2.41e-5 | 3.9e-7 / 1.8 | 3.9e-5 / 5.4e-5 / 1.13e-4; 1.13e-4 at j115 i371 day 3 | 8.5e-11 / 8.7e-11 / 8.9e-11 |
| KELP | 2.85e-8 / 2.09e-4 | 2.50e-8 / 1.51e-4 | 6.0e-4 / 17 | 1.0e-4 / 1.9e-4 / 6.3e-4; 6.3e-4 at j111 i371 day 3 | 3.8e-8 / 8.5e-8 / 2.3e-7 |
| stock | 2.85e-8 / 1.70e-7 | 2.50e-8 / 1.27e-7 | 6.0e-4 / 9.2 (small-W columns) | 5.4e-7 / 7.9e-7 / 1.14e-6; 1.14e-6 at j389 i121 day 27 | 3.8e-8 / 8.5e-8 / 2.3e-7 |

Columns with monthly max|diff| > 1e-9: fork 7 (of 121,243); KELP 119,963; stock 119,966. > 1e-7: fork 7, KELP 99, stock 92. Above 1e-6: fork 7, KELP 7, stock 0.

## Where and why (beyond round-off)
1. **Fork (CPU = GPU), outside 7 columns: round-off only.** Max 1.2e-10 m/s (monthly mean), at deep levels (1.3-1.8 km) of the deepest columns, median 1.6e-11; relative to column RMS median 4.5e-7. This is the float32 file/reference W versus a float64 continuity W computed from float32 u, v. The fork reproduces the notebook's correction (the fork's w[0] is exactly 0 and the diff to the reference has no surface term).
2. **Fork, 7 columns (j = 111..117, i = 371): differs beyond round-off**, all levels, all days: monthly max 2.7e-5 (j111, 27 m), 1.1e-6 (j112), 2.45e-5 (j113), 1.6e-5 (j114), 4.0e-5 (j115, 14.6 m), 2.0e-5 (j116), 3.2e-6 (j117); a day's max up to 1.1e-4 (j115, day 3); fraction of column max|W| up to 0.7 (j111) in the monthly mean. The cause is the one found in P5X-PL1 section 6: the 7 cells at i = 372 are wet in the raw mesh the reference model used and land in the derived mesh (rule 4), so the faces into them are set to 0 (`src/parcels/kelp/_conversion.py` `_velocity_from_raw` l. 283-293, face levels l. 200); `w_from_continuity` (`src/parcels/gpu/_wfield.py` l. 197-221) therefore lacks that east-face flux, and `surface_fix` (l. 249-284) removes only the part linear in depth (corr = (H-d)/H * w[0]). The file W, which the notebook corrects, includes the real flux. The GPU kernel (`cuda/_nemo.py` `_w_record_kernel` l. 1288) is bit-identical to the CPU and has the same difference. These columns are 0.006 % of the wet columns; the reference's own wet levels there equal nlev (mbathy_raw == nlev).
3. **KELP and stock: the reference's surface correction is absent.** Differences are largest at k = 0 (0 m) and equal the notebook's term: diff - ((H - d[k])/H) * W_code[0] is <= 1.2e-10 outside the 7 columns for KELP (and <= 2.8e-11 everywhere for stock, including the 7 columns). W_code[0] is non-zero in all 121,243 columns (median 2.9e-8, max 1.7e-7 outside the 7 columns, monthly mean). Max 1.7e-7 (j290 i257) monthly; per day up to 1.1e-6 (stock, j389 i121, day 27). KELP leaves w[0] as the continuity residual (PL1 report section 5, `kelp/readers/nemo/_vertical.py` l. 118-150); stock's W is the raw file W (`parcels/convert.py` l. 321-324 flips sign only, no depth correction), whose k = 0 value is the surface term (non-zero in every column). KELP additionally has the same 7-column failure, larger (monthly 2.09e-4 at the surface, j111; daily 6.3e-4 (j111, day 3)) because its surface residual carries the missing flux with no correction.
4. KELP vs stock at the standard points agree to 3 digits (they both lack the correction); they differ only at the 7 columns.
5. In absolute terms the correction in KELP/stock is small (median 2.9e-8 m/s; 0.06 % of column max|W|, 0.2 % of column RMS) except where the surface term is comparable to W: coast-9S 3.3e-3 of max|W|, off-9S 2.9e-3 (5.9e-3 of RMS); and > 1 % of column RMS in 1,550 columns (monthly).

## Method / limits
- Scripts: `pl1b_common.py`, `pl1b_fork.py` (fork env, CPU + GPU, locks machine + gpu), `pl1b_kelp.py` and `pl1b_stock.py` (oracle env), `pl1b_stock_explore.py`, `pl1b_analysis.py`, `pl1b_plots.py`. Data: `acc_{forkcpu,forkgpu,kelp,stock}.npz`, `pl1b_mesh.npz`, `pl1b_numbers.json`, `pl1b_tables.md`, `forkcpu_vs_gpu.json`, `kelp_check.json`, `stock_info.json`.
- Fork code run from the worktree checkout `/home/danliba/parcels-gpu/.claude/worktrees/agent-a012dbd7208a9fea0` (the wrapper uses the current git root; my commit differs from main only in `orchestra/` files by the log, not compared); oracle env from the main checkout.
- "Round-off" is not defined by a contract tolerance here: values <= 2e-10 m/s (relative to column RMS <= 1e-5, 8 columns above it, 7 of them the rule-4 columns) are called round-off.
- Fractions: max|diff| over the reference's max|W| of the column (and RMS over RMS) of the monthly-mean profile; daily fractions use that day's reference.
- The reference's file-level `depthw` differs from the mesh `zw[:50]` by up to 1.06 m (not used: levels are matched by index k, depth by the mesh).
