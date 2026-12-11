# P5-B4b — integration-engineer (sonnet) — rework P5-B4 for D-213 / v1.80, and the SK4 memory growth (D-215)
**Start from** your branch worktree-agent-a9767fae1b5653e2b @ d3e9c914 (P5-B4): create your worktree branch from it
(`git merge --ff-only d3e9c914` or `git cherry-pick d3e9c914` onto main 0ba8bc84 or later).
**Goal 1 (D-213, contract v1.80 RL1-RL6, RL8; RT4 (vi)-(viii); CX5 notes).** Implement in
src/parcels/gpu/device/_device.py: the process-wide registry (RL1); the finalizer's ERROR record + stderr text E1 on
timeout, no WARNING (RL2); `ensure_reader_threads_stopped()` exactly as RL3 (name, signature, RuntimeError, message E2,
no CUDA); the refusal at the setup of a new GPU set and at each execute of a GPU set (RL5), before any allocation; the
exit handler (RL6: bounded join, E3 on stderr, os._exit(70); sticky per OPEN-118 (c)); constants READER_JOIN_TIMEOUT_S
= 120.0 and READER_EXIT_STATUS = 70. Do NOT edit interfaces.py: its stub (orchestra/archive/P5-T1y-stub-
ensure_reader_threads_stopped.diff) is applied by the architect in the merge commit (D-205); your implementation must
match it. RL7 (the _context.py wrappers) is NOT yours: task P5-B5 (numerics-engineer) builds it on your branch.
**Goal 2 (D-215, SK4).** With P5-B4 the G5.4 SK4 host-RSS test failed 2 of 5 runs (+103.6 MB vs the 100 MB limit at day
29; results 0000000254, 0000000259 under ~/.orchestra-results/stream/) against 0 of 16 without it (control branch
p5-rss-control = main + p5-t4m3). First check whether the reader records (box, finalizer, registry) hold strong
references to the set, its reader thread or its buffers; if so, use weak references or clear them when the thread is
joined. Then explain the growth with evidence (read-only measurement in a scratch script under your worktree's tools/
is allowed; no logging fixtures, no instrumentation in src or tests (D-211)). If you cannot find a cause, say so.
**Files to read.** MERGE_SPEC v1.80 (end of file), RT3, RT4, CX5, AS4, DM6; DECISIONS D-212 to D-216; reports
P5-B4-integration-engineer.md, P5-T1y-architect.md; tests/contract/stream/test_g54_looped_run.py and _looplib.py (SK4).
**Files you may write.** src/parcels/gpu/device/_device.py, src/parcels/kelp/run/_run.py (not interfaces.py), tools/.
**Tests on your branch** (`--task P5-B4b`, prefix ORCHESTRA_LOCK_TIMEOUT=21600): gpu --gpu (all except G4.2e, not yet in
main), output, kelpstep (except the G2.3c speed test), runloop (except the 58 G3.1b), and
`suite stream --gpu -k g54_looped` 3 times (SK4 must pass each time). The conductor runs the 5/5 A/B and the two full
stream runs.
**Attempt budget.** 5 per signature. **Out of scope.** tests/, contracts, _context.py, PW changes.
**Rules.** One command per Bash call; Write / Edit only; Python via orchestra/bin/run; never kill; refused command: stop
and report. Commit on your branch, no co-author trailers.
**Report.** section 8 incl. the SK4 finding. orchestra/reports/P5-B4-integration-engineer.md, appended "P5-B4b".
