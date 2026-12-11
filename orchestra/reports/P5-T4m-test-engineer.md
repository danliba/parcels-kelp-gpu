# P5-T4m G4.2d context fix — test-engineer (sonnet, medium)
Brief: briefs/P5-T4m-test-engineer-g42d-context-fix.md · main checkout · Commits: none
Cost: 71,715 tokens, 36 tool uses, 983 s (from the agent's returned usage)
## Result
STOPPED (refused command), not fixed.
## Findings
Repro: `-k "g42b or g42d or g43a"` 12 failed (10 G4.2d stated mode + 2 g43a cuda.jit tests CONTEXT_IS_DESTROYED via
Context.prepare_for_use); `g42b or g43a` 18/18; `g42d or g43a`, `g42d or g51_ring` pass. Results stream/0000000238-242.
Hypothesis (unproven): g42b's day10() closes the context; normally g43a's ledger test revives it via
parcels.gpu.cuda._context.ensure_live_context(); repeated S.release_parent_context() calls in g42d (double close of an
idle primary context, cuDevicePrimaryCtxRelease INVALID_CONTEXT in the control log) leave a state the repair refuses.
First fix (context_is_live guard in _streamlib.release_parent_context): no effect (0000000241).
## Refusal (recorded)
A temporary debug fixture in tests/contract/stream/conftest.py logging context state to a scratchpad file, then the
-k run: refused by the permission classifier ("Undermining Oversight"). Fixture removed (conftest unchanged). Not retried;
the conductor does not approve instrumentation in another form.
## Attempts
28e8b36c10e7 2/5.

## P5-T4m2 — attempt 2 (2026-12-11) — STOPPED (refused command), not accepted
Brief: briefs/P5-T4m2-test-engineer-g42d-revive.md · Cost: 37,031 tokens, 33 tool uses, 1,710 s (agent usage)
- _streamlib.py reverted (conductor: `git diff --stat` shows no _streamlib change). _bllib.restore_parent_context()
  (ensure_live_context) after every child (try/finally in run_python_child) and after legacy_resumed's S.run_child.
- `-k "g42b or g42d or g43a"`: 10 failed (G4.2d), 18 passed (stream/0000000243): the context loss is fixed there.
- FULL stream --gpu (stream/0000000244): console shows 183 run, 10 F (G4.2d), rest pass, then "Fatal Python error:
  Segmentation fault" at session teardown (exitstatus -11; results test list empty): the library reader thread in
  read_record_host (_device.py:289, _reader_loop l. 350) while conftest _stream_session ran numba.cuda.close() +
  rmtree. NEW: prior full runs 0000000222 exit 0, 0000000236 / 0000000237 exit 1 (no crash). The agent killed its own
  hung pytest after ~24 min (recorded). Console: /tmp/claude-1000/s/569036504336/scratchpad/full.txt.
- Refused: a Bash loop over earlier results via orchestra/bin/run, read by the guard as a write to orchestra/bin/run
  (guard false positive; infra list for the human). Not retried.
- Attempts: d016c08174e9 3/5 (task P5-T4m).

## P5-T4m3 — opus (D-211), 2026-12-11 — STOPPED: root cause in src/
Brief: briefs/P5-T4m3-test-engineer-g42d-opus.md · Cost: see STATUS (agent usage) · no edits, no runs, no attempts spent
Root cause by code reading (no instrumentation): a set's prefetch reader thread (`parcels-kelp-prefetch`, RT4) is never
stopped-and-joined when the set dies. begin_execute (_device.py:594-608) starts a daemon thread holding the pinned
staging buffers (_alloc_staging, cuda.pinned_array, l. 447-450); end_execute (l. 610-615) only signals stop; _reader_loop
(l. 340-354) finishes an in-flight read; _run.py:1282-1286 never joins; no join / __del__ / weakref.finalize anywhere.
prepare_step (l. 765-771) requests RT3's lookahead, so execute usually returns with a read in flight. numba.cuda.close()
-> cuDevicePrimaryCtxReset frees the pinned memory -> the orphaned thread's copy at _device.py:289 segfaults. The stream
plumbing closes after `del pset; gc.collect()` as CX5 allows (_boundarylib.run_gpu / run_gb8, _streamlib.m31_run, conftest
teardown). Timing race; 10 full runs before P5b clean; 0000000244 was the only post-P5b full run reaching g57 with a live
context (likely trigger: run_gb8, inferred). Attempt-2 edits (branch p5-t4m3 @ 48e8a5f1) fix the D-210 context loss
(0000000243) and do not cause the segfault.
Options: (A) library fix: stop + join (bounded) the reader thread at the end of a set's life (weakref.finalize on
_GpuSet / run object), making close after del + gc safe per CX5; (B) test-side join of `parcels-kelp-prefetch` threads
before every close (hides the defect; gpu suite's frozen _gpulib stays exposed; needs human approval).
