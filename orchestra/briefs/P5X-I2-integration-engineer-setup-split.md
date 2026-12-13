# P5X-I2 — integration-engineer — case 2 driver: setup split (compile with cache hit / miss, CUDA context, field setup) and a load log (D-246)

## Goal
In P5X-P3 step B, the fork GPU's first-call setup (`k3_setup_s`, inside the first execute call) varied from 13 to 123 s
at 100k on the same code. In P5X-P1 and step A it was about 4 s.
- Not the cause: the page cache (P5X-P3 step A) and a shared JIT cache (step C).
- Fork CPU ran in the same session. The question is whether both share a cause, for example numba recompiling instead
  of loading from its cache.

Add opt-in instrumentation to `bench/case2.py` so that a perf-runner can split the setup and see the machine load. You
run no timing yourself.

## Design
1. **`--setup-split`** (default off). Builds `gpu` and `cpu`; for other builds, exit 2. It splits all host time before
   the step loop starts (the worker's setup and the first execute call's setup, where `k3_setup_s` is measured today)
   into these buckets:
   - **`numba_compile`**: wall time spent compiling, with explicit cache counts per dispatcher (CPU `@njit` and
     numba-cuda kernels): `cache_hits`, `cache_misses`, compile seconds.
     - Use numba's own records: the dispatcher `stats` (`cache_hits` / `cache_misses`) where they exist, and
       `numba.core.event` compile events. Check which of these numba-cuda dispatchers support and document it.
     - As an independent check, snapshot the cache files in NUMBA_CACHE_DIR before and after the run (index and data
       files, by path, size and mtime). Report files created, files rewritten and files unchanged.
     - Record NUMBA_CACHE_DIR and whether it exists or is writable.
   - **`cuda_context`** (gpu only): time to create the CUDA context (the first call that creates it, measured
     separately), plus device and driver info.
   - **`field_setup`**: building the fieldset, mesh and device-resident fields, the first record reads and their
     uploads.
   - **`other`**: total setup minus the named buckets. No double counting: nested calls are counted once and the
     outermost wins; document the rule.

   Write the result to the JSON as `setup_split` with the buckets, the per-dispatcher table and the file-snapshot diff.
   Reuse the P5X-I1 `_timed` / `SplitRecorder` mechanism where it fits. No `src/` change: wrap from the driver.
   `--setup-split` may be combined with `--split`.
2. **`--load-log`** (default off; any build). A sampler at 1 s intervals for the whole run, worker included. Each
   sample: total CPU busy % (from `/proc/stat`); CPU % used by **other** processes (total minus the bench process tree:
   the driver, the worker and their children); the top 5 other processes by CPU % (pid, name); load average;
   MemAvailable. Use `/proc` directly (psutil only if it is already in the env).
   - Write the samples to `load.jsonl` in the out-dir.
   - Add a `load` summary to the JSON: mean and max of other-process CPU %, time above 50 % of one core, and the top
     offenders by CPU seconds.
   - Keep the sampler's own cost under 1 % of one core and report it.
3. With both flags off, the JSON and the timings are unchanged (no new key, nothing installed).
4. **Two-checkout runs.** It must work, as in P5X-I1, with `--src-repo` pointing at the gates checkouts
   (`/home/danliba/bench-runs/gates-eebdf70c`). A wrapped function that is missing in that src gives a null bucket with
   a note, never an error.

## Files to read
- `bench/case2.py`: P5X-I1's `SplitRecorder`, `install_split`, `_timed`, `make_split_recorder`, `--src-repo`, and where
  `k3_setup_s` and `jit_s` are measured.
- `bench/test_case2_driver.py`, `bench/README.md` (case 2 section), `bench/soak.py`.
- Read only:
  - `src/parcels/kelp/run/_run.py`;
  - `src/parcels/gpu/device/_device.py`;
  - `src/parcels/gpu/cuda/_devrun.py`;
  - `src/parcels/gpu/cuda/_nemo.py`.

  Use them to find where setup and compilation happen.
- `orchestra/reports/P5X-I1-integration-engineer.md` and `orchestra/reports/P5X-P3-perf-runner-attempt3.md`.

## Files you may write
`bench/case2.py`, `bench/test_case2_driver.py`, `bench/README.md` (case 2 section). No `src/`, no `tests/`.

## Contract sections
None gated (report only). MERGE_SPEC SB1 / HD2 for the names of host work.

## Tests that must pass
`orchestra/bin/run python -m pytest bench -q` (all). New no-GPU tests:
- flags off: no `setup_split` or `load` key, nothing installed;
- bucket accounting on a fake setup: nested calls counted once; `other` ≥ 0; buckets + other == total within 1e-9 s;
- the cache-file snapshot diff on a temporary directory: created, rewritten and unchanged counted correctly;
- the load sampler on a fake `/proc` (or an injected reader): own process tree excluded; summary fields correct;
- `--setup-split` with a non-gpu / cpu build exits 2;
- missing function: null bucket with a note.

No GPU runs and no timing runs.

## Attempt budget
3.

## Dependencies
main at 4298c698 or later. This includes P5X-I1 (merged at b4a87938).

## Branch
p5x-i2-setup-split, from main (worktree).

## Out of scope
- Any `src/` change.
- Fixing the cause.
- Choosing the cause.
- Tuning.

## Rules
- Write and Edit tools only for files (no heredocs, sed or patch scripts).
- One command per Bash call (no pipes, `&&` or `cd`).
- Python via `orchestra/bin/run`.
- If a command is refused, stop and report.
- Commit on your branch, with no co-author trailers.
- Do not touch the main checkout (a PL-1 analysis is running there).

## Report
Final message = ORCHESTRA section 8 report. Include:
- the branch and commit;
- per bucket, the exactly wrapped functions;
- how cache hits / misses are obtained for CPU and for CUDA dispatchers, and any limits;
- the exact perf-runner invocation for a two-checkout run with both flags;
- the test count.

The conductor saves it as `orchestra/reports/P5X-I2-integration-engineer.md`.
