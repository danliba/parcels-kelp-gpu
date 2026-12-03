# P5-T4c — test-engineer (sonnet, medium) — P5a files in kelpstep / output / runloop; `--order reversed` scratch only

**Status: READY once P5-T1g is committed.**
- Work in the main checkout. Do not commit. Do NOT freeze (P5-T4d freezes once).
- P5-T4a runs in parallel in tests/contract/stream/. Do not touch it.

**Goal (MERGE_SPEC v1.78 test map; D-165; D-167 (2); part 3 of 3).**
1. Kelpstep: tests/contract/kelpstep/test_g21c_backend_identity.py and test_g21c_backend_scan.py (GB4, GB6 (2);
   P5a.G2.1c; W10, F-C ~/data/golden/p4/cpu_ref/).
2. Output: tests/contract/output/test_g32d_stock_row_groups.py (AC5; P5a.G3.2d; synthetic set).
3. Runloop: tests/contract/runloop/test_g33b_forcing_identity.py (AC12; P5a.G3.3b; W10 scratch copies). Include the
   D-165 case: if the saved and resuming forcing lists differ in length, a ValueError naming `forcing` with both
   lengths in the message, raised before the per-file comparison. Also: ForcingFileId.path is excluded from the
   comparison (size + whole-file sha256 per file, in order).
4. tests/check.py, D-167 (2): `--order reversed` is accepted in scratch mode only, as AC4 says. Outside scratch it is
   refused with a clear error and exit code ≠ 0.
   - Keep every other behaviour and key.
   - Show evidence in two scratch runs: one refused, one accepted.
   - Add no new test id unless an existing G0.1d file is the contract's place for it; if unsure, report instead.
5. Expected ids via `check.py freeze-ids` for kelpstep, output, runloop (only additions expected), and for harness if
   you added a harness id.
6. Stub failures (AC6): `check.py stub-failures` for kelpstep, output, runloop. Every new test must FAIL or SKIP on
   main's stubs, with no "other" category.
7. Run the harness suite once (light; check.py changed).

Tolerances: tolerances.yaml P5a.G2.1c / G3.2d / G3.3b, used exactly.

**Machine (D-107, D-117).**
- kelpstep is heavy (~8-9 GB peak): only through check.py, or single files under
  `systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python -m pytest -q -p no:cacheprovider <file>`.
  One heavy run at a time; P5-T4a's GPU runs share the machine lock.
- While a heavy run waits for the machine lock, start no new light runs. Do not run `check.py gates`.
- Never kill processes. Wait on PIDs or bracket patterns (`pgrep -f "[c]heck.py"`), and end every wait loop when done.
- Scratch in /home/danliba/oracle-scratch/p5t4c/.

**Files to read.**
- DECISIONS D-162 .. D-168; orchestra/reports/P5-T1e-architect.md, P5-T1f-architect.md, P5-T3-test-engineer.md.
- MERGE_SPEC v1.34 (CK9 / CK11 extensions), v1.75 (GB4, GB6), v1.77 (AC4, AC5, AC6, AC12), v1.78.
- gates.yaml P5a G2.1c / G3.2d / G3.3b; tolerances.yaml P5a.*.
- tests/check.py.
- Public interfaces: src/parcels/gpu/backend/interfaces.py, src/parcels/gpu/stream/interfaces.py and the kelp io
  interfaces the test map names.
- Existing tests in kelpstep/, output/, runloop/ (helpers to reuse; do not edit frozen files).

**Files you may write.**
- The four new test files above, plus new helpers next to them.
- tests/check.py.
- tests/contract/expected_ids/{kelpstep,output,runloop,harness}.json.
- Scratch outside the repo.

**Tests that must pass.** Stub-failure evidence for the three suites; harness suite green.
**Attempt budget.** 5 failing runs per signature.
**Dependencies.** main at the P5-T1g commit.
**Out of scope.** The stream suite, src/, contracts, freezing.

**Report.** Final message (ORCHESTRA section 8), handed back once, saved as
orchestra/reports/P5-T4c-test-engineer.md. Include:
- new files and test ids;
- the check.py diff summary;
- the stub-failure tables;
- results files;
- contract questions.
