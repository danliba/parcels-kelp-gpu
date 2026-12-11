# P5-B4b2 — integration-engineer — finish P5-B4b: the SK4 memory finding, the soak runs, the report
P5-B4b stopped at its turn limit without a report. Its branch worktree-agent-a646c10166c6d985c @ 00d12dfd implements
v1.80 RL1-RL6 (_device.py +160/-23). Done on it: gpu 265/265 (result 0000000261), output 85/85 (0000000262), kelpstep
294/295 (only the allowed G2.3c speed test, 0000000266). A runloop run it started (--task P5-B4b) is still going; its
result will appear under ~/.orchestra-results/runloop/ with 00d12dfd in the name: use it, do not start another.
Its untracked tools/probe_reader_refs.py (read-only reference / RSS probe; see its docstring for the command) was
never reported.
**Work in that worktree** (/home/danliba/parcels-gpu/.claude/worktrees/agent-a646c10166c6d985c), on the same branch.
**Goal.** Brief P5-B4b's Goal 2 (D-215): (a) run the probe (under the gpu lock, as its docstring says); state whether
the registry, the finalizer box or the threads hold a strong reference to the set, its thread or its buffers after the
set is dropped; if so, use weak references or clear them when the thread is joined, and commit; (b) explain the SK4
growth with evidence if you can, else say so; (c) run `suite stream --gpu -k g54_looped --task P5-B4b` 3 times (SK4 must
pass each time); (d) commit the probe under tools/ if useful. No instrumentation in src or tests (D-211).
**Files you may write.** src/parcels/gpu/device/_device.py, tools/. Not interfaces.py, _context.py, tests.
**Rules.** Prefix ORCHESTRA_LOCK_TIMEOUT=21600; one command per Bash call; Write / Edit only; Python via
orchestra/bin/run; never kill; refused command: stop and report. Budget: keep within your turns — write the report
before your last few turns. Commit on the branch, no co-author trailers.
**Report.** Section 8, covering P5-B4b and P5-B4b2: change, result neutrality, suites with result ids, SK4 finding.

**Amendment (2026-12-11 19:10, after the first launch was refused).** Agents cannot work in another agent's worktree.
Work in YOUR OWN worktree: first `git merge --ff-only 00d12dfd` (or `git reset`-free: `git checkout -B <your branch>
00d12dfd` is NOT allowed; use the ff-merge or cherry-pick c0ecedb1 and 00d12dfd), then copy the probe from
orchestra/archive/P5-B4b-probe_reader_refs.py (in main) to your tools/probe_reader_refs.py. Read P5-B4b's runloop
result from ~/.orchestra-results/runloop/ (00d12dfd in the name) when it exists; if none exists when you finish, run
runloop once yourself.
