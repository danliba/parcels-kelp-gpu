# P5X-I1 — integration-engineer — case 2 driver: explicit per-part timing split (human request 2026-12-13, D-236)

**Goal.** Between 4e8eb57e (pre-tuning) and eebdf70c (after tuning) the fork GPU's case 2 execute time grew at small N
(layout (a): 10k 27.67 -> 108.86 s, 100k 79.28 -> 183.17 s) while the step-loop metric improved and 1M / 2M got faster.
The human wants the timing split explicitly into named parts so the part that grew can be identified. Add an opt-in
split to bench/case2.py's fork_gpu worker. A perf-runner runs it later (P5X-P1); you run no GPU timing.

**Design.**
1. `case2.py run ... --split` (default off; passed to the worker; fork_gpu only, refused with exit 2 for other builds).
   Per execute call (the driver makes one per simulated day) and in setup, add perf_counter time to named buckets with
   the existing `_timed` wrapper mechanism (no change to src/). Buckets (find the exact functions; starting points):
   - `pw5_tables`: the PW5 per-cell table build (`parcels.gpu.cuda` `build_step_mesh` / the `_pw5_node_kernel` and
     `_pw5_elem_kernel` launches in `_parity.py`; expected once per particle set — record per call, so a repeat shows);
   - `row_slots_rebuild` (R-013 path): `_row_slots`, the row -> slot cache rebuild / lookup and `_finish_plain_call` in
     `src/parcels/kelp/run/_run.py` (record calls and time; case 2 runs no lifetime kernel, so expect zero rebuilds —
     report what is measured);
   - `field_load_transfer`: record reads (reader thread / prefetch handshake, `prepare_step`-level waits), H2D uploads
     (`_timed_transfer` and the copy-stream events case2.py already sums);
   - `compile`: JIT / first-launch compilation (the existing `jit_s` and K3 fields, plus any compile inside each call);
   - `step_loop`: the step kernels (the existing CUDA-event sums) and the host time of the per-step loop;
   - `output`: ParticleFile open / write / close per call (the driver opens one file per day);
   - `call_entry_exit`: time from execute() entry to the first step and from the last step to return (per-call fixed
     cost: set-up / tear-down of the call, reader thread wake / idle (RT4), syncs);
   - `other` = execute time minus the named buckets (no double counting: name nested calls once, outermost wins,
     documented in the README).
   JSON: `split.per_call` (list of dicts, one per execute call, with `execute_s` and each bucket's seconds and call
   counts), `split.setup` (same buckets in setup), `split.totals`, `split.method` (the exact wrapped function list).
2. The driver must also run against an older src: when run with `orchestra/bin/run` from a checkout of 4e8eb57e (that
   checkout's src/) but this branch's bench/case2.py given by absolute path, a function missing in that src gives a
   null bucket with a note, never an error. Record both `fork_commit` (the src checkout) and `bench_commit` (the
   driver's own checkout) in the JSON, plus `bench_dirty`. Say in the report exactly how the perf-runner must invoke it
   (working directory, run wrapper, paths) so that src comes from one checkout and the driver from another.
3. `--profile` (default off): pyinstrument around the execute calls as in soak.py (reuse its categorize_profile by
   import if that works cleanly, else copy with a comment); writes profile.txt / .pyisession in the out-dir and a
   `profile` block in the JSON. Not to be combined with timing runs (the perf-runner runs it separately).
4. With both flags off the JSON and the timings are unchanged (no new key, no wrapper installed).

**Files to read.** bench/case2.py, bench/soak.py (profile part), bench/README.md, bench/test_case2_driver.py,
src/parcels/kelp/run/_run.py, src/parcels/gpu/device/_device.py, src/parcels/gpu/cuda/_parity.py (read only).
**Files you may write.** bench/case2.py, bench/test_case2_driver.py, bench/README.md (case 2 section). No src/, tests/.
**Contract sections.** MERGE_SPEC SB1 / HD2 (host work names), BL5 / R-013 (orchestra/RISKS.md), PW5; report only, no gate.
**Tests that must pass.** `orchestra/bin/run python -m pytest bench -q` (all). New no-GPU tests: flags off -> no `split`
/ `profile` key and no wrapper installed; bucket accounting on a fake set (nested calls counted once, `other` >= 0 and
buckets + other == execute_s per call within 1e-9 s); missing function -> null bucket with a note; non-gpu build +
`--split` -> exit 2. No GPU runs.
**Attempt budget.** 3. **Dependencies.** main at 707df890 or later (bench as merged by P5X-W1, fd871ca8).
**Branch.** p5x-i1-case2-split from main. **Out of scope.** Any src/ change or fix; tuning; choosing the cause.
**Rules.** Write / Edit tools only for files (no heredocs, sed, patch scripts); one command per Bash call (no pipes, `&&`,
`cd`); Python via orchestra/bin/run; a refused command: stop and report. Commit on your branch, no co-author trailers.
**Report.** Final message = section 8 report (branch, commit, wrapped function list per bucket, invocation for the
two-checkout run, test count); saved by the conductor as orchestra/reports/P5X-I1-integration-engineer.md.
