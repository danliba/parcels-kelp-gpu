# P6-O1 — oracle-keeper: staging fixtures F-SUN and F-KZ (CP2 preparation; NOT golden, NOT frozen)

Read orchestra/briefs/_phase6.md first (shared rules, guard rule incl. its one exception).

## Goal
Build two Phase 6 fixtures against MERGE_SPEC "Contract v1 (Phase 6 rows) — DRAFT r2" (final OK pending, D-272), into a
STAGING folder. Do NOT write ~/data/golden/ or tests/golden/MANIFEST.sha256 and do NOT run any verify_manifests freeze:
the human approves and freezes at CP2 (D-272). Generator scripts go to oracle/p6/ (committed by the conductor).
- **F-SUN** `~/data/staging/p6/sun/`: independent reference sunrise / sunset times (UTC, s since the clock origin
  as SN rows define, and as ISO strings) for the points and dates the contract's G6.3 entry names (tolerances.yaml P6
  sun_times: 5 points × 12 dates; take the points / dates from the contract or tolerances text; if they are not named,
  choose 5 Peru-box points spread in latitude (incl. near 0 S and near 30 S) and the 12 mid-month dates of 2013, and
  record that choice). The reference is the **Meeus-based NOAA Solar Calculator** algorithm (OPEN-P6-3 (a)),
  implemented from its published equations in oracle/p6/sun_reference.py, independently of the fork's NOAA / Spencer
  form (SN1). Same sun-altitude convention for sunrise / sunset as SN1 states (e.g. −0.833°); record it. Self-checks:
  equinox day length near 12 h at the equator; solstice day lengths at 30 S within known values; sunrise < noon <
  sunset; a sanity comparison with one external published table value if you know one (cite it).
- **F-KZ** `~/data/staging/p6/kz/`: synthetic Kz NetCDF files (KZ1-KZ9, VG4) on the Peru mesh columns used by the
  contract (the derived mesh: see oracle/fixw_mesh.py / earlier oracle scripts for its path; W points as KZ4 defines):
  (1) constant, (2) linear in depth, (3) a strong-curvature profile that makes RW4's sub-step count n > 1 somewhere; each
  file with `_FillValue` at land points and below the floor, and some negative values mid-column (D-267 (c)); variable
  and dimension names in the NEMO gridKZ style (votkeavt on depthw, with nav_lon / nav_lat) unless the contract names
  others; at least two daily records (time interpolation). Write the analytic profile parameters as attributes. Also
  write the expected CLEANED arrays (KZ3: fill / NaN -> 0 counted as land, negative -> 0, rest bitwise) as .npy, made by
  a separate code path in your script (not the fork). Self-checks: fill count, negative count, cleaned == expected.
All values are test inputs, not biology parameters (no contract numbers implied).

## Files to read
orchestra/contracts/MERGE_SPEC.md Phase 6 part only (from "## Contract v1 (Phase 6 rows) — DRAFT r2", ~l. 5178: rows
SN1-SN5, KZ1-KZ9, RW3-RW6, VG3, VG4); orchestra/contracts/tolerances.yaml group P6 (sun_times, kz_*, rw_* entries; at the
end of the file); oracle/README.md; oracle/fixw_mesh.py (mesh paths); ~/data/derived/ (read only).

## Files you may write
oracle/p6/ (new scripts), ~/data/staging/p6/sun/, ~/data/staging/p6/kz/ (new). Nothing else.

## Tests that must pass
None (no tests exist yet). Your self-checks must PASS; a failing self-check: stop and report.

## Attempt budget
3 runs per script. Python through orchestra/bin/run (fork env has numpy / netCDF4 / xarray; no fork import needed) or
orchestra/bin/run-oracle; never python or pixi directly. No GPU.

## Dependencies
main 09df13ab (contract DRAFT r2).

## Out of scope
F-T and F-OFF (P6-O2); golden writes; manifests; freezing; any biology parameter value; tests.

## Report path
Final message; conductor saves orchestra/reports/P6-O1-oracle-keeper.md. Per fixture: files, sizes, sha256, each
self-check (expected, measured, PASS / FAIL), the choices you made (points, dates, profiles) and where the contract left
them open; guard-rule exception uses.
