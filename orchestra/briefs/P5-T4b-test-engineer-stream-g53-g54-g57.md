# P5-T4b — test-engineer (sonnet, medium) — stream suite part 2: G5.3, G5.4, G5.7

**Status: READY once P5-T4a's files are committed (the conductor says so in the spawn prompt).**
- Work in the main checkout. Do not commit. Do NOT freeze (P5-T4d freezes once).
- Reuse P5-T4a's tests/contract/stream/conftest.py and helpers. Change them only if a new file needs it, and say so
  in your report.

**Goal (MERGE_SPEC v1.78 test map; part 2 of 3).** Each file covers the rows, tolerance entry and inputs of its
test-map row:
1. test_g53_async_output.py (AO1, AO3-AO5, AO8).
2. test_g53_stock_readable.py (AO7). The stock reader runs in an `orchestra/bin/run-oracle` subprocess.
3. test_g53_writer_error.py (AO2, AO6).
4. test_g54_looped_run.py (SK3-SK7, FW6; AC7 (2) reported only).
5. test_g57_boundary_parity.py (BC4, BC9, BC11).
   - While ~/data/golden/p5/cpu_boundary/ (F-B) is absent, every test in it SKIPs with a reason naming F-B and that
     path. Once F-B is present it runs in full, with no edit of the file needed (D-163; v1.78 BUILD split P5-T4).
   - It must not import bench/release_case2.py at collection; that file does not exist yet.
6. Extend tests/contract/expected_ids/stream.json (`check.py freeze-ids stream`); only additions expected.
7. Stub failures (AC6): `orchestra/bin/run python tests/check.py stub-failures stream`. Every test must FAIL or SKIP
   on main's stubs, with no "other" category. G5.7's skips are expected.

Tolerances: tolerances.yaml P5.G5.3.*, P5.G5.4.*, P5.G5.7.*, used exactly.

**Machine.** Same rules as P5-T4a's brief, section "Machine" (orchestra/briefs/P5-T4a-test-engineer-stream-g51-p5a.md),
with scratch in /home/danliba/oracle-scratch/p5t4b/. G5.4's SK7 child (~220,000 particles, 32 days) is long: run it as
a single file at most twice.

**Files to read.**
- This brief and P5-T4a's; orchestra/reports/P5-T4a-test-engineer.md; DECISIONS D-162 .. D-168.
- MERGE_SPEC v1.68 (BC2-BC5, BC9, BC11), v1.69 FW6, v1.72 (AO1-AO8), v1.73 (SK1-SK9), v1.77 (AC5, AC7), v1.78.
- gates.yaml P5 G5.3, G5.4, G5.7; tolerances.yaml P5.G5.3 / G5.4 / G5.7.
- src/parcels/gpu/stream/interfaces.py and the other public interfaces only.
- tests/contract/output/ (G3.2 stock-reader tests, for reuse).

**Files you may write.**
- tests/contract/stream/** (the 5 new files; helpers; conftest only if needed).
- tests/contract/expected_ids/stream.json.
- Scratch outside the repo.

**Tests that must pass.** Stub-failure evidence for stream; harness green.
**Attempt budget.** 5 failing runs per signature.
**Dependencies.** P5-T4a committed.
**Out of scope.** src/, bench/, contracts, check.py (report needs).

**Report.** As in P5-T4a's brief, saved as orchestra/reports/P5-T4b-test-engineer.md.
