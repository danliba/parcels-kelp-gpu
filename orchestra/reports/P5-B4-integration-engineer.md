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

## P5-B4c (integration-engineer) — SK4 host-RSS cause
Branch worktree-agent-a4270e0911d29f55b @ dd4e75b4 (tools only: measure_g54_rss.py, summarize_g54_rss.py,
diff_g54_smaps.py; _device.py unchanged). Raw data /tmp/claude-1000/s/569036504336/scratchpad/m/.
5 runs alternated (fix, ctl, fix, ctl, fix), per-day /proc smaps breakdown of the g54 child:
RSS slope days 10-32 (MB/day) / approx. SK4 value: fix1 0.22 / +23; fix2 0.51 / +50 (+86 with a day-32 spike); fix3
1.52 / +67; ctl1 0.93 / +33; ctl2 4.01 / +95. The fix-attributed growth did NOT reproduce; the control grows as much
or more. Ruled out: H1 per-thread arenas (12-13 arena mappings, < 5 MB, flat both ways); H2 threads / stacks (20
threads, stack mappings flat); H3 pinned / device mappings (exactly flat at 178.1 MB); file-backed (flat).
Where it grows (H4, both builds): pages becoming resident in two existing 860.1 MB anonymous rw-p mappings (ctl2
+50.6 and +9.2 MB days 12-32; fix3 +12.6 and +3.1 MB) plus brk-heap churn (~+35 MB in ctl2); a regular 40-70 MB
sawtooth in day-to-day RSS. Owner of the two mappings not identified (needs an allocation trace in src — not done,
D-211). Conclusion: SK4's 100 MB max-over-baseline sits near the top of run-to-run noise in both builds; the earlier
2/5 vs 0/3 split was within that noise. Anomaly: fix1 491 s vs ~310 s and +250 MB heap (not investigated).
Not done by the engineer: MALLOC_ARENA_MAX=2 (run by the conductor, D-218), allocation trace. One compound command refused.
## Cost (P5-B4c)
51,136 tokens, 34 tool uses, 7,768 s.

## P5-B4b (original agent, resumed after its turn limit) — late report
Branch worktree-agent-a646c10166c6d985c: 00d12dfd (rework) + 34b3bf5b (its own report edit + probe; touches orchestra/,
NOT to be merged — the merge uses 00d12dfd / f7f41c7b). Scratch check with a 1 s timeout: E1, both E2 variants, RL5
refusal, sticky entry and E3 behaved as specified (120 s path verified by G4.2e only). runloop 129/187 (58 G3.1b);
g54_looped x3 16/16 (stream 0000000271, 275, 277; SK4 drift 23.7, 27.9, 25.6 MB). SK4 evidence: growth bimodal in BOTH
arms (slow 0.1-0.7 MB/day; fast 2.9-4.8 MB/day: fix 254, 259 and control 258 (drift 72.0 MB)); SK4 also failed before
B4 existed (108.6 MB on 2026-12-04, D-186 / D-188). No B4-introduced cause found.

## Conductor: D-218 MALLOC_ARENA_MAX=2 diagnostic (one run, fix build, tools/measure_g54_rss.py --label fixarena2)
RSS slope days 10-32 -0.05 MB/day (fix3 +1.52, ctl2 +4.01); peak-to-day-12 ~+20 MB; 1 arena; heap -0.26 MB/day;
anon_other +0.20 MB/day; threads 20. One run only: consistent with an allocator effect but not separable from the
"slow mode" that runs without the setting also show (fix1 0.22, fix2 0.51 MB/day). Not conclusive. Raw:
/tmp/claude-1000/s/569036504336/scratchpad/m/fixarena2/.

## P5-B4d (D-220): one long-lived reader thread per particle set

**Design.** One change in `src/parcels/gpu/device/_device.py`: `_GpuSet.end_execute()` no longer asks the reader thread to leave (it returns None); `begin_execute()` is unchanged (it starts the thread at the set's first execute call and afterwards keeps it, cancelling a pending stop; it replaces a thread that left because `ensure_reader_threads_stopped()` asked it to). The idle thread waits on `req_q.get()`. Everything else (RL1 registry, RL2 finalizer join of 120 s with E1 + stderr, RL3 check, RL4 closers, RL5 refusals, RL6 exit handler with `os._exit(70)` and the sticky OPEN-118 (c), RL7 reset wrappers with W1, the `read_record_host` seam of RT4 (iii), the queue protocol, the request order, PrefetchStats) is untouched. The thread's arguments (`state, req_q, res_q, ds, mesh, config, bufs`) and the registry entry / finalizer box hold no reference to the set (probe result below).

**Thread lifecycle.** Start: first `begin_execute` of the set. Between execute calls: alive, idle. Stop: (a) the set's finalizer (`weakref.finalize`, gc or exit pass): stop flag + stop token, join <= 120 s, stuck on timeout; (b) `ensure_reader_threads_stopped()` (closers, RL7 wrappers): asks all live registered threads to leave, join <= 120 s (an idle thread leaves at once; refusal only if it does not stop); the set starts a new thread at its next execute call; (c) the RL6 exit handler. The stop token leaves only if the queue is empty (reads in flight/queued complete first), as before. Contract lines RT4, CX5, RL1-RL8 all fit a long-lived thread; no line needed a decision. Note: RL1 text "started or kept by the set's execute call" and RT4 "one host thread per set" now hold literally.

**Results.**
- gpu suite (stub RL8 applied uncommitted from orchestra/archive/P5-T1y-stub-ensure_reader_threads_stopped.diff, not in my commit): results id 0000000294 (full, 270 passed, 1 failed). The one failure is `test_g45_launch_time.py::test_tm2_event_time_is_not_above_the_host_cross_check_for_every_timed_launch` (10-12 `_soa_gather_kernel` launches with event time 0.3-1 ms above the host cross-check). It is not caused by this change: with the old `end_execute` body put back temporarily, `-k tm2` fails the same way (0000000296, no --task); `-k tm2` on the new code also fails (0000000295). The test passed in 0000000274 (e605a6e7, other worktree, earlier). Likely GPU/host clock jitter on the shared machine, but I did not establish the cause; the conductor should judge (attempt budget: signature 45a97186bda5 seen 2 of 3).
- `stream --gpu -k g54_looped`: results id 0000000297, 16 passed (SK4 included).
- B4b2 reference probe (`tools/probe_reader_refs.py`, copy of orchestra/archive/P5-B4b-probe_reader_refs.py): set not reachable from registry entries or finalizer box; after del + gc: set dead, staging buffers dead, thread dead, registry empty, no reader thread alive; RSS 2603.8 MB run -> 2491.7 MB after drop. (The staging buffers are reachable from the registry entry through its Thread args, as D-212 intends.)

**g54 run (0000000297).** Threads per day: 1 `parcels-kelp-prefetch` thread by construction, started at day 1 and never restarted (the test does not sample threads; I did not add instrumentation). RSS by day: baseline B = 4550291456 B (median of days 10-12), slope 123058 B/day (fitted rise 3.57 MB over days 10-32), max drift from baseline 23.7 MB, max drift 59.8 MB. SK4 passed. The conductor runs the 5/5 SK4 A/B.

Cost: 106,080 subagent tokens, 96 tool uses, 5,478 s (recorded by conductor). Agent stopped at its 80-turn limit before its hand-back; commit 4b252892 and this section were complete.
