# P6-A1 — architect: analysis only — F-T self-checks vs TS2 (no edits)

Read orchestra/briefs/_phase6.md first (shared rules, guard rule incl. its one exception).

## Goal
P6-O2 built the F-T staging fixture (~/data/staging/p6/temperature/) with KELP's own sampling (stock KELP via
run-oracle) and four of its self-checks FAILED (PROVENANCE.json "self_checks"):
- wet_points_found_in_wet_element_k_lt_nlev: n_wet 10000, n_k_ge_nlev 68 (KELP's level index k >= nlev_e at 68 wet points);
- values_finite_where_wet: 136 non-finite values (68 points × 2 records);
- wet_k_rule_equals_contract_clip_nlev: KELP's k = clip(searchsorted − 1, 0, K − 1) differs from TS2's
  clip(…, 0, nlev_e − 1) at 68 points;
- land_handling_recorded: dry 60 (2 finite), outside 20 (n_ok 0), below_floor 40 (n_nan 5 per record, 70 finite values).
Explain, from the contract text and the fixture script (no running), what these mean: which points they are (e.g. z
inside a partial bottom cell or below the true floor H_e), whether KELP returns NaN there because it reads a land level,
and whether TS2 / TS4 (DRAFT r2) as written agree or disagree with KELP. Then draft OPTIONS for the human (max 3, with a
recommendation and consequences, incl. what changes in TS2 / TS4, in G6.1, and in the fixture), e.g. (a) TS2 follows
KELP exactly incl. NaN -> TS4's NaN rule; (b) TS2 clips to nlev_e − 1 (differs from KELP at these points; G6.1 compares
only where they agree and the rest to an independent expression); (c) other. Also say whether the land_handling check's
"expected" text in the fixture is wrong rather than the data (e.g. outside points n_ok 0).
Do NOT edit MERGE_SPEC, gates, tolerances or anything else: this is r2's item and r2 is the last draft (D-267); the human
decides at CP2.

## Files to read
~/data/staging/p6/temperature/PROVENANCE.json (read-only); oracle/p6/p6_fixture_temperature.py; MERGE_SPEC.md Phase 6
part (~l. 5178+: TS1-TS6, VG1, OPEN-P6-7, OPEN-P6-8, BS9); v1.5 W6 (H_e) and the zps / partial-cell rows as needed;
the KELP sampling function the script calls (path given in the script; read only; E = .pixi/envs/oracle site-packages).

## Files you may write
None (report only).

## Tests / budget / dependencies
None · 1 · main 9cc4986d.

## Out of scope
Any file edit; deciding; tolerances.

## Report path
Final message; conductor saves orchestra/reports/P6-A1-architect.md.
