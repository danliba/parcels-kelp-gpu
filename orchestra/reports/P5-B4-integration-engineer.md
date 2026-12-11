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
