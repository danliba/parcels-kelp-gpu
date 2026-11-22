# P2b-T8 CPU baselines, case 1 (G0.3) — perf-runner (haiku, low)
Refresh of the deferred orchestra/briefs/P0-T8-perf-runner-baselines.md (D-012, D-066). No code changes.
Goal: run the benchmark case 1 sweeps for stock Parcels (1 core) and KELP (all cores) with the merged bench/ harness
(main 7690be0e or later; commands from bench/README.md) and record the numbers.
Commands, from /home/danliba/parcels-gpu, one at a time, in this order (each holds the exclusive machine lock itself):
  0. `mkdir -p /home/danliba/parcels-gpu/orchestra/perf/P2b`
  1. warm-up (numba caches; not part of the results): `orchestra/bin/run python bench/bench.py run --contender
     parcels_stock --n 1000 --days 1 --json-dir /home/danliba/parcels-gpu/orchestra/perf/P2b/warmup` and the same with
     `--contender kelp`.
  2. `orchestra/bin/run python bench/bench.py sweep --contender parcels_stock --json-dir /home/danliba/parcels-gpu/orchestra/perf/P2b`
  3. `orchestra/bin/run python bench/bench.py sweep --contender kelp --json-dir /home/danliba/parcels-gpu/orchestra/perf/P2b`
A sweep takes hours (up to 2 h per particle count). Start commands 2 and 3 with the Bash tool's run_in_background
option and wait for the completion notification; do not poll in a loop, do not start the next command before the
previous one has finished, run nothing else meanwhile. If a command fails to start, run it once more and record both.
Then write:
  - /home/danliba/parcels-gpu/orchestra/perf/P0-G0.3-cpu-baselines.md: one table per contender (N, wall total, setup,
    execute, ns per particle-step, peak RSS, alive / deleted, exit status / stopped reason) copied from the JSON files,
    the environment block from the JSON (CPU model, nproc, governor, memory, package versions, fork commit, lock held),
    and a list of the JSON file paths. Copy numbers exactly; do not compute anything except what the JSON gives.
  - /home/danliba/parcels-gpu/orchestra/perf/P0-G0.3-cpu-baselines.json: a list of all result JSON objects (2 and 3),
    concatenated as they are.
Files you may write: orchestra/perf/** only. Attempt budget: 1 rerun per failed command.
Dependencies: P2b-T4 merged (7690be0e). Report: final message (the table and anything that went wrong).
