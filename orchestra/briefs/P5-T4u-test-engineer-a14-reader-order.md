# P5-T4u — test-engineer — A14: is the reversed-order RT4 failure a bug or test isolation? (human, 2026-12-12)

**Goal.** Audit A14 / G4.2c: tests/contract/gpu/test_g42_prefetch.py::test_rt4_exactly_one_reader_thread_runs_during_a_run
passes in collection order and failed in reversed order (scratch gpu 0000000001: "reader thread count during the run:
max 2"). Decide, with evidence, which of these holds:
- **Real bug:** a previous set's reader thread outlives the set even after that set was explicitly closed or deleted
  (deleted = no references left + gc.collect()). Then STOP after step 3: report it, change no test (the gate becomes
  PASS-WITH-ISSUES with this as the first Phase 5b item).
- **Test isolation:** it happens only because the previous test had not released its set yet. Then fix the test
  fixture(s) so every set a test creates is closed / released explicitly (e.g. after the reader-exception run inside
  test_rt4_a_reader_exception_is_raised_on_the_main_thread_naming_a_record, and wherever _g42lib.run_set leaves a set
  alive), WITHOUT weakening any assertion: `max(counts) == 1` stays exactly as is, and so does every other check.
**Steps (one heavy run at a time; every run through check.py; scratch mode for reversed runs).**
1. Targeted, 10 times: the failing test right after the reader-exception and staging tests, in reversed order:
   `env -C /home/danliba/bench-runs/gates-0e61dbeb ORCHESTRA_RESULTS=/home/danliba/bench-runs/scratch-results-a14 ORCHESTRA_LOCK_TIMEOUT=43200 orchestra/bin/run python tests/check.py suite gpu --gpu --order reversed -k "test_g42_prefetch and (test_rt4_exactly_one or test_rt4_pinned_staging or test_rt5_the_depth_three or test_rt4_a_reader_exception)"`
   Confirm from the first result file that the order is exception -> depth3 -> staging -> exactly_one (or record the
   real order). Report pass / fail per run.
2. Full gpu suite in reversed order, 5 times (same form without -k; about 22 min each). Report per run 271 outcomes
   vs the canonical gpu 0000000357, and which tests differ.
3. Mechanism, read-only + one scratch script in your scratchpad, run from the gates-0e61dbeb checkout under the gpu
   lock: `env -C /home/danliba/bench-runs/gates-0e61dbeb ORCHESTRA_LOCK_TIMEOUT=43200 orchestra/bin/run python orchestra/bin/lock.py gpu -- orchestra/bin/run python <script>`:
   read src/parcels/gpu/device/_device.py (reader thread start / stop, end_execute l. 774-777, the RL closers,
   ensure_reader_threads_stopped l. 448), tests/contract/gpu/_g42lib.py run_set, and how pytest.raises' ExceptionInfo
   keeps the traceback (frames -> the set). In the script: run a set whose reader raises (as the exception test does),
   catch the exception, then (a) explicitly close the set through its public close / closer API if one exists, and
   separately (b) drop every reference (including the exception and its traceback) and gc.collect(); after each,
   count live threads named parcels-kelp-prefetch (threading.enumerate()) for up to 5 s. Also do the same for a set
   whose run ended normally. Report the counts.
4. Verdict: "real bug" (a thread survives (a) or (b)) -> stop, report. "Test isolation" (threads end after (a) / (b);
   they survive only while the test still holds the set / traceback) -> fix the fixture as above, then: 10 targeted
   reversed runs (step 1 form) and 1 full reversed gpu run must pass; canonical `suite gpu --gpu` in the main checkout
   must pass (271/271); freeze (`python3 -I orchestra/bin/verify_manifests.py freeze tests`, then `check` -> OK).
**Files to read.** MERGE_SPEC RT4, RL1-RL8 (grep "^| RT4", "^| RL"); D-220; orchestra/perf/P5-G4.2c-order.md;
orchestra/reports/P5-AUDIT.md item A14; the files in step 3.
**Files you may write.** Only if the verdict is "test isolation": tests/contract/gpu/test_g42_prefetch.py,
tests/contract/gpu/_g42lib.py (fixture / cleanup only), tests/MANIFEST.sha256. Scratch scripts in your scratchpad.
Nothing under src/. Do not commit.
**Contract sections.** RT4, RL1-RL8, AC4 (G4.2c), P4.G4.2 prefetch_determinism.
**Tests that must pass.** As in step 4 (isolation case). **Attempt budget.** Fix: 2 attempts.
**Rules.** One command per Bash call; never kill processes; no plain pytest; no unlocked GPU use; host memory under
10 GB (one heavy job at a time); a refused command: stop and report.
**Dependencies.** 0e61dbeb. **Out of scope.** src/ changes, the stream suite, other tests.
**Report.** Final message = section 8 report: step 1 table (10 runs), step 2 table (5 runs), step 3 counts, verdict
with evidence, the fixture diff if any; saved by the conductor as orchestra/reports/P5-T4u-test-engineer.md.
