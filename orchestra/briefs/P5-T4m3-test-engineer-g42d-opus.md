# P5-T4m3 — test-engineer (OPUS, human-approved override D-211) — fix D-210 on branch p5-t4m3

**Where.** Worktree /home/danliba/bench-runs/t4m3, branch p5-t4m3 (created by P5-T4n, holds P5-T4m2's attempt-2 edits
committed). Run everything from that worktree with its own orchestra/bin/run (absolute path:
/home/danliba/bench-runs/t4m3/orchestra/bin/run). Commit fixes on the branch (no trailers).
**History (read first).** orchestra/reports/P5-T4m-test-engineer.md (attempts 1 and 2), DECISIONS D-210, D-211,
D-134, D-138 (grep "^## D-13[48]"); src/parcels/gpu/cuda/_context.py (ensure_live_context, install_reset_hook, the
deferred-deallocation notes, read only); tests/contract/stream/conftest.py (_stream_session teardown), _streamlib.py
(release_parent_context, run_child, drop_host_caches, drop_device_caches), _bllib.py, test_g42d_builtin_lifetime_gpu.py,
test_g42b_reference_identity.py (day10 closes the context), test_g43a_*.py.
**Known.** Without the attempt-2 edits: `-k "g42b or g42d or g43a"` -> 2 g43a cuda.jit tests CONTEXT_IS_DESTROYED; the full
suite 91 failures from g43a on. With them: the repro passes (10 G4.2d expected failures only), but the FULL suite segfaults
at session teardown: the library reader thread in read_record_host (_device.py:289, _reader_loop l. 350) while
_stream_session runs numba.cuda.close() + rmtree; exitstatus -11, no results recorded (stream/0000000244; console
/tmp/claude-1000/s/569036504336/scratchpad/full.txt). The suite before P5b: 173/173 clean (stream/0000000222).
**Goal.** Root cause by reading code and reasoning (which object keeps a reader thread / stream / device resource alive
across the re-activated context; why only with g42d's children in the session), then a fix in the TEST code that leaves
the session as the other tests expect and lets teardown finish cleanly. No assertion, tolerance, test id or expected
outcome change. src/ is read-only to you: if the root cause is a library defect (e.g. a reader thread not joined on
close), stop and report it with evidence (it becomes an engineer task).
**Hard rule (human, D-211).** No debug-logging fixtures, hooks, prints to files, probes or instrumentation of any kind;
if you conclude you need instrumentation, STOP and report what you would instrument and why (the conductor asks the human).
**Proof (in the worktree).** `ORCHESTRA_LOCK_TIMEOUT=21600 /home/danliba/bench-runs/t4m3/orchestra/bin/run python /home/danliba/bench-runs/t4m3/tests/check.py suite stream --gpu --task P5-T4m -k "g42b or g42d or g43a"`
then the FULL suite (no -k): exitstatus 1 with exactly the 10 G4.2d tests failing by their stated mode (unknown key /
no lifetime_s field) and every other test passing, results recorded (non-empty test list), no segfault. Run the full
suite twice to show it is stable.
**Then (main checkout, only after both full runs are clean).** Re-create the branch's final edits in main's files with the
Edit tool (the branch diff vs main for tests/contract/stream only), `orchestra/bin/run python tests/check.py freeze-ids stream`
only if collection changed, `python3 -I orchestra/bin/verify_manifests.py freeze tests`, `... check` -> manifests OK.
Do not commit main (the conductor commits). P5-T4n may have committed to main meanwhile (kelpstep only): no conflict.
**Files you may write.** in the worktree: tests/contract/stream/** test helpers and conftest.py (minimal); in main: the
same stream files, expected_ids/stream.json, tests/MANIFEST.sha256.
**Rules.** Write / Edit for files; one command per Bash call; no heredocs, sed, python patches; Python via
orchestra/bin/run; no lock.py; never kill (if a run hangs > 2× its expected time, stop and report); a refused command:
stop and report. **Attempt budget.** signature-based, 4 failing full-suite runs total. **Report.** section 8 (root cause,
fix, branch commits, both full-run result files and counts, main diff, freeze / check). Saved as an addendum to
orchestra/reports/P5-T4m-test-engineer.md.
