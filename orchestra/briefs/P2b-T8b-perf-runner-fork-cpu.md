# P2b-T8b Fork CPU baseline, case 1 (G0.3, D-068) — perf-runner (haiku, low)
Goal: the same benchmark case 1 sweep as P2b-T8, for the fork's CPU path (ParticleSet.execute with
AdvectionRK4_3D_KELP; contender name fork_cpu in bench/), and add it to the G0.3 report. No code changes.
Commands, from /home/danliba/parcels-gpu, one at a time, in order (each holds the exclusive machine lock itself):
  1. warm-up (not a result): `orchestra/bin/run python bench/bench.py run --contender fork_cpu --n 1000 --days 1
     --json-dir /home/danliba/parcels-gpu/orchestra/perf/P2b/warmup`
  2. `orchestra/bin/run python bench/bench.py sweep --contender fork_cpu --json-dir /home/danliba/parcels-gpu/orchestra/perf/P2b`
     — start it with the Bash tool's run_in_background option and wait for the completion notification; do not poll
     in a loop; run nothing else meanwhile. If it fails to start, run it once more and record both.
Then update (append, keep what P2b-T8 wrote unchanged):
  - /home/danliba/parcels-gpu/orchestra/perf/P0-G0.3-cpu-baselines.md: a third table "fork CPU (ParticleSet.execute,
    AdvectionRK4_3D_KELP)" with the same columns (N, wall total, setup, execute, ns per particle-step, peak RSS,
    alive / deleted, exit status / stopped reason), copied from the JSON files, plus their paths.
  - /home/danliba/parcels-gpu/orchestra/perf/P0-G0.3-cpu-baselines.json: append the fork_cpu result objects to the list.
Copy numbers exactly; compute nothing the JSON does not give.
Files you may write: orchestra/perf/** only. Attempt budget: 1 rerun per failed command.
Dependencies: P2b-T8 finished (stock Parcels and KELP sweeps). Report: final message (the table, anything that went wrong).
