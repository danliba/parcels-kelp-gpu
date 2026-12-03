# P5-T4a Stream suite part 1: conftest, G5.1, G4.2b / G4.3a / G4.4a — test-engineer (sonnet, medium)
Brief: briefs/P5-T4a-test-engineer-stream-g51-p5a.md · Main checkout (no branch) · Commits: none (uncommitted)
Cost: 325,600 tokens, 136 tool uses, 6,404 s (from the agent's returned usage)

## Result
DONE, not frozen. expected_ids/stream.json has 55 ids (`freeze-ids stream` ran without a refusal). Stub-failures:
53 of 55 tests PASS on main and 2 fail. This breaks AC6's "every new test fails or skips on the stubs"; it is a
decision for the conductor / human.

## What changed
All under tests/contract/:
- stream/conftest.py: CX4 collection FAIL unless ORCHESTRA_GPU_LOCK=held; HD3 filter; per-session NUMBA_CACHE_DIR;
  shim import; context closed at teardown.
- stream/_streamlib.py (helpers only); stream/scripts/g44a_child.py (AC3 child, one case per process).
- Test files, with ids: test_g51_ring_loads (12), test_g51_time_interp (6), test_g51_trajectory_wrap (14),
  test_g42b_reference_identity (8), test_g43a_dispatcher_options (4), test_g43a_ledger_scan (6),
  test_g44a_context_reset (5).
- expected_ids/stream.json (55 ids).

## Tests
Stub-failures stream: ~/.orchestra-results/stream/0000000117-20261203T090252429146Z-8f9554260d-dirty-main.json.
55 tests: passed on main 53, stub 0, assert 2, code 0, skip 0, other 0.

Failing on main (new behaviour):
- test_g43a_dispatcher_options::test_ac1_compile_scan_twin_compiles_with_the_production_dispatchers_options: the twin
  is compiled with a literal fastmath=False regardless of the dispatcher's options.
- test_g44a_context_reset::test_ac3_a_a_free_is_queued_before_the_reset_and_frees_after_a_direct_reset_are_still_queued:
  after a direct reset, 3 frees are dropped (the I2-2 bug).

Passing on main, with reasons:
- G5.1 (32) and G4.2b (8): the Phase 4 build already does the cycle wrap, the ring at depths 4 / 3 and the blend
  across the wrap. It equals F-W / F-G bit for bit, so these are regression locks.
- ledger_scan, the real tree: main allocates only in _ledger.py, plus the pinned reader staging.
- dispatcher_options "fastmath False": a literal False in Phase 4.
- Scanner / comparison self-tests (planted defects) pass on any tree by design.
- context_reset 4 of 5 pass.

Harness: 76 / 77 (harness/0000000119). test_g01_timing[data] failed under load: warm 156.0 s after a 755 s lock wait
while P5-T4c's heavy runs were active. A quiet `-k` rerun passed 3 / 3 (0000000121, not evidence).

## Attempts
Harness signature 3498641dc57f: 1 of 5. A ring_loads over-assertion (the RT3 lookahead at depth 4) was fixed during
the single-file runs.

## Contract issues
1. AC3 names no accessor for the "pending deallocation count". The test uses
   current_context().memory_manager.deallocations.
2. AC1: how a scratch registry entry reaches compile_scan_twin is unspecified. The test flips the real dispatcher's
   fastmath to True and requires the twin compile to carry it.
3. AC7: the allow-list is the reader's two pinned staging buffers in _device. If P5-I1 pins AO3's output staging in
   stream._stream, a contract line is needed.
4. RW1: the RT3 lookahead is optional; it is not stated whether depth 3 is expected to load it.
5. Guard false positives on Bash commands that name src / orchestra/bin paths together with edits; the agent used
   Write / Edit instead (environment note).

## Out of scope, noticed
Run times on main: the 4 ring runs ~10 min, the cycle runs ~6 min, time_interp ~108 s, G4.2b ~6 min. Scratch in
/home/danliba/oracle-scratch/p5t4a/.
