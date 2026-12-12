# P5-T4u test-engineer report: A14 (G4.2c reversed order, RT4 "max 2")

Brief: orchestra/briefs/P5-T4u-test-engineer-a14-reader-order.md (D-226). Transcribed by the conductor from the
agent's hand-back (the agent's section 8 report); the wording of results is the agent's.

Cost: 98,792 tokens, 94 tool uses, 9,141 s (attempt 1 of 2 fix attempts used).

## Verdict

TEST ISOLATION, fixed in the test. Not a src/ bug. Nothing under src/ touched.

## Step 1: 10 targeted reversed runs before the fix (scratch gpu 0000000001-0000000010)

Order (from 0000000001): reader_exception -> depth3 -> pinned_staging -> exactly_one.
9 of 10 FAIL ("reader thread count during the run: max 2"); run 9 passed (flaky, not counted).
Only test_rt4_exactly_one_reader_thread_runs_during_a_run ever failed.

## Step 2: 5 full reversed gpu runs before the fix (scratch gpu 0000000011-0000000015)

All 5: 270/271, the same single failure (test_rt4_exactly_one...). No other test differs between runs.

## Step 3: mechanism (scratchpad a14_mech.py, gpu lock, gates-0e61dbeb checkout; threads named parcels-kelp-prefetch)

| Scenario | Threads |
|---|---|
| Reader-exception run, caught exception still held, 5 s wait | 1 (survives) |
| (a1) same, then ensure_reader_threads_stopped() | 0 |
| (a2) same, then the set's finalizer called explicitly | 0 |
| (b) exception dropped, with and without gc.collect() | 0 |
| (c) traceback frames cleared, exception dropped, with and without gc | 0 |
| Normal run: result dropped, with and without gc | 0 |
| Normal run: result held, no gc | 0 |
| Normal run: result held, then ensure_reader_threads_stopped() | 0 |

No thread survives an explicit close or deletion of its set. The survivor is the failed set's idle reader thread
(end_execute keeps it alive by design, RT4 / RL2), kept reachable by the pytest.raises ExceptionInfo `e`: its traceback
holds the run_set frame (and so the set) and the test function's own frame, which holds `e` (a reference cycle), so the
set lives until a later gc pass. In reversed order that test runs before runs() is first built, so the thread overlaps
the sampled default run (count 2). In collection order the exception test runs last. Run 9's pass fits a gc pass
happening between the two tests.

## Fix (tests/contract/gpu/test_g42_prefetch.py only; no assertion changed)

`import gc`; in test_rt4_a_reader_exception_is_raised_on_the_main_thread_naming_a_record the existing assert is wrapped
in try/finally that does `del e`, `gc.collect()`, `di.ensure_reader_threads_stopped()` (RL3 explicit close).
`max(counts) == 1` and every other check unchanged. _g42lib.py unchanged. Tests manifest re-frozen (180 files),
`verify_manifests.py check` OK (conductor re-checked).

## Runs after the fix

- 10 targeted reversed: 10/10 pass (scratch gpu 0000000016-0000000025).
- 1 full reversed gpu: 271/271 (scratch gpu 0000000026, 1,195 s).
- Canonical `suite gpu --gpu` in the main checkout (HEAD 6c1fb510, dirty with the fix): 271/271, 1,203 s,
  /home/danliba/.orchestra-results/gpu/0000000362-20261212T224721691243Z-6c1fb510ff-dirty-main.json (not evidence:
  dirty tree; the gate re-run at the committed fix is the evidence).

Scratch results: /home/danliba/bench-runs/scratch-results-a14/gpu/ (scratch, never evidence; post-fix ones tagged
-dirty because the edited test was copied into the gates-0e61dbeb checkout, which was restored with git checkout).
