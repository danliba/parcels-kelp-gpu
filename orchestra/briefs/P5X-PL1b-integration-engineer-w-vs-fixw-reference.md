# P5X-PL1b — integration-engineer: does each code use the notebook's corrected W? (PL-1 re-scoped, D-247)

Analysis only. October 2013, Peru box, native C-grid, W at the w-points of T cells; no regridding.
**Send the figures as soon as they are ready:** finish them first, then the report.

## Reference
The corrected W from the human's Fix_W notebook. On disk this is the golden month file
`/home/danliba/data/golden/p1/fixw/W_2013-10fc_peru.nc`. It was made by `oracle/fixture_fixw_month.py` with the
notebook's expressions (cells 4-19); record 0 is bit-identical to `fixw_20131001_peru.nc`. See `PROVENANCE_month.json`
/ `.md`.
- Read only. Note its variable name, sign convention, dtype and grid. Map it to the same (k, j, i) w-points as the
  codes; say exactly how, and say if any index shift or crop is needed.
- Do not explain or judge the notebook's method.

## Compare each code's W against the reference
Compare each code's W **as that code computes or holds it**:
1. **Our fork, corrected W (w_source = continuity, w_surface = fixw), CPU and GPU separately.**
   - CPU: the record W built by the run path (`src/parcels/kelp/run/_run.py` `_build_record` l. 509-525 →
     `_wfield.py` `w_at_seam`).
   - GPU: the W the device path actually holds. Use `src/parcels/gpu/cuda/_devrun.py` `load_record` l. 210-271 →
     `cuda/_nemo.py` `_w_record_kernel` l. 1288-1305, and copy the device array back to the host. See
     `tests/contract/gpu/test_g41_record_upload.py` for how the tests do this.
   - Also report CPU vs GPU (max |diff|, number of differing values).
2. **KELP's W, as KELP computes it** (oracle env, KELP's own reader). This is K from P5X-PL1; the 31 daily files
   `K_dayNN.npy` in `/home/danliba/bench-runs/p5x-pl1-evidence/` can be reused if you confirm they are KELP's output
   for the same records.
3. **Stock Parcels' W, as it reads and holds it** (oracle env). Use the field data in stock Parcels' FieldSet as built
   by the case 2 / case 1 drivers (`bench/case2.py` l. 726-770 and its `_fieldset` for stock; oracle
   `parcels/convert.py` l. 321-324 and 393). Take the array stock holds, before any interpolation. State its sign and
   units, and convert only the sign or units to compare.

All values in m/s. State the sign convention you compare in.

## Where and what
- **Points:** the same 12 columns as P5X-PL1: the 10 standard points plus the 2 rule-4 columns, listed in
  `pl1_where.json`.
- **Section:** the same section (j = 232, i = 193..287).
- **Statistics:** for each code against the reference, give the max |diff| and the RMS diff over wet levels, in m/s
  and as a fraction of the reference W (the column RMS and max |W|). Give them
  - per profile, for the October monthly mean;
  - as the day-by-day range (min / median / max of the per-day max |diff|);
  - over the whole box (median and max over wet columns, plus the max over all days).
- **Profile figures:** each code's W plotted over the reference, one panel per point, depth downward. Use the full
  depth and a top-200 m version.
- **Section figure:** the reference plus each code's W, and each code minus the reference, with shared colour scales.
- **Map:** the box-wide max |diff| per column for each code.
- **Rule:** if any code differs from the reference beyond round-off, say where (columns, levels, days) and why,
  from that code's source, with file and line.

## Files to read
- `/home/danliba/bench-runs/p5x-pl1-evidence/`: `PL1-report.md`, `pl1_where.json`, scripts `pl1_fork.py`,
  `pl1_kelp.py`, `pl1_plots.py`. Reuse them.
- `src/parcels/gpu/_wfield.py` l. 197-284 and 407-447.
- `src/parcels/kelp/run/_run.py` l. 509-525.
- `src/parcels/gpu/cuda/_devrun.py` l. 210-271.
- `src/parcels/gpu/cuda/_nemo.py` l. 1084-1305.
- `tests/contract/gpu/test_g41_record_upload.py`.
- `bench/case2.py` (stock fieldset).
- `oracle/fixture_fixw_month.py`.
- The golden `PROVENANCE_month.json`.
- The KELP and stock packages in `.pixi/envs/oracle`.

## Files you may write
Only `/home/danliba/bench-runs/p5x-pl1b-evidence/`: scripts, `.npz`, JSON, PNG and `PL1b-report.md`. Nothing in the
repository. No code, test, contract, benchmark or README change.

## How to run
- Run Python as `orchestra/bin/run python <script>` (fork) or `orchestra/bin/run-oracle python <script>` (KELP, stock).
  Run from `/home/danliba/parcels-gpu`.
- Every script run that reads the forcing or the golden file takes the machine lock exclusive:
  `orchestra/bin/lock.py machine --exclusive -- orchestra/bin/run python <script> ...`.
- The GPU part additionally takes the GPU lock:
  `orchestra/bin/lock.py machine --exclusive -- orchestra/bin/lock.py gpu -- orchestra/bin/run python <script> ...`.
- One simple command per Bash call (no pipes, heredocs, `cd`, `&&` or redirection). Use the Write tool for files.
- Peak memory under 4 GB; the golden file is 3.6 GB, so read it record by record.

## Attempt budget
5 failing runs with the same error, then diagnose and stop. Wall time ≤ 2 h.

## Out of scope
- WY GPU (comparison).
- Any proposal for changes.
- Explaining the notebook's method.
- Correlation statistics.

## Report
- First, as soon as the figures exist, list their paths in `PL1b-report.md`.
- Final message: the ORCHESTRA section 8 report, with the per-code tables, the figure paths and any where/why. The
  conductor saves it as `orchestra/reports/P5X-PL1b-integration-engineer.md`.

## Addendum 1 (D-248)
Units: give all W values, differences and residuals in m/s only (tables and figures); no m/day and no percentages (fractions of W are allowed as plain ratios only if the human asked for them: "as a fraction of W" = ratio, not percent).
