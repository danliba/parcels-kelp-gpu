# P6-O3 — oracle-keeper: rebuild F-T to the approved water-only rule (MERGE_SPEC v1.96 VG1a; staging, NOT golden)

Read orchestra/briefs/_phase6.md first (shared rules, guard rule, its edit exception and the READ exception of D-273).
EVERY Python command goes through orchestra/bin/run or orchestra/bin/run-oracle: never plain python3, never `sed -i`.

## Goal
The human made the temperature rule a hard requirement (D-273 M4): sampled temperature uses only water cells; a land or
fill value never enters; below the deepest water level the deepest water level's value is used; no water cell at all is
a counted failure state (NaN constant), never a land value. The contract now says this in TS2 / TS4 with the KELP
differences KD1-KD5, and VG1a specifies the rebuilt fixture. Build F-T exactly as VG1a says, into a NEW staging folder
`~/data/staging/p6/temperature_r2/` (leave the old `temperature/` as it is; nothing is deleted). In short (VG1a is
binding, this is a reading aid):
- Base as P6-O2: KELP's `sample_field_nemo_cgrid` via orchestra/bin/run-oracle (stock KELP, never the fork), W10 votemper
  records 0 and 10, seed 20131001; the P6-O2 groups kept.
- Edge / node points: z limited by the shallowest floor of the elements sharing the edge / node (and below their min
  zw[nlev]) — the P6-O2 flaw (7 KD3 points from edge / node depths) must not recur.
- Per point: the class by the element KELP's search actually finds (W with a below_H flag, KD1-KD5, O), t_kelp and
  t_contract (the contract's value from an independent expression: read_tsw-style array at [nlev_e − 1 clip, j_e, i_e],
  the NaN constant for no water cell; NOT the fork).
- New group `coastal_bottom` (≥ 2,000 points; sub-groups cb_floor_full, cb_thick, cb_H, cb_iface, cb_edge, cb_node,
  cb_rule4; class minimums KD1 ≥ 100, KD2 ≥ 100, KD4 ≥ 100, KD5 ≥ 1, W ≥ 500 — report a shortfall, never fake a case),
  also written as a release table for the run-level test test_g62_no_land_value_run (format: what VG1a says; if it says
  nothing, an .npz with lon, lat, z, class, sub-group, record and a README line in PROVENANCE).
- The eight self-checks VG1a names (class_recorded, kelp_equals_independent_index_expression, contract_value_rule,
  water_values_finite, no_land_value, kelp_differences_recorded, edge_node_depth_rule, rerun_bitwise). "Land value" is
  defined in TS2.
- PROVENANCE.json + PROVENANCE.md: KELP commit, input sha256, seed, point counts per group / class, the contract version
  (v1.96), and the differences from the P6-O2 build.

## Files to read
MERGE_SPEC.md Phase 6 part (by offset from ~l. 5195): TS1-TS6, KD1-KD5, VG1, VG1a, the test map rows G6.1 / G6.2;
tolerances.yaml P6 temperature_* and no_land_value_run (read with Read / grep / sed -n); orchestra/reports/P6-A1-architect.md
(the 68-point analysis) and P6-O2-oracle-keeper.md; oracle/p6/p6_fixture_temperature.py (the P6-O2 generator: copy into a
new file, do not edit it); ~/data/staging/p6/temperature/PROVENANCE.json.

## Files you may write
oracle/p6/ (new scripts only), ~/data/staging/p6/temperature_r2/. Nothing else.

## Tests / budget / dependencies
No tests; every self-check must PASS (a failing one: stop and report, with the failing points classified) · 3 build runs ·
main 2b6f8e16 + the uncommitted v1.96 contract in the main checkout (read it there). CPU only: do not use the GPU (a runloop
suite is running; respect the machine lock if your run is heavy: python3 -I orchestra/bin/lock.py ...).

## Out of scope
F-OFF (next task); golden writes; manifests; freezing; tests; changing committed scripts.

## Report path
Final message; conductor saves orchestra/reports/P6-O3-oracle-keeper.md: files, sizes, sha256, run time, peak RSS, counts per
group / class, each self-check (expected, measured, PASS / FAIL), shortfalls, contract gaps, guard exceptions used.
