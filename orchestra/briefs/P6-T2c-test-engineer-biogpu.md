# P6-T2c — test-engineer: DRAFT biogpu tests G6.5 (non-temperature), G6.10, G6.7 — no freeze

Read orchestra/briefs/_phase6.md first (shared rules, guard rule, edit exception, READ exception of D-273 M5).
EVERY Python command goes through orchestra/bin/run: never plain python3, never `sed -i` (use Write / Edit for file edits).

## Goal
Write DRAFT contract tests for suite `biogpu` (gpu true) against the approved contract (MERGE_SPEC v1.96, uncommitted in the
main checkout, read it there), gates.yaml / tolerances.yaml P6, and the stubs (src/parcels/gpu/cuda/bio/interfaces.py,
src/parcels/gpu/bio/interfaces.py):
- G6.5: tests/contract/biogpu/test_g65_growth_lethal_bitwise.py, test_g65_migration_bitwise.py,
  test_g65_random_walk_bitwise.py, test_g65_kernel.py (bio_kernel_scan, bytes_per_slot under T1': 139 B, B2 unchanged,
  host staging recorded separately and NOT checked against the cap (D-273 M3), bio_neutral_identity). NOT
  test_g65_temperature_bitwise.py (waits for the rebuilt F-T).
- G6.10: tests/contract/biogpu/test_g610_biology_off.py (BS14, VG5a (c)-(e): every occupied slot checked, FREE slots
  excluded; launched kernels as BS14 (2) names them; against F-OFF). F-OFF will be REBUILT with an extended starting set
  (VG5a); read the fixture layout from the existing ~/data/staging/p6/biology_off/ (P6-O2 report) and VG5a, and keep the
  fixture root in ONE constant so the rebuilt folder name is a one-line change.
- G6.7: test_g67_prototype_replay.py, test_g67_restart.py as drafts that SKIP while F-PROTO does not exist (F-PROTO is
  made at BUILD task 6 after the human defines Exp A/B, OPEN-P6-17); say so in their docstrings.
CPU = GPU bitwise means abs 0 by bits, NaN by bits as MB3 states. Tolerances only through a read-only helper: import
tests/contract/bio/_biolib.py's `tolerance` (read-only use; do not edit that file — another task extends it in parallel) or
a tests/contract/biogpu/_gpulib.py of your own. Every biology number is a test input you record. Tests must skip cleanly
without a GPU, like the existing gpu suites (look at tests/contract/gpu/ for the pattern).
Then run `orchestra/bin/run python tests/check.py stub-failures` for suite biogpu: every test FAILS (stub
NotImplementedError) or SKIPS (G6.7 without F-PROTO), no collection errors. GPU use: under the gpu lock (python3 -I
orchestra/bin/lock.py gpu -- ...); a runloop suite may be running: wait for locks, kill nothing. No freeze, no manifests.

## Files to read
orchestra/reports/P6-T1d-architect.md, P6-T2a-test-engineer.md (P6-T2a2 part), P6-O2-oracle-keeper.md (F-OFF layout);
MERGE_SPEC.md Phase 6 part: MB1-MB7, BS6, BS10, BS12, BS14, DV, RW, KZ, VG5a, VG7, the test map; gates.yaml P6 + suites;
tolerances.yaml P6 (cpu_gpu_bitwise, bio_kernel_scan, bytes_per_slot, bio_neutral_identity, biology_off_identity,
prototype_*); the two stub files; tests/contract/bio/_biolib.py; tests/contract/gpu/ (style, skip pattern, kernel scans).

## Files you may write
tests/contract/biogpu/ (new). Nothing else (not tests/contract/bio/, not check.py unless needed, no manifests).

## Tests / budget / dependencies
As above · 5 stub-failure runs · main 2b6f8e16 + uncommitted v1.96 contract and stubs.

## Out of scope
test_g65_temperature_bitwise.py; bio suite files; contract / tolerance edits (report gaps); freezing; golden.

## Report path
Final message; conductor saves orchestra/reports/P6-T2c-test-engineer.md: files and test ids, rows covered, stub-failure result,
inputs, contract gaps, guard exceptions used.
