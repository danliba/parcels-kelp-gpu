# P5-B4c — integration-engineer — find the cause of the SK4 host-RSS growth with the reader fix (D-215; human)
The human wants the cause, with evidence, in the report: a pass alone is not enough. Known: SK4 (G5.4, host RSS of the
looped-run child, max over days 10-32 minus the day 10-12 median <= 100 MB) failed 2 of 5 with the D-212 fix
(0000000254: +103.6 MB at day 29, steady climb ~7 MB/day; 0000000259) and 0 of 16 without it; passed once on
f7f41c7b (0000000270). P5-B4b2's probe: no strong reference; set, buffers, thread freed on drop
(orchestra/reports/P5-B4-integration-engineer.md). The soak child is tests/contract/stream/scripts/g54_child.py
(one set, daily execute segments -> a new reader thread per execute call, joined by the fix's finalizer only at set end).
**Hypotheses to test (not exhaustive):** (H1) glibc per-thread malloc arenas: each new reader thread allocating in a
fresh arena whose pages are kept; (H2) thread stacks / dead Thread objects kept (box / registry / threading._shutdown
locks with atexit registered per set); (H3) pinned or driver host memory; (H4) allocator fragmentation unrelated to
threads (the control also grows; compare slopes).
**Method.** A measurement script in tools/ (no instrumentation in src or tests, D-211) that runs the same scenario as
g54_child.py (import and call it, or run it as a child and sample /proc/<pid>/) and records per day: RSS, smaps_rollup
and a per-mapping breakdown of /proc/<pid>/smaps (heap / anon arenas (64 MB-aligned anon regions) / thread stacks /
/dev/nvidia* and other device mappings / file-backed), thread count, and number of anon arena mappings. Run it with the
fix and without it (control: `git checkout 5390f4d9 -- src/parcels/gpu/device/_device.py` in your worktree for the
control run, then `git checkout HEAD -- src/parcels/gpu/device/_device.py` to restore; never reset), at least 2 runs
each, alternated, and one fix run with MALLOC_ARENA_MAX=2 in the environment if H1 is indicated. Each run ~8 min under
the gpu + machine locks (your script takes them via orchestra/bin/lock.py, ORCHESTRA_LOCK_TIMEOUT=21600).
**Deliverable.** Which mapping class grows by how many MB per day with vs without the fix, the mechanism, and whether a
change in _device.py removes it (if yes and it is result-neutral, implement it and commit; the conductor reruns SK4 5/5).
If the evidence does not identify the cause, say exactly what was ruled out.
**Start.** Your worktree from current main; `git cherry-pick 5a6bf2c8 f7f41c7b 3bda98bd` (the fix + probe; branch
worktree-agent-abb1c5e0381a074ca). **Files you may write.** src/parcels/gpu/device/_device.py, tools/.
**Rules.** One command per Bash call; Write / Edit only; Python via orchestra/bin/run; never kill; refused command:
stop and report; write the report before your last turns. Commit on your branch, no co-author trailers.
**Report.** Append section "P5-B4c" to orchestra/reports/P5-B4-integration-engineer.md (as text in your final message;
the conductor writes it).

**Amendment (human, 2026-12-11 20:00; for this task or its follow-up).** (1) Run one fix soak with MALLOC_ARENA_MAX=2
unconditionally, as a diagnostic only: if the growth disappears, the cause is the per-thread arenas. (2) If so, the
fix is in the code, not an environment setting: reuse one long-lived reader thread per set (RT4 already says "one host
thread per set") instead of starting a new one at each execute call; a pool shared across sets would be a contract
question (stop and report). Same 5/5 SK4 acceptance afterwards.
