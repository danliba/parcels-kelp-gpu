# P3-T4c / P3-T4c2 Phase 3 test freeze (+ D-091 test changes) — test-engineer (sonnet, medium)
Briefs: briefs/P3-T4c-test-engineer-freeze.md, briefs/P3-T4c2-test-engineer-freeze-resume.md · Worktree branch: none · Commits: step-3 commit
Cost:
- P3-T4c: not returned. That session ended, and its stub-failure runs, expected ids and the conftest `_repo_rel` edit were found on disk.
- P3-T4c2: 89,326 tokens, 61 tool uses, 2002 s.
## Result
PASS. Tests are frozen (96 files), `verify_manifests check` is clean, and harness passes 61/61 (20261128T205025101044Z-d785d12350).
## Stub-failure record (E5; 0 "other" in every suite)
| Suite | Tests | Passed on stubs/merged | stub | assert | code | other |
|---|---|---|---|---|---|---|
| runloop | 102 | 0 | 79 | 20 | 3 | 0 |
| output | 80 | 10 | 3 | 67 | 0 | 0 |
| conversion | 183 | 165 | 0 | 10 | 8 | 0 |
| kelpstep | 174 | 169 | 4 | 1 | 0 | 0 |
- Runloop, output and conversion records were reused. They predate the conftest edit, which can only move failures out of "other".
- Kelpstep was re-run: 20261128T204156143604Z-d785d12350.
  - The remaining failures are all in test_g21a_forcing_setup.py (4 record_builds stubs, plus the AU6 shift assert).
  - The P3-T4b output record shows 3 stub-class failures (kelp_output_codes, parcels_fork_commit, write_checkpoint).
## D-091 test changes
- kelpstep/test_g21a_math_mode.py:
  - PA1-PA3 allow-list scan (parallel=True only as a literal on the five listed defs);
  - accumulator, reduction-call, `@` and atomic checks in prange bodies;
  - an assert that every listed module is scanned;
  - PA4 self-tests on scratch copies (the plant goes on an unlisted function).
- Thread-count test (P3a.G2.1a thread_count):
  - F-P start_h000, 10,000 particles;
  - child A with NUMBA_NUM_THREADS=1, child B with the default (≥ 2), run one after the other;
  - bitwise comparison, about 27 s;
  - a comparison self-test.
- New child script: kelpstep/scripts/g21a_thread_child.py.
- On merged code all 6 tests pass, and the thread test passed 4 of 4 times.
- On a stub tree (scratch worktree at 88be519f^, since removed) 4 of 6 fail with class assert. The M2 probe and the comparison self-test pass by design.
- kelpstep expected ids: 174.
## Attempts
3 kelpstep runs. The first was OOM-killed (exit -9, 7405 MB): the thread children (1.3 GB each) ran beside the 6 GB parent.
The fix clears the p2lib caches and calls gc.collect() before the children start. Peak is now 6919 MB.
## Out of scope, noticed
- Memory: kelpstep peaks at about 6.9 GB on a 7.9 GB VM, and runloop at 6.4 GB on stubs. Heavy suites must run alone (the exclusive lock does this).
  This goes into the gate summary.
- The guard over-blocked 3 test-engineer Bash commands that only named src/ or orchestra/bin paths. Nothing was written. This is a guard finding for the human.
