# bench/: benchmark case 1 harness (P2b-T4, gate G0.3)

Case: W10 (10 real days, 2013-10-01..10-11, derived p0 forcing/w10 + Peru mesh), dt 1200 s (720 steps), RK4 3-D, output
every 4 h, particle counts 1k, 10k, 100k, 1M, 2M. Release: 30 points drawn by the D-021 rule (seed 20131001, 300 m),
N particles round-robin on the 30 points (`release.py`, logic copied from `oracle/golden_release_set.py`).
One release file per N is written to `/home/danliba/bench-runs/<contender>/<N>/release_<N>.txt`.

Files: `bench.py` (driver: `run`, `sweep`), `worker.py` (one run inside the contender's env), `release.py`.

## Contenders

| name | env / launcher | threads | setup |
|---|---|---|---|
| `parcels_stock` | oracle, `orchestra/bin/run-oracle` | NUMBA/OMP/MKL/OPENBLAS = 1 | as `oracle/golden_parcels.py` (`AdvectionRK4_3D` + delete-on-error kernel) |
| `kelp` | oracle, `orchestra/bin/run-oracle` | NUMBA_NUM_THREADS = nproc (6) | as `oracle/golden_kelp.py` (`run_tracking`, output_freq 12) |
| `fork_cpu` | default env, `orchestra/bin/run` | defaults (not forced) | as `tests/contract/kelpstep/scripts/golden_parcels_kelp.py` (`AdvectionRK4_3D_KELP` + delete-on-error); wired, smoke-tested, NOT swept by G0.3 |
| `fork_gpu` | default env, `orchestra/bin/run`; `PARCELS_KELP_DEVICE=cuda` (set by bench.py, with `PARCELS_KELP_CAPACITY` = ceil(1.25 N) for N > 2.0 M; default capacity 2.5 M otherwise) | defaults | `AdvectionRK4_3D_KELP` as fork_cpu, on the GPU build (P4-I1b); worker command under the machine lock (exclusive), then the gpu lock (CX4) |

## Commands for the perf-runner (P2b-T8)

Run from the repo checkout root. The driver itself is plain Python (default env); the worker command is wrapped in
`orchestra/bin/lock.py machine --exclusive --` plus `timeout -s KILL <wall limit>`.

    JD=/home/danliba/parcels-gpu/orchestra/perf/P2b
    # one pair
    orchestra/bin/run python bench/bench.py run --contender parcels_stock --n 100000 --json-dir $JD
    # the sweep of one contender (1k,10k,100k,1M,2M; stops at the first N that exceeds --wall-limit-s (default 7200),
    # is killed / OOM, or fails; then run the next contender)
    orchestra/bin/run python bench/bench.py sweep --contender parcels_stock --json-dir $JD
    orchestra/bin/run python bench/bench.py sweep --contender kelp --json-dir $JD
    # smoke (what T4 ran): --days 1, 1k
    orchestra/bin/run python bench/bench.py run --contender kelp --n 1000 --days 1 --json-dir <dir>

Options: `--days` (default 10), `--wall-limit-s`, `--counts` (sweep). Do a throw-away 1k / 1-day run of each contender first
so the numba cache is warm (the persistent caches are `.numba_cache_oracle` in the main checkout and `.numba_cache` in this
worktree; a worktree-local cache means fork_cpu recompiles in a new worktree).

Outputs: `<json-dir>/<contender>_<N>.json`; trajectories, `run.log`, `worker.json`, `deletions.csv` (Parcels contenders),
`kelp_config.yaml` under `/home/danliba/bench-runs/<contender>/<N>/`. Re-running a pair overwrites it.

JSON fields: `wall_total_s` (driver, from launch incl. imports, excl. nothing; includes any lock wait), `import_s`, `setup_s`,
`execute_s`, `output_s`, `ns_per_particle_step` = `execute_s` x 1e9 / (N x n_steps), `peak_rss_kb`/`peak_rss_gb`, `n_alive`,
`n_deleted`, `exit_code`, `status` (`ok`, `timeout_or_killed`, `error`), `thread_env`, `environment` (CPU model, governor
or "not readable", nproc, memory limit, kernel, fork commit + dirty flag, lock statement), `worker.versions` (package
versions of the env the contender ran in).

### Measurement caveats (read before interpreting)

- Stock Parcels / fork_cpu: `setup_s` = fieldset + particle set + file object; `execute_s` = `pset.execute` including the
  parquet writes (not separable without patching), so `output_s` is null. Deleted = particles caught by the delete-on-error
  kernel; alive = N - deleted.
- KELP: `run_tracking` does mesh/forcing load, stepping and NetCDF streaming in one call; `execute_s` is the whole call
  (setup_s, output_s null). It has a fixed cost of several seconds (at 1k / 1 day it is most of the time), so ns per
  particle-step at small N is NOT comparable with the stock figure; use the large N. Alive = status flag 1 at the last output time.
- `peak_rss` is `getrusage(RUSAGE_CHILDREN).ru_maxrss`, the largest single descendant. The runs are single-process
  (numba threads), so this is the process-tree peak. `timeout_or_killed` covers the wall limit (exit 137) and an OOM kill
  (also 137 / -9): read `run.log` and `dmesg` to tell them apart.
- Package versions of the fork run are the default env's; the fork `parcels` has no dist metadata (version `unknown`), the
  fork commit in `environment.fork_commit` identifies it. The governor and `.wslconfig` are not readable here (WSL2); the
  JSON then records MemTotal / SwapTotal. Current host (D-098, WSL settings final, human 2026-11-29): `free -g` Mem 11 GiB,
  Swap 3 GiB; MemTotal 12,545,265,664 B, SwapTotal 3,221,225,472 B. (The P2b runs were on an earlier ~7.9 GB RAM / 2 GB swap
  host, MemTotal 8.09 GB / SwapTotal 2.1 GB.)

## Timing clock (D-098)

Every duration and interval in bench.py and worker.py uses `time.perf_counter()` (import_s, setup_s, execute_s, wall_total_s,
worker_wall_s); a cross-process interval would use `time.monotonic()`. Wall-clock (`time.time()`) is never subtracted: audit
A7-2 found WSL clock steps. The only wall-clock value is the label `started_utc` in worker.json. The env block carries
`clock: "perf_counter"` to tell new results from older ones (which have no `clock` field); `worker_start` is now a monotonic stamp.

## Memory note (measured on the earlier ~7.9 GB RAM / 2 GB swap host, P2b; current host 11 GiB / 3 GiB)

Measured on the earlier host at 1k particles, 1 day (peak RSS): parcels_stock 2.36 GB, kelp 1.49 GB, fork_cpu 3.44 GB. These are almost entirely
the fixed cost (forcing and mesh held in memory; stock fills NaN and converts 11 days of U, V, W; the fork also loads the
mesh), so the per-particle slope is NOT measured by the smoke runs. Only 1k runs were allowed. Estimates below were made for the old ~7 GB host and are not re-derived for the current one (assumptions, to be
replaced by the first sweep points): stock Parcels keeps per-particle arrays plus parquet buffers, roughly 1-2 KB per
particle, so 1M gives about 3.5-4.5 GB (ok) and 2M about 5-7 GB (likely to exceed or thrash the ~7 GB limit);
KELP streams output, roughly 0.2-0.5 KB per particle, so even 2M should fit (about 2-2.5 GB); fork_cpu starts at 3.4 GB, so
about 1M or more is at risk. The sweep records an OOM / kill and moves on. Run the sweep with nothing else on the machine.

## fork_gpu (G4.6, MERGE_SPEC v1.61 BR2-BR4; P4-I1b)

Run `bench.py run --contender fork_gpu --n N --json-dir D [--days 1] [--jit-cache cold|warm]` through the run wrapper, and
`bench.py crossover --json-dir D` for the CPU / GPU crossover N (smallest N where fork_gpu `execute_s` is below fork_cpu's and below KELP's).
`--jit-cache cold` uses an empty numba cache directory, `warm` a persistent one (run once first): separate processes (SU1).

Extra JSON fields (all durations perf_counter): `k3_setup_s`, `setup_split_s` {config, mesh_conversion, host_step_mesh, plan, allocations,
static_upload} (the functions are wrapped in the worker), `jit_s`, `first_record_s` (host wait of step 0: both cold loads incl. the W kernel),
`execute_s` (whole call incl. K3, JIT, parquet writes, as the other contenders), `output_s` (ParticleFile.write timed), `execute_loop_s` and
`ns_per_particle_step_loop` (execute minus K3, first record and JIT), `kernel_time`, `copy_stream`, `prefetch`, `ledger`, `device_wide`
(baseline after context creation, minimum of a 0.25 s paced sampler, after-run, nvidia-smi before the context), `plan`,
`listed_not_evaluated_fraction` (at the END of the run, not a per-step mean). `environment.gpu` holds the BR4 GPU block and
`environment.agents` the Phase 4 BUILD tasks (task, agent, model class from the brief headings; `model_id` is null because no task report records one).

## wyatt_gpu (P4-W2; D-147, D-153, D-154)

Wyatt Sieminski's Parcels fork (read-only clone /home/danliba/parcels-wyatt, commit bc714add, on PYTHONPATH; no CuPy), in its own
environment /home/danliba/parcels-wyatt-env (python 3.12, torch 2.14.1+cu126 pinned in its pixi.toml, pixi.lock kept there).
`bench.py` launches the worker with that environment's own python (`.pixi/envs/default/bin/python`), under the machine lock
(exclusive) and the gpu lock like fork_gpu. Run: `bench.py run --contender wyatt_gpu --n N --json-dir D [--days 1]`.

Thin adapter (`worker.py run_wyatt_gpu`, no fork code copied): case 1 built as the stock path (nemo_to_sgrid,
from_sgrid_conventions, ParticleFile every 4 h, AdvectionRK4_3D + an array-API DeleteOnError, dt 1200 s), then
`fieldset.to_windowed_arrays(torch, device="cuda", prefetcher=NoPrefetcher)`; `torch.cuda.synchronize()` before every timed
boundary; perf_counter only. JSON: `worker.prefetcher`, `worker.vram` (torch max_memory_allocated / max_memory_reserved),
`worker.versions` (torch, torch_cuda, device_name, fork_sha), `environment.fork_commit` (the fork's SHA). Not like for like with
fork_gpu: stock interpolation scheme, eager torch ops, float32 / float64 per the fork's defaults.

## case2.py --build stock (P5-W2; D-193)

**A first view on uncorrected W (continuity + residual), not official (D-250, D-251).**

Stock Parcels (oracle env via `orchestra/bin/run-oracle`, 1 core: NUMBA / OMP / MKL / OPENBLAS threads = 1, `PARCELS_KELP_*`
removed), `AdvectionRK4_3D`, case 2 from the BC5 release file (per-particle release_t passed as the ParticleSet `t`, which stock
supports), M31 fieldset built as case 1 builds it (U, V, W from the files), one execute over `--days`, output every 4 h, dt 1200 s.
Machine lock exclusive, no gpu lock. Contender id `parcels_stock`; JSON `case2_parcels_stock_<layout>_<N>.json`.
Run: `orchestra/bin/run python bench/case2.py run --build stock --layout a --n N --release-file F --out-dir D --json-dir J [--days 1]`.

Only code 60 (ErrorOutOfBounds, R-011) is deleted. Code 52 (GridSearchingError, R-007) is never deleted or worked around: the worker
records `status: error_grid_edge` with `grid_edge` (particle id, x, y, z, t, step) and ends cleanly; the driver JSON carries the same
status (exit 1). `particle_steps_released` = sum over released of floor((T - release_t)/dt) (WY's basis). `not_matched_vs_bc1`
lists R-010 (scheme), R-011 and the rest. `precheck_layout_a`: rows (94 per particle), bytes (28 B/row), particle-steps (1116 per
particle) and time from the run's own ns per released particle-step, for N = 1k, 10k, 100k, 1M. `--probe` / `--cold-read` are
refused (exit 2). Tests: `bench/test_case2_stock.py` (no oracle run).

## soak.py (G5.8, MERGE_SPEC v1.73 SK1-SK9, D-191; P5-I3)

**A first view on uncorrected W (continuity + residual), not official (D-250, D-251).**

`orchestra/bin/run python bench/soak.py run --out-dir <dir> --json-dir <dir> [--days N --r R --lifetime-s S] [--wall-limit-s 21600] [--tag t] [--precheck-only]`.
Defaults are the G5.8 run (100 days, R = 66,000, lifetime 2,505,600 s); the other three options are for smokes, and a run with any of them changed is marked
`"scaled": true` in the JSON. The driver first prints SK9's precheck (disk, host memory, GPU time from the case 2 rates and from the 175-500 ns band) and exits
4 if disk or memory is short. It then runs `lock.py machine --exclusive -- lock.py gpu -- timeout -- run python soak.py chain`. The chain runs the worker (one
process: SK1, SK2 capacity, per-day SK3 / SK4 / SK5 / SK8 fields, JSON rewritten after every day boundary), then, after the worker has exited, the SK6 resume
children (checkpoint at day 30.5 -> 2 days -> day 32.5; 61.5 -> 63.5), then compares the state dumps per id and the overlapping output files bitwise. SK6 is
"not run" for `--days` < 33 (second pair: < 64). SK4 is D-191's soak reading (B = median RSS(29..31), max part and 71·s over days 29..100, flags only); it is
"not evaluable" below 31 days. Output: `<json-dir>/soak_gpu_<days>d[_tag].json` (`result.worker.samples` has every per-day field, `result.analysis` the SK3-SK5
and SK4 readings, `result.sk6` the restart comparisons, `result.flags` the flags for the human). Tests (no GPU): `bench/test_soak.py`.

### `--profile`: host-time profile (P5-I6, PW9 input)

`soak.py run ... --profile` (default off) is passed to the worker only; the SK6 resume children are never profiled, and without the flag the worker JSON has no
`profile` key. The worker wraps each execute segment (not setup, checkpoints or dumps) in one pyinstrument `Profiler(interval=0.001, async_mode="disabled")`
(start / stop per segment, the sessions combine), and writes `<out-dir>/profile.pyisession`, `profile.txt` (text, show_all off, unicode off) and `profile.html`.
Only the main thread is sampled (the async writer and the prefetch reader threads are not; their cost shows up as waits in the main thread). The profiler's own
overhead is inside the segment wall times, so compare the profiled run's `execute_s` with an unprofiled one before reading absolute numbers. The per-day wall
split (SK8 fields) and the CUDA-event kernel time per day are unchanged.

`result.worker.profile` holds `total_s` (sampled host time), `host_s_per_step`, `categories` (per category `time_s`, `share` of the total, `gpu_wait_inside_s`,
`by_match` = seconds per matching rule), `other_top` (the 15 frames with most self time among the unclaimed ones), `share_sum` (1), `files`, `matches` (the rule list
below) and `category_names`. Matching walks down the frame tree from the root; the first frame on a path that matches a rule claims its category, so no time is
counted twice. Rule mode `subtree`: the frame's whole time; mode `self`: only its own self time, its children are matched on their own. A rule matches the function
name, a path suffix, and (for `_timed_transfer`) the presence or absence of an ancestor function. `gpu_wait_inside_s` is the time of `synchronize` / launch frames inside
a claimed subtree (for example the compute-stream wait at the start of a subset D2H), so a category that looks expensive but is mostly waiting for the kernel shows it.

| cat | key | matches (function in file; `[self]` = own self time only) |
|---|---|---|
| a | user_kernel_round_trip | `Lifetime` (soak.py); `_timed_transfer` (device/_device.py) when not under `_one_step_gpu` (the subset D2H / H2D of HD2 (iv)); `_mask` (run/_run.py); `__getitem__`, `remove_indices` (_core/particleset.py); `advance_parcels_t[self]`, `_execute_kelp[self]` (run/_run.py: the per-step loop's own lines around the user kernels; the plain path skips them) |
| b | id_slot_map | `_row_slots[self]`, `lookup`, `rebuild_map` (run/_run.py) |
| c | queue_membership | `mark_queued`, `is_queued` (run/_run.py); `kelp_output_codes[self]` (io/_io.py) |
| d | release_write | `_release_write[self]`, `release_into_soa` (run/_run.py); `_timed_transfer` under `_one_step_gpu` (release / sweep / activation H2D); `_one_step_gpu[self]` (pending list and activation bookkeeping) |
| e | output_writes | `write[self]`, `_to_write_particles`, `close` (_core/particlefile.py); `kelp_write`, `check_error` (stream/_stream.py) |
| f | room_sweeps | `free_retired` (io/_io.py) |
| g | record_loads_prefetch | `prepare_step` (device/_device.py): poll, accept, reader wait, lookahead request |
| h | gpu_launch_wait | `launch_step`, `_resolve_launches`, `launch_stats` (device/_device.py); `device_step`, `synchronize` (any file), when not already inside a category above |
| i | other | self time of every other frame; the top 15 by self time are listed |

Known limits: the sweep H2D and the release H2D are one frame (`_timed_transfer` under `_one_step_gpu`), so (d) includes the sweep upload and (f) only the host-side
`free_retired`; the full-column D2H at the end of each execute call (HD2 (vi)) is not claimed and shows in (i) as `d2h` / `soa_to_host`. If `other_top` shows a
frame that belongs in a category, add a rule to `PROFILE_RULES` (bench/soak.py) and re-run `categorize_profile` on the saved `profile.pyisession` (no GPU needed).

## parity_case2.py (BC10)

`orchestra/bin/run python bench/parity_case2.py --gpu-dir <run dir> --cpu-dir <run dir> --out <json> [--md <md>] [--gpu-json <run json> --cpu-json <run json>]`
compares `state_day01/10/30.npz` of a GPU and a CPU case 2 run per particle_id: h and v separations (median, p95, max) of
particles ALIVE (code 1) on both, bit-identical count, code agreement and disagreement ids, matched / unmatched counts, each
statistic against the P5.G5.6 parity_report thresholds (reported only, exit code 0), and BC9 counts side by side when the run
JSONs are given. Tests: `bench/test_parity_case2.py`.

## profile_g59.py (G5.9, MERGE_SPEC v1.76 PW1; P5-I2)

**A first view on uncorrected W (continuity + residual), not official (D-250, D-251).**

One process per (layout, N), BC13 probe configuration through case2.py's probe worker (imported, case2.py unchanged), under the machine
(exclusive) and gpu locks. The release file is the BC5 file of that layout (the first N starts are used):

`orchestra/bin/run python bench/profile_g59.py run --layout a|b --n N --release-file <release_layout_L_M.npz> --out-dir D --json-dir J`

Writes `J/g59_profile_<layout>_<N>.json`: `profile.timing` (CUDA-event step-kernel time per step, execute per step, SB1 = execute per step
minus kernel event time per step), `profile.step_kernel_attributes` (numba-cuda `get_regs_per_thread`, `get_local_mem_per_thread`,
`get_shared_mem_per_block`, `get_max_threads_per_block`, `get_const_mem_size` on the production dispatcher from
`parcels.gpu.cuda.interfaces.device_kernels()`, occupancy at block 128, the f64 PTX counts from `inspect_asm`), `profile.float64_share`
(n64, R64 from the device SM count, a stated f64-units-per-SM table and the nvidia-smi SM clock sampled only while the step kernel runs, utilization >= 50 % with a stated fallback; the max SM clock is reported, the clock is flagged `suspect` when its median is below half the max, and a share lower bound > 1 is flagged `valid: false`; lower bounds),
`profile.bytes_per_particle_step` (SoA columns by role from the kernel's AST and the SoA dtypes, stencil record reads, implied bandwidth vs
peak = 2 x memory clock x bus width / 8), `profile.listed_not_evaluated_fraction`, `environment` (BR4), `bench_commit`, `bench_dirty`.
The PTX is also written to `<out-dir>/step_kernel.ptx`. Tests: `bench/test_profile_g59.py` (no GPU).

Note: case2.py's own `execute_loop_s` and `sb1_host_outside_kernels_s_per_step` (under `profile.case2_worker`) can be negative in probe mode. That is a
case2.py issue, not fixed here (D-189 window). Quote the tool's own `profile.timing` section (`host_outside_kernels_s_per_step_SB1`, execute and
kernel event times per step), not those fields.

## identity_case2.py (D-196)

`orchestra/bin/run python bench/identity_case2.py --ref-dir <run dir> --cand-dir <run dir> --out <json> [--md <md>]`
compares two case 2 run directories bitwise: `state_day01.npz` / `state_day10.npz` per particle_id (every field, raw bytes
viewed as integers so NaN payloads count; the same set of ids) and every `traj_day*.parquet` row for row, all columns (row
order counts). The JSON gives, per field and day, the number of differing ids, the first 20 differing ids with both values,
and a verdict `identical` / `differs`. Exit code 0 when identical, 1 otherwise (a gate helper). No GPU. Tests:
`bench/test_identity_case2.py`.

## case2.py --split / --profile (P5X-I1; D-236; report only, no gate)

`--split` (fork_gpu only, default off; other builds exit 2) installs the `_timed`-style wrappers of `SPLIT_TARGETS` in the worker and adds
`split` to the worker and run JSON: `split.per_call` (one dict per execute call, i.e. per simulated day: `execute_s`, `buckets` with `s` and
`calls`, `other_s`, `functions` (per wrapped function: calls, inclusive seconds, outermost calls), `detail`, and `outside_execute_before`
for wrapped calls between two executes, e.g. the per-day ParticleFile open), `split.setup`, `split.totals`, `split.method` (the exact wrapped
list, with `installed` and a note for every function this src does not have) and `split.null_buckets`. With the flag off no wrapper is
installed and the JSON has no new key.

Buckets and wrapped functions (module `parcels.` omitted):

| bucket | wrapped |
|---|---|
| `pw5_tables` | `gpu.cuda._parity.PW5Tables.__init__` (the two table kernels and their sync; once per StepMesh) |
| `row_slots_rebuild` | `kelp.run._run._row_slots`, `_finish_plain_call`, `_KelpRun.rebuild_map`, `_KelpRun.lookup` (case 2 runs no lifetime kernel: expect `_row_slots` / `rebuild_map` not to be called per step; the `functions` entry shows what is measured) |
| `field_load_transfer` | `gpu.device._device._GpuSet.prepare_step`, `.h2d`, `.d2h`, `.upload_setup`, `._timed_transfer`; the reader thread's `read_record_host` is reported as `detail.reader_reads` / `reader_read_s` only (another thread, never in a bucket) |
| `compile` | `_GpuSet._record_launch`: the (t0, t1) of every launch that compiled; plus `detail.jit_s_new` (the JIT seconds `kelp_launch_stats` reports) |
| `step_loop` | marker `kelp.run._run._one_step_gpu`: first step start to last step end of the call, minus the named calls; `detail.step_kernel_event_s` (CUDA events), `copy_stream_event_s`, `soa_transfer_event_s` |
| `output` | `_core.particlefile.ParticleFile.__init__`, `.write`, `.close`; `gpu.stream._stream.kelp_write`, `check_error` |
| `call_entry_exit` | window start to first step plus last step to window end, minus the named calls and the `_setup` scope |
| `other` | `execute_s` minus every bucket (the unnamed rest of `_setup`, the first call's K3 set-up, is here; `detail.k3_setup_s` gives it) |

No double counting: a wrapped call that runs inside another wrapped call of the main thread is counted (`calls`, `functions`) but not
timed (outermost wins); the one exception is `compile`, which is taken out of whatever call contains it. Per call
`sum(buckets) + other_s == execute_s` (to 1e-9 s) and `other_s >= 0`. A function missing in the src under test gives a null bucket
(`s: null`, a note), never an error. The wrappers cost a `perf_counter` pair per call; they are installed for the whole run.

`--profile` (fork_gpu only, default off, not with `--split`: the profile slows the run): pyinstrument around the execute calls with
`soak.py`'s interval, `finish_profile` and `categorize_profile` reused by import; writes `profile.pyisession`, `profile.txt`,
`profile.html` in the out-dir and a `profile` block in the JSON. Run it separately from the timing runs.

Two checkouts (src of an older commit, this driver): the driver reads `bench_commit` / `bench_dirty` from its own checkout and, with
a flag on, `fork_commit` / `fork_dirty` (also `environment.fork_commit`) from the src checkout. The worker command takes `orchestra/bin/run`
(and so `src/`, `.numba_cache`) from the src checkout, started with that checkout as the working directory, and `bench/case2.py` from the driver's.
From the src checkout `<S>` and the driver checkout `<D>`:

    cd <S> && orchestra/bin/run python <D>/bench/case2.py run --split --src-repo <S> --build gpu --layout a --n N --release-file F --out-dir O --json-dir J

`--src-repo` is explicit; without it a flag on uses the checkout `orchestra/bin/run` was invoked from (`ORCHESTRA_WORKTREE`). Tests:
`bench/test_case2_driver.py` (fake set, no GPU).

## case2.py --setup-split / --load-log (P5X-I2; D-246; report only, no gate)

Both default off; with both off nothing is installed and the JSON gets no new key. Run them separately from timing runs you want
undisturbed (the wrappers cost a `perf_counter` pair per call; the sampler 0.2 % of one core measured on a 34-process host).

`--setup-split` (gpu and cpu builds; other builds, and `--profile`, exit 2; may be combined with `--split`) splits all host time from the
worker's start (before numba / parcels are imported) to the first step of the run into `numba_compile`, `cuda_context` (gpu), `field_setup`
and `other`; JSON `setup_split` (worker and run JSON): `total_s`, `buckets` (`s` each, null + note where nothing could be wrapped),
`dispatchers` (table), `whole_run`, `stats_cross_check`, `numba_events`, `cache_dir`, `cache_files`, `cuda_device`, `marks`
(worker-relative start of the warm-up / first execute call), `detail` (`import_s`, `fieldset_s`, `pset_s`, `k3_setup_s_*`; `k3_setup_scope_s` is
the `_setup` scope inside the window), `method.wrapped` (every wrapper with `installed` and a note). `buckets + other == total_s` to 1e-9.

- **numba_compile**: `Dispatcher.compile` of CPU `@njit` (`numba.core.dispatcher`) and `CUDADispatcher.compile` (kernels) /
  `compile_device` (device functions), wrapped at class level BEFORE the parcels import (so eager compiles at import count). Hits and
  misses are the delta of each dispatcher's own `stats.cache_hits` / `cache_misses` across the call, per call, and are cross-checked at the end
  against the dispatchers' final `stats` (`stats_cross_check.agree`). Per dispatcher: `cache_hits`, `cache_misses`, `incl_s`, `self_s` (nested
  compiles taken out), and `miss_compile_self_s` (a miss: compile + cache write), `hit_load_self_s` (a hit: cache load),
  `no_cache_self_s`. Limits: `compile_device` has no cache counters (device functions are typed inside the kernel's compile, and cached
  with the kernel), so they show time only; a kernel's cache hit still has the cubin load / link at its first launch, which is outside
  `compile` and lands in `other` (or in `field_setup` if inside a wrapped call). Independent record: `numba_events` is the
  `numba:compile` event stream (CPU: `numba.core.event`); numba-cuda fires that event only for lifted loops, not for kernels, so for CUDA the
  evidence is the stats delta plus the cache files below. Only the main thread is bucketed (others under `background`).
- **cache files**: `cache_files` is a before / after snapshot of the `.nbi` / `.nbc` files (path, size, mtime_ns) under `NUMBA_CACHE_DIR`
  (the driver sets one per checkout for `--build gpu` with another `--src-repo`) or, if unset, the parcels package tree (numba's in-tree
  `__pycache__`); counts of created / rewritten / unchanged / deleted files, by suffix. The after snapshot is taken at the end of the run, so
  it includes compiles after the first step. `cache_dir` records `NUMBA_CACHE_DIR`, `exists`, `writable`.
- **cuda_context**: the first call of `_Runtime._get_or_create_context_uncached` / `_activate_context_for` (numba-cuda's creation path, so a
  context created implicitly by an allocation is seen too); `creation_s`, the thread, calls seen; `cuda_device` (name, compute capability,
  driver and runtime versions) after the run. A `cuInit` done at an earlier import is in `other`.
- **field_setup**: `_resolve_setup_config`, `_converted_and_step_mesh`, `_check_mesh`, `_record_times`, `_check_w_file`, `_build_record`,
  `convert_mesh`, gpu: `_build_gpu`, `_finish_gpu`, `plan_device_memory`, `read_record_host`, `_GpuSet.upload_setup`, `prepare_step`, `h2d`,
  `allocate_device_soa`, `allocate_record_slots`, `build_step_mesh` (cuda and step interfaces), and the driver's `_fieldset()` call. The
  window end is the first call of `_one_step_gpu` (gpu) / `_one_step` (cpu); with `--probe` that is the warm-up execute's.
- **rule (no double counting)**: within a bucket the outermost wrapped call is timed and nested ones only counted. Across buckets the
  priority is numba_compile > cuda_context > field_setup > other: a compile or the context creation inside a field call is taken out of
  `field_setup` (the strict outermost-wins value is `field_setup_outermost_incl_s`).

`--load-log` (any build, driver side, started before the worker and stopped after it) samples `/proc` every 1 s and writes `load.jsonl`
in the out-dir (per sample: `total_busy_pct` of the machine, `tree_cores_pct` and `other_cores_pct` in % of ONE core, top-5 other
processes `pid` / `name` / `cores_pct`, `loadavg`, `mem_available_kb`) and a `load` summary in the JSON: mean / max of `other_cores_pct`,
`time_above_50pct_of_one_core_s`, `top_offenders_by_cpu_s`, load average and MemAvailable summaries, `sampler_cpu_s` and
`sampler_cost_pct_of_one_core`. "Other" is the machine's busy time minus the bench tree (driver, worker and their children, sticky); a
process that starts and exits between two samples is in `other_cores_pct` but not in the top-5.

Two-checkout run with both flags (from the src checkout `<S>`, driver checkout `<D>`; the `gates-eebdf70c` checkout as `<S>`):

    cd /home/danliba/bench-runs/gates-eebdf70c && orchestra/bin/run python <D>/bench/case2.py run --setup-split --load-log --src-repo /home/danliba/bench-runs/gates-eebdf70c --build gpu --layout a --n 100000 --release-file F --out-dir O --json-dir J

Tests: `bench/test_case2_driver.py` (fake modules, a real CPU `@njit` hit / miss, fake `/proc`; no GPU).

## case2.py probe-mode loop time

In probe mode the discarded warm-up execute puts its K3 setup into the same k3 bucket as the measured run's. The fields
`execute_loop_s` and `sb1_host_outside_kernels_s_per_step` subtract only the measured run's part (`k3_total - k3_warm`,
`loop_seconds()`); before this fix they went negative at 100k / 1M. `execute_s`, `particle_steps_released` and
`ns_per_particle_step_released` are not changed. Test: `bench/test_case2_driver.py::test_loop_seconds_excludes_warmup_setup`.
