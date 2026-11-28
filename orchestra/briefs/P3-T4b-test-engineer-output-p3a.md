# P3-T4b — test-engineer — output suite (G3.2a, G3.2b) and the P3a test files, no freeze

Goal: write, per MERGE_SPEC v1.44's table (each file tests exactly the rows and tolerance entry it names):
- output suite: tests/contract/output/test_g32a_schema.py, test_g32a_stock_reader.py, test_g32a_rows.py,
  test_g32b_edge_counts.py, test_g32b_multistep_counts.py, test_g32b_analytic.py, test_g32b_nonfinite.py; the F-O
  one-token script copy tests/contract/output/scripts/p3_parcels_schema_kelp.py (v1.29 D2 rule: only
  `AdvectionRK4_3D` -> `AdvectionRK4_3D_KELP`, from oracle/p3_parcels_schema.py); G3.2a reuses
  tests/contract/kelpstep/scripts/golden_parcels_kelp.py (read only).
- P3a files: tests/contract/conversion/test_g11b_tsw_frame.py, tests/contract/kelpstep/test_g21a_math_mode.py,
  test_g21a_forcing_setup.py, test_g22a_step_pins.py, test_g23a_kernel_plugin.py.
- Expected ids: tests/contract/expected_ids/output.json; add the P3a ids to conversion.json and kelpstep.json (via
  `orchestra/bin/run python tests/check.py freeze-ids <suite>`).
- Stub-failure record: `check.py stub-failures output`, `... kelpstep`, `... conversion` (classes stub / assert /
  code / other; none "other"; P3a tests that already pass on Phase 2 code are listed with the reason, as P2-T3 did).
- test_g32b_analytic.py: write it from SC4 / SC5 / F-A AS AMENDED by D-078 (P3-T1f, option (2): fac in SC5, lon_m,
  K = 6 layout, float64 stock run). Fixture ~/data/golden/p3/analytic_sphere does not exist yet (rebuilt in parallel
  by the oracle-keeper, P3-T3d): the test must SKIP cleanly when it is missing (p2lib.need pattern) and check the
  PROVENANCE script sha256 rule of v1.43 when present.
DO NOT re-freeze tests/MANIFEST.sha256 (P3-T4c freezes everything after F-A exists).
Files to read: orchestra/briefs/_common.md; MERGE_SPEC.md v1.37 (:1586-1628), v1.38-v1.44 (:1629-1880; O1-O14,
SC1-SC7, AU1-AU8, v1.42 io interfaces part B, v1.43 fixtures, v1.44 table), v1.35 R31, v1.29 D2 (grep "| D2 |"),
v1.12 status mapping (grep "### v1.12"); gates.yaml P3 G3.2a/G3.2b and P3a (:540-700); tolerances.yaml P3.G3.2a,
P3.G3.2b, P3a (:1506-2000); DECISIONS D-076, D-077, D-078, D-079 (if present); src/parcels/kelp/io/interfaces.py,
src/parcels/kelp/run/interfaces.py, src/parcels/gpu/step/interfaces.py; tests/contract/conftest.py, p2lib.py,
kelpstep/test_g21_trajectory.py, test_g22_status.py, test_g23_user_script.py (patterns); oracle/p3_parcels_schema.py;
~/data/golden/p3/parcels_schema/PROVENANCE.json, p3/kelp_multistep/PROVENANCE.json, p2/kelp_edge/PROVENANCE.json.
Files you may write: tests/contract/output/** (incl. a helper tests/contract/output/_out.py), the five P3a test
files named above, tests/contract/expected_ids/{output,conversion,kelpstep}.json, ~/.orchestra-results/.
Do NOT edit conftest.py, p0lib/p1lib/p2lib.py, check.py, tests/contract/runloop/** (P3-T4a); a needed conftest
change: stop and report.
Contract sections: v1.39 O1-O14, v1.40 SC1-SC7 (SC4/SC5 as amended, D-078), v1.41 AU1-AU8, v1.35 R31, v1.44.
Tests that must pass: none yet (stubs), except P3a ones legitimately met by merged code (explain each). Each test
must be able to pass on a correct implementation; ambiguities are questions in the report.
Heavy runs only through check.py (exclusive machine lock; wait on it, never bypass); never start check.py from a test
(MP3); the stock reader check uses run-oracle subprocesses (O10). WSL RAM ~7.9 GB.
Attempt budget: 4 stub-failure runs with distinct "other" failures, then stop and report.
Dependencies: commit 11d2110f; P3-T1f contract text (D-078) in the working tree.
Out of scope: runloop suite, freezing, src/, fixtures, contract changes.
Report: final message (conductor saves orchestra/reports/P3-T4b-test-engineer.md): files and ids per row, stub-failure
record per suite, expected ids counts, open questions.
Git: do not commit. No Co-Authored-By trailers (CLAUDE.md). Literal absolute paths in Bash commands.
