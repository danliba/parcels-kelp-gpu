# P6-T1d / P6-T1d2 D-273 targeted corrections (MERGE_SPEC v1.96) — architect (opus)
Briefs: briefs/P6-T1d-architect-cp1-final-corrections.md, briefs/P6-T1d2-architect-finish.md · Main checkout · Commit: conductor, after the runloop suite

## Result
DONE. P6-T1d stopped at its 120-turn limit with no report, after finishing the contract part. P6-T1d2 then changed the
two biology stubs and found nothing else missing in the coverage table. This is the same targeted correction (D-273),
not r3. No tolerance number, gate, kind, suite or gpu flag changed. OPEN-P6-7 is unchanged and OPEN-P6-17 stays parked.

## Files
P6-T1d: MERGE_SPEC.md (change log l. 1330-1346, Phase 6 part), gates.yaml and tolerances.yaml (P6 header comments,
group P6, bio / biogpu suite notes, change logs), src/parcels/kelp/run/interfaces.py (docstrings, M6).
P6-T1d2: src/parcels/gpu/bio/interfaces.py, src/parcels/gpu/cuda/bio/interfaces.py.

## Per D-273 item (v1.96 table, MERGE_SPEC ~l. 5741)
- **M1:** headings, status lines and section marks read "approved 2026-12-17 (D-273)"; decision coverage rows M1-M7;
  OPEN-P6-21 / -22 decided; OPEN-P6-17 parked.
- **M2 (T1'):** rows BS3, BS8 (4), BS10 (139 B ≤ 140, B2 unchanged), BS11 (NaN bits), MB3 (the one FK9 exception
  cvt.rn.f32.f64), TS5 (no second kernel), BO1, BO2, BO8, IF3 (16 bound names), IF4 (follow-up noted). Stubs:
  - bio_temperature is float32 only; the allocators refuse np.float64 with ValueError;
  - BiologyConstants.temperature_way and sample_temperature_output removed.
- **M3:** BS10 says host staging is 120 B per slot, recorded separately and not counted against the 150 B cap.
  Also VG8 and OPEN-P6-22. No B2 or AO3 change.
- **M4:** TS2 (the water-only rule binds any stencil; today's stencil is one cell; clip to nlev_e − 1), TS4 (no water
  cell is a failure state: NaN constant 0x7FF8000000000000 / float32 0x7FC00000, no read; counted as
  kelp_biology_counts().n_nan_t_steps, an INFO line "KELP biology: bio_nan_t_steps=<n>" and the G6.8 report), new
  KD1-KD5, MB3, VG1, new VG1a, test map. Tolerances: temperature_rule split (i) / (ii), temperature_land, and two new
  entries temperature_no_land_value and no_land_value_run (both abs 0, rel 0).
- **M6:** BC2: the stock path does a read-only check for a top-level `biology` key, only in a readable UTF-8 TOML file
  named by PARCELS_KELP_CONFIG; otherwise it behaves exactly as today, with no error and no log line. BS14 (7). WB1 sits
  at load_run_config next to E-W1, and its test idea now agrees. TS1 / IF5 (3): read_tsw stays pending until B1.
- **M7:** BS14 (2) names today's kernels (_kelp_step_kernel, _w_record_kernel, _soa_scatter_kernel; no hooked variant
  or biology kernel). VG5a: every occupied slot is checked; FREE slots are excluded; the starting set is specified.

## KELP differences (KD1-KD5)
| Case | Where | KELP gives | Contract gives |
|---|---|---|---|
| KD1 | z = zw[nlev_e] = H_e, full bottom cell | NaN | value at level nlev_e − 1 |
| KD2 | inside a thickened bottom cell | NaN | value at level nlev_e − 1 |
| KD3 | z > H_e and z ≥ zw[nlev_e] (direct calls only) | NaN | value at level nlev_e − 1 |
| KD4 | dry-ring element (nlev_e = 0) | the file's land NaN | failure NaN constant, no read |
| KD5 | rule-4 element | finite raw land value | failure NaN constant |

On the r2 F-T these cases covered 68 of 10^4 points, 5 below_floor points and probably 1 dry point.

## New tests
- G6.1: tests/contract/bio/test_g61_no_land_value.py::test_no_land_value_coast_bottom.
- G6.2: tests/contract/bio/test_g62_no_land_value_run.py::test_no_land_value_run_coast_bottom.
- "Land value" is defined in TS2.

## F-T rebuild (VG1a)
- **Base:** as P6-O2 (KELP unmodified, W10 votemper records 0 and 10, seed 20131001, staging).
- **Edge / node depths:** limited by the shallowest floor of the elements sharing the edge or node.
- **Per-point class:** by the element KELP's search actually finds: W (with a below_H flag), KD1-KD5, or O.
- **Recorded per point:** t_kelp and t_contract.
- **New group coastal_bottom:** at least 2,000 points in sub-groups cb_floor_full, cb_thick, cb_H, cb_iface, cb_edge,
  cb_node and cb_rule4. Class counts: KD1 ≥ 100, KD2 ≥ 100, KD4 ≥ 100, KD5 ≥ 1, W ≥ 500. A shortfall is reported,
  never faked. The group is also stored as a release table for the run-level test.
- **Eight self-checks:** class_recorded, kelp_equals_independent_index_expression, contract_value_rule,
  water_values_finite, no_land_value, kelp_differences_recorded, edge_node_depth_rule, rerun_bitwise.

## F-OFF (VG5a (c)-(e))
- **Starting set:** W10 10k (ids 0-9999); 108 F-E starts (10000-10107: S7 coastal / dry-ring, S8 rule-4 wall, S2 / S3
  edge-of-domain exits, S5, S6, S9, S10); new 50-100 coastal-arrival starts (ids from 10108).
- **Beaching:** no biology-off configuration ever sets BEACHED 2 (S11). A larva that reaches the coast stays ALIVE in
  the dry ring (S7). The default configuration is kept and no setting is changed to make particles beach.
- **Self-checks:** count of slots in the dry ring; at least one OUTSIDE per open edge; BEACHED and DEAD counts 0.
- **When:** rebuilt at the final-OK commit, before the first BUILD merge. It supersedes P6-O2b's 09df13ab build.

## CP2 questions
1. Does the human's "neighbours" wording mean to change OPEN-P6-7 (a) to a spatial interpolation? Parked in TS2.

## Follow-ups that need other write access
- IF4: OUTPUT_BIOLOGY_COLUMNS["bio_temperature"] in parcels.kelp.io.interfaces should read "float", not "double". The
  T1 / T2 comments at device BIOLOGY_SLOT_BYTES and plan_device_memory should state T1'.
- ORCHESTRA draft section: the G6.1 line "KELP's rule on F-T" is no longer exact. Reported, not edited.
- A test in progress conflicts with the T1' stub: test_g62_death.py::test_bs11_release_values_and_allocation uses
  np.float64. It should use np.float32 and add np.float64 as a refusal case.
- Proposed D-274 text (the conductor records it).

## Guard exceptions
None by P6-T1d2. P6-T1d left no report.

## Conductor checks
- import parcels: OK.
- parcels.gpu.bio.interfaces imports without numba.cuda; _CONTRACT_NAMES has 31 names.
- parcels.gpu.cuda.bio.interfaces imports without numba; 16 names.
- Diff scope: the six files only.
  - MERGE_SPEC: the change log (l. 1326) and the Phase 6 part only.
  - gates / tolerances: the P6 header comments (git labels those hunks "P5c:" but they are the P6 comment block), the
    P6 groups, the bio / biogpu suite notes and the change logs.
- ruff: not in the shared environment (`orchestra/bin/run ruff` gives "not found"); not run.
- runloop suite: running.
Cost: P6-T1d 159,854 tokens, 209 tool uses, 1,189 s (stopped at 120 turns); P6-T1d2 123,220 tokens, 64 tool uses, 234.0 s (agent usage).
