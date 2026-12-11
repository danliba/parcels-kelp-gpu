# P5-B6b — integration-engineer — G4.2d host-work failure of the built-in lifetime (BL5)
**Failure.** On /home/danliba/bench-runs/bl-proof (main + P5-B6 51a4ae22 + reader fix f7f41c7b + D-210 test edits
p5-t4m3 + lifetime stub applied), `suite stream --gpu -k g42d`: 9/10 pass (result 0000000278, log
/home/danliba/bench-runs/bl-proof-g42d.log). Failing:
test_g42d_builtin_lifetime_gpu.py::test_host_work_no_call_scales_with_the_queue_between_release_writes —
"222 calls with an argument of length >= 1000000; first: [1, np.flatnonzero, 1000010, parcels.kelp.run._run:1390],
[2, np.where, 7273500, parcels.kelp._conversion:291], [2, np.flatnonzero, 1000010, _run:1390], [5, ...]".
_run.py:1390 on the BL branch is the per-call Parcels sync (`vis = np.flatnonzero(act)`, main l. 1248);
_conversion.py:291 is the record conversion (7.27 M = field size). Read the test, its child script and
_bllib.py's recorder to learn what counts as "between release writes" and which calls are exempt; find why the BL path
makes these calls inside the recorded window (e.g. the retirement path or the schedule triggering the per-call sync,
or a record conversion per step), and fix it in code per BL5 (per step one O(1) head comparison; at a retirement step
O(retired) work). Tests and the contract are frozen: if you conclude the test or BL5 is wrong, stop and report.
**Start.** Your worktree from main; `git merge --no-edit 51a4ae22` (P5-B6) and apply
orchestra/archive/P5-T1x-stub-lifetime_s.diff uncommitted. To run G4.2d you also need the D-210 test edits: run only
`suite stream --gpu -k "g42d and host_work" --task P5-B6b` (one test); if it fails with a CUDA context error, stop and
report (the conductor runs it on the proof worktree).
**Files you may write.** src/ except interfaces.py; bench/. **Attempt budget** 5 per signature. Rerun runloop and
kelpstep at the end only if you changed shared code (--task P5-B6b, ORCHESTRA_LOCK_TIMEOUT=21600).
**Rules.** One command per Bash call; Write / Edit only; Python via orchestra/bin/run; never kill; never reset; refused
command: stop and report; keep turns for the report. Commit on your branch, no co-author trailers.
**Report** (final message, section 8): cause, change, why result-neutral, test outcome, branch and commit.

**Amendment (22:10).** The first launch was refused on a compound command (pipes, &&, ;). Use plain single commands
only, one per Bash call, e.g. `git merge --no-edit 51a4ae22`, then `git apply <diff>`, each on its own.
