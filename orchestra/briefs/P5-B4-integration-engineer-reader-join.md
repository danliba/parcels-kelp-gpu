# P5-B4 — integration-engineer (sonnet, medium) — join the RT4 reader thread at the end of a set's life (D-212)

**Defect.** orchestra/reports/P5-T4m-test-engineer.md, section "P5-T4m3": `_GpuSet.begin_execute`
(src/parcels/gpu/device/_device.py ~l. 594-608) starts the daemon `parcels-kelp-prefetch` thread holding the pinned
staging buffers (`_alloc_staging` ~l. 447-450); `end_execute` (~l. 610-615) only sets stop and queues None;
`_reader_loop` (~l. 340-354) finishes an in-flight read; src/parcels/kelp/run/_run.py (~l. 1282-1286) never joins; no
join / __del__ / weakref.finalize. After `del pset; gc.collect()` a `numba.cuda.close()` (CX5) frees the pinned memory
while the thread may still copy into it (_device.py:289) -> segfault.
**Goal.** At the end of a set's life (its GPU state / run object collected, or interpreter exit) the reader thread is
stopped and joined (bounded; a read in flight completes first), before its staging buffers can be released, so that
CX5's "cuda.close() after the set is gone" is safe. Suggested: weakref.finalize on the object owning the thread and the
staging buffers that signals stop and joins with a timeout (log a WARNING naming the thread if the join times out).
Do NOT join at end_execute (RT3's lookahead must survive into the next execute call, by design) unless you show it is
equivalent. No change to what is read, when, into which buffer, the queue protocol, results, or any public name.
**Files to read.** MERGE_SPEC v1.50 RT3, RT4, v1.47 CX5, DM6, AS4 (grep "^| RT3", "^| RT4", "^| CX5"); the two src
files above; src/parcels/gpu/cuda/_context.py (retire hook, D-138 notes); tests/contract/gpu/test_g42_prefetch.py and
_g42lib.py (RT4 tests); tests/contract/stream/conftest.py, _streamlib.py (how tests close).
**Files you may write.** src/parcels/gpu/device/_device.py, src/parcels/kelp/run/_run.py (not interfaces.py).
**Tests that must pass on your branch** (`--task P5-B4`, prefix `ORCHESTRA_LOCK_TIMEOUT=21600`; suites take their locks):
gpu `--gpu` (all), runloop (all except the 57 + 1 frozen P5b G3.1b tests failing by "unknown key lifetime_s" / no
field), kelpstep (all except G2.3c's speed test), output, harness. The stream suite on main is broken by D-210 until the
test edits land; the conductor runs the full stream proof on your branch + those edits.
**Attempt budget.** 5 per signature. **Dependencies.** main fe1fb3b1. **Out of scope.** tests, contracts, PW changes.
**Rules.** One command per Bash call; Write / Edit only; Python via orchestra/bin/run; never kill; a refused command:
stop and report. Commit on your branch, no co-author trailers.
**Report.** section 8 (branch, commit, the change, why it is result-neutral and safe at interpreter exit, suites).
Saved as orchestra/reports/P5-B4-integration-engineer.md.
