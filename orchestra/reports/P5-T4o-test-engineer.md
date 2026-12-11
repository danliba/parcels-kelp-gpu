# P5-T4o test-engineer report: G4.2e tests and the five closer checks (MERGE_SPEC v1.80, D-213 to D-216)

Main checkout, nothing committed. Python through orchestra/bin/run only.

## Files
- New: tests/contract/gpu/test_g42e_reader_lifetime.py (T1-T5, exactly five tests)
- New: tests/contract/gpu/scripts/g42e_child.py (child of T1 `--mode stuck` and T5 `--mode wrappers`)
- Edited, one check each (RL4, D-215 (1)): tests/contract/gpu/conftest.py (`_gpu_session`), tests/contract/stream/conftest.py (`_stream_session`), tests/contract/gpu/_gpulib.py (`release_parent_context`), tests/contract/gpu/test_g44_soa.py (CHILD_SCRIPT string, before `cuda.close()`), tests/contract/stream/scripts/g44a_child.py (`case_b`, before `cuda.close()`).
- Regenerated: tests/contract/expected_ids/gpu.json (270 ids, 5 new), tests/MANIFEST.sha256 (180 files).

## The closer line
After the closer's own gc.collect() (where it has one), outside any try, before `numba.cuda.close()`:
`getattr(<interfaces module>, "ensure_reader_threads_stopped", lambda: None)()` with `import parcels.gpu.device.interfaces as ...` just before it.
- The getattr form means the closers still close as today until the stub lands (P5-B4b merge). From then on the check runs, and a RuntimeError stops the close.
- A missing name fails only T1, T2, T4 and T5, not the collection of unrelated tests.
- T3's scanner recognizes this getattr-call form as a call of the check.
- In the two fixtures and `_gpulib.release_parent_context` the check sits inside the existing `if "numba.cuda" in sys.modules:`. The `try` around the close itself is unchanged (a failing close of a healthy context stays non-fatal).

## Tests (names as MERGE_SPEC v1.80)
- T1 `test_a_stuck_reader_fails_loudly_and_the_context_is_never_closed`: child process, parent timeout 1800 s.
  - The child blocks record 3 through the `read_record_host` seam only (an event `entered`, then a wait on an event that is never set). It adds an ordinary capture handler on the `parcels` logger.
  - It runs RR4's protocol (36 then 72 steps) on the W10 10k set, waits for `entered` (at most 600 s), then `del` and gc.collect().
  - It records: the records after gc, the alive reader threads, the check's exception, the refused `numba.cuda.close()` and `current_context().reset()`, the three "nothing else ran" readings, the probe allocation, and a new 10-particle set's first execute with the ledger before and after.
  - It writes the JSON, flushes, and returns from main.
  - The parent asserts:
    - Exactly one ERROR record with E1's parts, no WARNING naming the thread, and the same text on the child's stderr.
    - Exactly one alive reader thread.
    - E2 parts (`parcels-kelp-prefetch`, `GPU set 1`, `120 s`, `still alive`, `numba.cuda.close()`, `D-213`) for the check, the close, the reset and the new set's execute.
    - `_HOOK["resets"]` and `configure.cache_info().currsize` unchanged, with currsize greater than 0 before.
    - Neither deallocation queue has `_parcels_retired`.
    - The probe moves the ledger by exactly 1,000,000.
    - The ledger is unchanged across the refused new set.
    - Return code 70, and E3 parts (`parcels-kelp-prefetch`, `GPU set 1`, `status 70`, `D-213`) in stderr.
- T2 `test_the_check_between_and_after_execute_calls_changes_no_result`: parent process.
  - A default run through `L.run_set`, then RR4's protocol with the check after each call.
  - Both checks return None, no reader thread is alive afterwards, and all of `L.COLS` is bit-identical per particle_id (RT7).
  - After `del` and gc.collect() the check returns None.
  - It touches `di.ensure_reader_threads_stopped` first, so a build without the name fails at once.
- T3 `test_every_closer_calls_the_check_first`: static AST scan.
  - It scans src/, tests/ and bench/, including child scripts held in multi-line string literals (test_g44_soa.py's CHILD_SCRIPT).
  - src/ must hold no close of numba.cuda. Elsewhere each close needs an earlier check call in the same function, not inside a `try` that has an `except`.
  - It also asserts that the scan recognized each of the five known closers (a test of the test).
  - RL7 (1): the two wrappers assigned to `drv.Context.reset` and `drv.Device.reset` in `install_reset_hook` each start, after any imports, with a direct expression statement calling the check.
- T4 `test_the_check_needs_no_cuda`: fresh interpreter. The check returns None, "numba.cuda" is not in sys.modules, `_CONTRACT_NAMES[-1]` is the check, and there are 12 names (the count is RL8's test cell, labelled T4).
- T5 `test_the_reset_wrappers_change_nothing_without_a_reader_thread`: child process, parent timeout 900 s.
  - (i) W1 is in the three docstrings and numba's docstring comes first. Each wrapper has `_parcels_hook` and is wrapped once.
  - (ii) Case A (no reader thread ever started) and (iii) case B (after a 10-particle, 36-step set was joined): the sequence S1-S3 with the stated readings (resets delta 1 and 1, currsize 0, retired flags, probe2 delta 1,000,000).
  - (iv) No WARNING or higher record names the thread.

## Decisions to review
1. T3 exemption: `EXEMPT = {("tests/contract/gpu/scripts/g42e_child.py", "run_stuck")}`. T1's child must call `numba.cuda.close()` while the check raises, to observe the refusal. The check cannot precede it outside a try. This is the only exemption. `sequence()` in the T5 child calls the check before its close, so it is scanned normally.
2. W1 is compared after whitespace normalization (`" ".join(s.split())`), so a docstring may wrap lines. If the contract wants a byte-exact substring, say so and the normalization is removed.
3. The T1 child ends by returning from main. With a stuck thread the exit handler gives status 70. On today's code the child exits with 0.
4. Not frozen files edited: `_g42lib.py` and the existing G4.2 files are untouched. The blocking seam wrapper lives in the child script.

## Failure record on the stubs (current tree, no `ensure_reader_threads_stopped`)
Run through `tests/check.py suite gpu --gpu -k ...`. This was only the new tests selected, not the gpu suite.
- Run 1 (results .../gpu/0000000263-...): T2, T3 and T4 failed, 0 of 3 passed, 8.3 s test time.
  - T2: AttributeError `module 'parcels.gpu.device.interfaces' has no attribute 'ensure_reader_threads_stopped'`.
  - T4: the same AttributeError in the fresh interpreter, rc 1.
  - T3: both wrappers named (`reset` of Context.reset, `dev_reset` of Device.reset: no check in them). The five closers are no longer named, because the RL4 edits are in this tree.
- Run 2 (results .../gpu/0000000267-...): T1 and T5 failed, 0 of 2 passed, 79.75 s test time.
  - First attempt: the machine lock timed out after 1800 s behind another agent's heavy runloop run. It did not run.
  - Second attempt, after another 1810 s wait for that lock: both children ran to the end, and the check call raised AttributeError in each.
  - On the T1 child the stub tree gave `entered` true and the reader thread alive after gc (one thread, no join, as P5-B4 is absent).
- No test skipped and none passed.
- Flaky: none observed. Each new test ran once, so this is not evidence of stability.

## Freeze
- `check.py freeze-ids gpu`: 270 node ids, 5 new (all g42e). expected_ids/stream.json is unchanged (no new stream ids; the stream conftest edit adds no test).
- `verify_manifests.py freeze tests`: froze 180 files.
- `verify_manifests.py check`: manifests OK.
- Collect-only was implicit in freeze-ids (collection under the gpu lock). The gpu suite was not run.

## For the conductor
- The merge commit must carry the archived stub (orchestra/archive/P5-T1y-stub-ensure_reader_threads_stopped.diff) together with P5-B4b and P5-B5 (D-205, D-216). Until then T1, T2, T4 and T5 fail with AttributeError and T3 fails on the wrapper placement. After B4b alone, T1 fails at the close step and T3 and T5 (i) fail, as v1.80 states.
- Git status: 7 modified files and the 2 new ones listed above. Nothing committed.

## Cost
128,581 tokens, 70 tool uses, 3,981 s (agent usage as returned).
