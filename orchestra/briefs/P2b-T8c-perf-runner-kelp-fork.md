# P2b-T8c KELP and fork CPU baselines + G0.3 report (D-068, D-070) — perf-runner (haiku, low)
Supersedes P2b-T8 step 3 and P2b-T8b. No code changes. Main checkout /home/danliba/parcels-gpu.
Context: P2b-T8 measured stock Parcels 1k-1M (orchestra/perf/P2b/parcels_stock_{1000,10000,100000,1000000}.json, all
ok). The human capped the CPU sweeps at 1,000,000 particles (D-070); 2,000,000 is deferred to the GPU benchmark
(G4.6). orchestra/perf/P2b/parcels_stock_2000000.json is the 2M stock run stopped by the conductor on that instruction
(not a failure); do not rerun it.
Locking: bench.py takes `lock.py machine --exclusive` itself for every worker; do NOT wrap the commands in another
lock.py (that would deadlock). Run nothing else meanwhile.
Commands, from /home/danliba/parcels-gpu, one at a time, in this order:
  1. warm-up (not a result): `orchestra/bin/run python bench/bench.py run --contender fork_cpu --n 1000 --days 1
     --json-dir /home/danliba/parcels-gpu/orchestra/perf/P2b/warmup` (the KELP warm-up from P2b-T8 is still valid).
  2. `orchestra/bin/run python bench/bench.py sweep --contender kelp --counts 1000 10000 100000 1000000 --json-dir
     /home/danliba/parcels-gpu/orchestra/perf/P2b`
  3. `orchestra/bin/run python bench/bench.py sweep --contender fork_cpu --counts 1000 10000 100000 1000000 --json-dir
     /home/danliba/parcels-gpu/orchestra/perf/P2b`
Start 2 and 3 with the Bash tool's run_in_background option and wait for the completion notification of THAT task (one
wait per command; do not write a pgrep / sleep loop). Do not start 3 before 2 has finished. If a command fails to start,
run it once more and record both. A sweep that stops at some N (time limit, killed, out of memory) is a result, not a
failure: record it and continue with the next command.
Then write:
  - /home/danliba/parcels-gpu/orchestra/perf/P0-G0.3-cpu-baselines.md: three tables, "stock Parcels (1 core)", "KELP
    (all cores)", "fork CPU (ParticleSet.execute, AdvectionRK4_3D_KELP)", columns N, wall total s, setup s, execute s,
    ns per particle-step, peak RSS GB, alive, deleted, exit, status; rows 1k, 10k, 100k, 1M copied from the JSON files
    (stock from the four P2b-T8 files); a line under the stock table: "2,000,000: stopped by the conductor on the
    human's instruction (D-070); deferred to G4.6"; the environment block from the JSON (CPU model, nproc, governor,
    memory, kernel, package versions, fork commit, lock held, thread settings); the list of JSON paths.
  - /home/danliba/parcels-gpu/orchestra/perf/P0-G0.3-cpu-baselines.json: a JSON list of the result objects for the 12
    runs (stock 4, KELP 4, fork 4), copied as they are.
Copy numbers exactly; compute nothing the JSON does not give.
Files you may write: orchestra/perf/** only. Attempt budget: 1 rerun per command that fails to start.
Report: final message (the three tables and anything that went wrong).
