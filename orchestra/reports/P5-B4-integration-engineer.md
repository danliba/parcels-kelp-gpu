# P5-B4 — integration-engineer — RT4 reader thread joined at the end of a set's life (D-212)
Branch worktree-agent-a9767fae1b5653e2b @ d3e9c914 (on main 8aa91b5c). Only src/parcels/gpu/device/_device.py, +26 lines.
## Change
`import weakref`; `READER_JOIN_TIMEOUT_S = 120.0`; module function `_stop_and_join_reader(box)`. `_GpuSet.__init__` makes
`self._reader_box = {}` (no reference to the set) and registers `weakref.finalize(self, _stop_and_join_reader, box)`;
`begin_execute` stores thread / state / req_q in the box when it starts a thread. The finalizer returns if there is no
thread, the thread is the current thread or dead; otherwise sets state.stop under the lock, queues None, joins with
the 120 s bound, and logs a WARNING naming the thread if it is still alive. Runs on collection and at exit (atexit).
The thread args (ds, mesh, config, bufs) never hold the set, so the set can be collected; the pinned buffers stay alive
until the thread exits; the join happens before a later cuda.close() (CX5).
## Result neutrality
end_execute unchanged (RT3 lookahead kept across execute calls); reads, buffers, queue protocol, results, public names
unchanged; the finalizer acts only when the set is unreachable. No CUDA calls in finalizer or reader.
## Suites (--task P5-B4)
gpu --gpu 265/265. runloop 129/187: the 58 failures are all tests/contract/runloop/test_g31b_builtin_lifetime.py
(conductor checked the results JSON 0000000249; the frozen P5b tests awaiting the BL build). kelpstep 294/295 (the
allowed G2.3c speed test). output 85/85. harness 76/77: test_g01_timing.py::test_suite_under_limit_warm[data], warm
data suite 103.5 s vs 60 s limit — the load-dependent failure already noted in P5-T3 (golden manifest hashing; no GPU
code involved); not caused by this change. Stream not run by the engineer (conductor runs the proof).
## Cost
33,777 tokens, 30 tool uses, 5,189 s (agent usage as returned).

## P5-B4b / P5-B4b2 (integration-engineer; B4b hit its 80-turn limit, B4b2 relaunched in its own worktree)
Branch worktree-agent-abb1c5e0381a074ca: 5a6bf2c8 (= c0ecedb1, D-212), f7f41c7b (= 00d12dfd, v1.80 RL1-RL6: registry,
ERROR on join timeout, ensure_reader_threads_stopped, refusals at setup / execute, exit handler; _device.py +160/-23),
3bda98bd (tools/probe_reader_refs.py, read-only). No further _device.py edit.
Probe (W10 10k, two execute calls, gpu lock): no strong reference. The set is not reachable from the registry, the
finalizer box or the finalize objects; staging buffers reachable only through the live thread's own args; after
del + gc.collect(): set, buffers and thread dead, registry empty. RSS 172.5 MB -> 2524.5 (execute 36) -> 2580.0
(execute 72) -> 2467.9 MB after the drop. SK4 growth: not a leak through the reader machinery; cause unexplained
(engineer suspects allocator / pinned driver memory not returned; no direct evidence).
Suites (00d12dfd): gpu 265/265 (0000000261), output 85/85 (0000000262), kelpstep 294/295 speed test only (0000000266);
runloop (P5-B4b) still running at report time; one g54_looped run queued (f7f41c7b); runs 2-3 not done — superseded by
the conductor's 5/5 alternated SK4 acceptance on the combined branch (D-215).
## Cost
P5-B4b 100,026 tokens, 88 tool uses, 6,046 s (turn limit). P5-B4b2 first launch 10,106 tokens, 2 tool uses, 16 s
(refused). P5-B4b2 relaunch 22,692 tokens, 28 tool uses, 1,991 s.
