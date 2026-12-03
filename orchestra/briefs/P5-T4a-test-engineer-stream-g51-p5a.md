# P5-T4a — test-engineer (sonnet, medium) — stream suite part 1: conftest, G5.1, G4.2b / G4.3a / G4.4a

**Status: READY once P5-T1g is committed (the conductor says so in the spawn prompt).**
- Work in the main checkout, /home/danliba/parcels-gpu. Do not commit. Do NOT freeze (P5-T4d freezes once).
- P5-T4c (test-engineer) runs in parallel in kelpstep/, output/, runloop/ and tests/check.py. Do not touch those.

**Goal (MERGE_SPEC v1.78 test map and BUILD split P5-T4; part 1 of 3).**
1. **tests/contract/stream/conftest.py** (gates.yaml suites.stream note; v1.53 CX4 / CX5 / CX6 as the gpu suite's
   conftest does). It holds:
   - the collection FAIL unless ORCHESTRA_GPU_LOCK=held;
   - the HD3 warning filter and the per-session NUMBA_CACHE_DIR, as tests/contract/gpu/conftest.py has them;
   - GS2-style child processes for anything run in its own context.
   Reuse helpers from tests/contract/gpu/ by import; do not edit them.
2. **The G5.1 files.** Each covers the rows, tolerance entry and inputs of its test-map row:
   - test_g51_ring_loads.py (RW1, RW4, FW3, FW5). Reads F-W's recorded orders from ~/data/golden/p5/cpu_wrap/
     (records_order.json): RW1 = [11, 12, 10, 9, 8] (D-163); FW5 = [28, 29, 30, 0, 1, 2, 3] (D-165). The at-most-one
     RT3 lookahead record is never part of the reference order.
   - test_g51_time_interp.py (RW2, FW3).
   - test_g51_trajectory_wrap.py (RW3, RW4; F-W (1)).
3. **The stream-suite P5a files:**
   - test_g42b_reference_identity.py (GB6 (1), PW3; F-G ~/data/golden/p5/gpu_ref/, F-R ~/data/golden/p4/kelp_rng/);
   - test_g43a_dispatcher_options.py and test_g43a_ledger_scan.py (MM1, AC1, AC7 (1));
   - test_g44a_context_reset.py (AC3).
4. **Expected ids:** create tests/contract/expected_ids/stream.json for these files (`check.py freeze-ids stream`).
   P5-T4b extends it.
5. **Stub failures (AC6):** `orchestra/bin/run python tests/check.py stub-failures stream`. Every new test must FAIL or
   SKIP on main's stubs, with no "other" category. Explain any test that passes on main.

Tolerances: the P5.G5.1 and P5a.G4.2b / G4.3a / G4.4a entries of tolerances.yaml. Use them exactly; never write a
number of your own. Fixtures are read-only and immutable.

**Machine (D-107, D-117).**
- The stream suite is heavy and gpu: true. Run it only through check.py, which takes the machine lock exclusive and
  then the gpu lock; never wrap it yourself. One run at a time, at most 3 full stream runs.
- Single files: `python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py gpu -- systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python -m pytest -q -p no:cacheprovider <file>`.
  Set ORCHESTRA_GPU_LOCK=held with `export` on its own line first; `VAR=x orchestra/bin/run` on one line is blocked
  by the guard. One file at a time.
- While a heavy run waits for the machine lock, start no new light runs. Do not run `check.py gates`.
- Never kill processes. When you wait on a background job, wait on its PID or use a bracket pattern
  (`pgrep -f "[c]heck.py"`), and end the wait loop when the job is done.

**Files to read.**
- DECISIONS D-162 .. D-168; orchestra/reports/P5-O1-oracle-keeper.md, P5-T1e-architect.md, P5-T1f-architect.md,
  P5-T1g-architect.md.
- MERGE_SPEC.md:
  - v1.53 (CX1-CX6); v1.58 (G4.1 comparison, for reuse); v1.67;
  - v1.69 (FW1-FW6); v1.70 (RW1-RW4); v1.75 (GB1-GB7);
  - v1.77 (AC1, AC3, AC6, AC7); v1.78 (fixtures, test map, gate map).
- gates.yaml suites.stream, P5 G5.1, P5a G4.2b / G4.3a / G4.4a; tolerances.yaml P5.G5.1.*, P5a.G4.2b / G4.3a / G4.4a.
- Public interfaces only: src/parcels/gpu/{backend,stream,cuda,device,rng,step}/interfaces.py.
- tests/contract/gpu/ (conftest and helpers, to reuse) and tests/contract/p2lib.py.
- ~/data/golden/p5/*/PROVENANCE.json; ~/data/golden/p4/kelp_rng/PROVENANCE.json.

**Files you may write.**
- tests/contract/stream/** (new: conftest.py, the 7 files above, helpers such as stream/_streamlib.py).
- tests/contract/expected_ids/stream.json.
- Scratch outside the repo: /home/danliba/oracle-scratch/p5t4a/.
- Nothing else in tests/. If you need a check.py change, report it instead of making it.

**Contract sections.** As above.
**Tests that must pass.** Stub-failure evidence for stream (step 5); harness suite still green (one light run).
**Attempt budget.** 5 failing runs per signature.
**Dependencies.** main at the P5-T1g commit.
**Out of scope.** G5.3 / G5.4 / G5.7 files (P5-T4b); src/; contracts (report questions, do not decide them).

**Report.** Your FINAL message is the report (ORCHESTRA section 8 template), handed back once, after every background
run has finished. The conductor saves it as orchestra/reports/P5-T4a-test-engineer.md. Include:
- new files and test ids;
- the stub-failure table per file (stub / assert / code / skip / other);
- tests passing on main, with reasons;
- results file names;
- contract questions.
