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

## P5-B4b — rework for D-213 / v1.80 RL1-RL6, RL8; SK4 investigation (D-215)
Branch worktree-agent-a646c10166c6d985c, commit 00d12dfd (on cherry-pick of d3e9c914). Files: src/parcels/gpu/device/_device.py
(rework), tools/probe_reader_refs.py (read-only probe). interfaces.py and _context.py untouched; the stub is applied by the architect.
## Implementation (_device.py)
RL1 registry `_READER_REGISTRY` of `_ReaderEntry` (thread, state, req_q, set serial, stuck) under `_READER_LOCK`; no reference to the
set; sticky stuck entries (OPEN-118 c). RL2 `_finalize_set`: bounded join (READER_JOIN_TIMEOUT_S = 120.0), then E1 as ONE ERROR record
on `parcels` plus the same text on stderr, no WARNING. RL3 `ensure_reader_threads_stopped()` (E2, RuntimeError, no CUDA, shared
deadline). RL5 `_refuse_if_stuck()` at the top of `setup_gpu_set` (before plan / allocation; the refused set gets no serial) and
at the start of `begin_execute`. RL6 atexit handler registered at the first reader start: bounded join, E3 on stderr, flush,
`os._exit(READER_EXIT_STATUS = 70)`, also when stuck threads have left. Set serial: `_next_set_serial()` in setup_gpu_set, `set_no`
kwarg of `_GpuSet`. A scratch run with the constant patched to 1 s showed E1, E2 ("still alive" / "has left since"), the refusal and
E3 with exit handler; the G4.2e tests are not on this branch, so RL2/RL6 with the real 120 s are untested here.
## Suites (--task P5-B4b)
gpu 265/265; output 85/85; kelpstep 294/295 (the allowed G2.3c speed test); runloop 129/187 (the 58 G3.1b); stream
`-k g54_looped` 16/16 three times (results 0000000271, 275, 277): SK4 drift 23.7 / 27.9 / 25.6 MB, fitted rise 3.6 / 11.0 / 7.1 MB.
## SK4 finding
1. Strong references: none found. Probe (tools/probe_reader_refs.py, W10 10k set, execute 36 + 72, then `del`): the set is not
   reachable (BFS over gc referents) from the registry entries, the finalizer box or any `weakref.finalize` object; the staging
   buffers are reachable only through the live thread's `_args` (by design); after `del` + gc.collect() the set, the buffers and
   the thread are dead and the registry is empty. Thread `_args` are deleted by CPython when a thread ends, so a finished thread kept
   in the box holds nothing. So there was no reference to clear or weaken; the rework adds none (entries drop out of the registry
   when seen dead, at each new registration, join or check).
2. Code argument: P5-B4's diff (04c96e938f vs c97da4fdc8 is only those 26 lines) acts only when a set is garbage collected or at exit;
   the SK4 child has one set for the whole run (`setup_gpu_set` once), a new reader thread per execute segment exactly as in the
   control, so during days 10..32 B4 changes no allocation, thread or buffer.
3. Evidence from the results JSON (stream 0000000253-260): RSS growth is bimodal, in both arms. Slow mode 0.1-0.7 MB/day
   (fix 253, 255, 257; control 256, 260); fast mode 2.9-4.8 MB/day (fix 254, 259 -> 103.6 and 96.7 MB drift, fitted rise 139 / 116 MB;
   control 258 -> 72.0 MB drift, fitted rise 84.4 MB, 16 MB under the limit). Baselines differ 4.0-4.5 GB between runs. The fast-mode
   series climbs about 30 MB every second day (period-2 pattern). SK4 failed before B4 existed too (108.6 MB, 2026-12-04, D-186/D-188,
   passed 72.1 MB on rerun). Fisher exact for 2/5 vs 0/16 is p ~ 0.04, but with the control's own fast-mode run (1/3) the arms are not
   separable; my 3 runs, all slow mode, do not separate them either. Most likely cause (not proven, no instrumentation allowed): the
   per-segment reader thread allocating netCDF read buffers in a glibc per-thread malloc arena, whose retained size depends on which arena a
   new thread is given (timing dependent). I could not find a B4-caused cause; the evidence says SK4's fast mode is a pre-existing
   run-to-run mode that B4 neither creates nor removes. The 5/5 A/B is the conductor's.
