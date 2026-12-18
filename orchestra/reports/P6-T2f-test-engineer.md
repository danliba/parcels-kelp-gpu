# P6-T2f test-engineer report: draft tests aligned to MERGE_SPEC v1.98 (NOT frozen)
Brief: briefs/P6-T2f-test-engineer-cp2-alignment.md · Saved by the conductor (condensed from the agent's final message).

## Stub-failure runs (main a2ba8e59 + this diff)
| suite | tests | stub | assert | code | skipped | other | passed |
|---|---|---|---|---|---|---|---|
| bio | 219 | 182 | 18 | 19 | 0 | 0 | 0 |
| biogpu | 55 | 39 | 11 | 0 | 4 | 0 | 1 |
- Results files: bio/0000000045, biogpu/0000000046.
- The 4 skips are the G6.7 tests that need F-PROTO.
- The 1 pass is the fixture-only test test_g610_biology_off.py::test_foff_holds_the_extended_starting_set. It needs no
  implementation.
- The 19 "code" failures are the pre-existing ValueError "unknown key 'biology'" in kelp/run/_run.py.
- Two runs each gave the same counts.
- The new G6.10 helpers were run directly on F-OFF r2 (no rerun):
  - foff_problems and release_layout_problems: empty;
  - ring at A / B / C: 100 group-4 starts ALIVE, 3 S7, 0 BEACHED, 0 DEAD, 70 group-2 OUTSIDE, 2 OUT_OF_BOUNDS;
  - the F1 comparators passed on the planted cases.

## Changes (row ids)
- **_bglib.py:**
  - VG5a (c)(d)(f): layout and keys; find_in_ring by find_elements; release_layout_problems; ring_report; 708 = ring −
    S7.
  - VG5a (b) F1: builds excluded (DIAGNOSTIC_MEMBERS); builds_problems; launch_problems (`_w_record_kernel` equal or 1
    apart, others exact); f1_rule_problems on planted cases.
  - VG7 G-2: permute_checkpoint, resume_segment.
- **test_g610_biology_off.py:** rewritten for VG5a (a)-(f).
- **test_g67_restart.py (G-2):** the permuted rerun is a permuted copy of B_ckpt.npz, resumed in a new process.
- **test_g67_prototype_replay.py (G-3):** capture via device_step with BiologyLaunch(capture=...).
- **_biolib.py RW6:** one reading, identity in range.
- **test_g64_random_walk.py:**
  - new test_rw6_in_range_z_is_returned_bitwise_unchanged;
  - new test_rw4_substeps_equal_the_literal_float64_scalar_reading.
- **test_g64_kz_file.py:**
  - new test_kz3_the_three_counts_are_disjoint;
  - new test_kz2_fkz_fixture_facts;
  - off-grid z added to the all-fill column test.
- **test_g63_sun.py:** new test_sn1_fsun_points_and_dates_are_the_contract_ones.
- **test_g61_temperature.py, test_g62_no_land_value_run.py:** TS4 readings (i) and (ii).
- **test_g66_output.py:** new test_if4_interface_constants_state_bio_temperature_as_float32. It fails by assert until the
  IF4 follow-up in src.
- **tests/contract/bio/scripts/g64b_sweep.py (new):** the G6.4b driver, outside pytest. It reads S1-S6 from
  tolerances.yaml, never asserts, and writes only to --out / --json.
- No spline test; BC1_KEYS 31.

## G6.4b driver (after B4)
`orchestra/bin/run python tests/contract/bio/scripts/g64b_sweep.py --out <report.md> --json <results.json>`
- Smoke subset: `--settings S4 --profiles linear --columns shelf --n 20000`.
- Full sweep: 54 cases, untimed, probably hours.

## Fixture root
Left on staging. The brief's condition, "PROVENANCE.json in all four golden folders", is not met: sun/ and kz/ never had
a PROVENANCE.json (P6-O1 wrote SELFCHECK.txt + summary.json / sun_reference.json). The switch is one line
(_biolib.P6_FIXTURE_ROOT; _bglib follows it). It is done at the freeze step.

## Questions (to the human, D-285 rule)
1. ring_count_method in VG5a (f): per build or top level? The fixture has it at the top level; the helper reads both.
2. G6.4b driver path: v1.98 names none; the agent chose tests/contract/bio/scripts/g64b_sweep.py.
3. IF5 (5): the tests call sun_table with 4 arguments; they need adapting when B3 settles the form.
4. VG5a (d) "≥ 1 OUTSIDE per open edge where F-E has a case": read as S, N and W each ≥ 1 (the fixture's
   n_outside_by_edge).
5. n_outside_fe == sum(n_outside_by_edge) + n_out_of_bounds (70 = 68 + 2) is a reading of PROVENANCE, not contract text.
6. run_child.py keeps an unused --release-permutation option.

## Process
- No guard refusals.
- One `orchestra/bin/run python -c` for direct helper checks.
- Two empty heredoc commands that did nothing.
- Empty scratch files in the scratchpad.

## Conductor checks
- The diff touches only tests/contract/bio and biogpu (11 files + the new driver).
- The driver writes only its --out / --json paths.
- Subprocesses go through orchestra/bin/run.

Cost: 220,849 tokens, 96 tool uses, 861.8 s (agent usage).
