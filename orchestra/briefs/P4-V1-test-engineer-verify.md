# P4-V1 — test-engineer — Phase 4 VERIFY: the suites not covered by the gate runs (phase loop step 5)

**Goal.** Run, at the phase head on main (e6374669 or a later orchestra-only commit; `git diff --stat 5d05285c HEAD --
src tests bench tools orchestra/contracts` must be empty, check it first and report), each of these suites once, one at a
time, under the memory cap:
`systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python tests/check.py suite <name>`
for: data, mesh, conversion, wfield, output.
Already at 5d05285c (same src/tests): gpu seq 75 263/263, harness seq 76, kelpstep seq 77 218/218, runloop seq 78 116/116;
do not re-run them.
**Report.** Per suite: results file, passed / total, any failure with its message and an owner guess. Note any skips with
reasons. If a suite fails, do not change anything: report it.
**Files you may write.** None (results go to ~/.orchestra-results by check.py). Do not commit.
**Rules.** Never kill processes; no `gates`; no test edits. Wait for locks.
Hand the report back exactly once.
