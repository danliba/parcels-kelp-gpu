# P5X-I1 report — integration-engineer — case 2 driver: explicit per-part timing split

Brief: orchestra/briefs/P5X-I1-integration-engineer-case2-split.md (D-236).
Status: done. Branch p5x-i1-case2-split, commit 436ce43f (from main 5ebf00f3); bench/case2.py, bench/test_case2_driver.py,
bench/README.md. No GPU run; nothing outside the allowed files.
Cost: 146,210 tokens, 79 tool uses, 1,304 s. Attempt 1 of 3.

## Tests
`orchestra/bin/lock.py machine --exclusive -- orchestra/bin/run python -m pytest bench -q`: 94 passed in 22 s (664 s lock
wait behind the gates). 18 new no-GPU tests in bench/test_case2_driver.py: bucket accounting on a fake set with a fake
clock (nested h2d counted once; per call buckets + other_s == execute_s within 1e-9, other_s >= 0); calls between
executes and setup; missing function -> null bucket with note (also nothing present); wrapper restore; reader thread
counted as background; flags off -> no install, no split / profile / fork_commit key, a pre-change Namespace works;
--split / --profile refused (exit 2) for cpu, kelp, wyatt, stock, and --split with --profile, plus CLI exit code;
two-checkout command and JSON commits; launch_detail sums; soak.py reuse.

## Wrapped functions (SPLIT_TARGETS, prefix `parcels.`)
- pw5_tables: `gpu.cuda._parity.PW5Tables.__init__` (holds the `_pw5_node_kernel` / `_pw5_elem_kernel` launches and sync).
- row_slots_rebuild: `kelp.run._run._row_slots`, `_finish_plain_call`, `_KelpRun.rebuild_map`, `_KelpRun.lookup`;
  `split.per_call[i].functions` gives calls and seconds per function (the bucket includes all of `_finish_plain_call`;
  read `functions` for the rebuild question).
- field_load_transfer: `gpu.device._device._GpuSet.prepare_step`, `.h2d`, `.d2h`, `.upload_setup`, `._timed_transfer`;
  `read_record_host` (reader thread) reported only as `detail.reader_reads` / `reader_read_s`, not subtracted.
- compile: `_GpuSet._record_launch` (a compiling launch's interval); `detail.jit_s_new` from `kelp_launch_stats`.
- step_loop: marker `kelp.run._run._one_step_gpu`; first step start to last step end minus named calls; CUDA-event sums
  in `detail` (`step_kernel_event_s`, `copy_stream_event_s`, `soa_transfer_event_s`), not subtracted.
- output: `_core.particlefile.ParticleFile.__init__`, `.write`, `.close`; `gpu.stream._stream.kelp_write`, `check_error`.
- call_entry_exit: window start to first step plus last step to window end, minus named calls and the `_setup` scope.
- `kelp.run._run._setup` reported as `detail.k3_setup_s` (not a bucket; its unnamed part goes to `other`).
- other = execute_s minus all buckets.
Rules (README and `split.method.rules`): outermost wins (nested wrapped calls counted, not timed), except compile, which
is cut out of its container; `split.setup` = calls before the first execute; `per_call[i].outside_execute_before` = calls
between executes (e.g. the daily ParticleFile open); probe warm-up lands in setup.
JSON (flags on only): `split` {per_call, setup, totals, method, null_buckets}, `profile`, `fork_commit`, `fork_dirty`,
`src_checkout`, `bench_checkout`, `split_requested`, `profile_requested`; `environment.fork_commit` = src checkout's.
--profile: pyinstrument around the execute calls, reusing soak.py's PROFILE_INTERVAL_S, finish_profile, categorize_profile.

## Two-checkout invocation
New `--src-repo <S>`: worker launcher `<S>/orchestra/bin/run` and cwd from the src checkout; lock.py and case2.py from the
driver checkout; NUMBA_CACHE_DIR = `<S>/.numba_cache` when S is not the driver checkout and `--jit-cache default`.
From S (cwd S): `orchestra/bin/run python <D>/bench/case2.py run --split --src-repo <S> --build gpu --layout a --n <N>
--release-file <F> --out-dir <O> --json-dir <J> [--tag ...]`. Check `worker.parcels_file` points into `<S>/src`. The
worker command takes the locks. `--profile` separately (with --split: exit 2).

## Caveats
Not verified against real src; 4e8eb57e may lack some targets (e.g. PW5Tables, _record_launch) -> null bucket with note.
orchestra/bin/run takes the python env from the main checkout's .pixi (shared git common dir). About 6 perf_counter pairs
per step of overhead. --profile also refused for non-gpu builds (engineer's choice). No test edited.
