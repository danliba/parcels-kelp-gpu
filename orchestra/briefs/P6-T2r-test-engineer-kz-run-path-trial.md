# P6-T2r test-engineer: run the Kz run-path tests that do not capture, on the task 4 code
Read orchestra/briefs/_phase6.md first.

**Goal.** P6-T2q wrote tests for vertical mixing through the GPU run path before the code existed. The code is now there (P6-B4i,
ae6474fd). Run the tests that do not use the capture, and correct faults in the tests themselves.

**Decision T1 is open** (may a test capture state inside a run; contract VG7). Until the human answers, do NOT run a test that
uses `captured` / `captured_steps`: test_kz7_run_path_device_kz_equals_the_host_arrays_at_every_step,
test_rw_run_path_biology_kernel_equals_the_cpu_twin_on_the_captured_state_at_every_step, and the two capturing tests in
test_g65_run_path_sun.py. Do not get the same state another way.

**Read.** briefs/P6-T2q, reports/P6-T2q, reports/P6-B4i, reports/P6-B4n; MERGE_SPEC BS10, BS12, KZ2-KZ8, RW3, RW4, IF5;
tests/contract/biogpu/test_g65_run_path_kz.py and _bglib.py on 543138b8.

**Write.** tests/contract/biogpu/test_g65_run_path_kz.py and the P6-T2q additions in _bglib.py only. No existing test changes.

**Steps.**
1. In your worktree: branch p6-t2r-tests at 543138b8 (test-only). Branch p6-t2r-trial from it, `git merge --no-edit ae6474fd`.
2. On p6-t2r-trial run the five tests: resume (constant, file), ledger == plan (constant, file), and
   test_kz7_run_path_plan_adds_the_kz_bytes_per_ring_slot:
   `ORCHESTRA_LOCK_TIMEOUT=21600 orchestra/bin/run python tests/check.py suite biogpu --gpu --task P6-T2r -k "run_path_random_walk or plan_adds_the_kz_bytes"`
   Check first that this expression selects exactly these five and no capturing test.
3. If one fails, find out whether the test or the code is wrong. Test fault: correct it from the contract clause, commit it alone on
   p6-t2r-tests, merge that into the trial branch, rerun. Code fault: report it with the evidence; do not fix it and do not weaken
   the test. No tolerance changes.
4. By reading only: do the two capturing Kz tests match the code of ae6474fd (names, arguments, shapes)? List what looks wrong; do
   not change them.

**Budget.** 3 attempts. **Dependencies.** 543138b8, ae6474fd; neither is merged. **Out of scope.** Merging into main, the refreeze,
S1, T1, R1-R3, contracts, src/.

**Working rules.** One command per Bash call. Start long suites with run_in_background and wait for the notification instead of
polling: the last agent used up its turns that way. Use Edit / Write for files, no heredocs, no `sed -i`. No co-author trailers. After a
guard refusal: _phase6.md rules; log it.

**Report** (final message; the conductor saves it as reports/P6-T2r-test-engineer.md). Commits, the five results with ids, what was
corrected and why, findings of step 4, guard refusals.
