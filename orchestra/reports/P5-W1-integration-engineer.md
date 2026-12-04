# P5-W1 comparison fork's case 2 adapter — integration-engineer (sonnet, high) — DONE
Brief: briefs/P5-W1-integration-wy-case2-adapter.md · Branch worktree-agent-ad9acc0bcb612cb49 @ 6654bd48 (from main 3b48896f)
Cost: 67,948 tokens, 35 tool uses, 661 s (from the agent's returned usage)

## Change
bench/case2.py `run --build wyatt` (contender id wyatt_gpu; JSON case2_wyatt_gpu_<layout>_<N>.json): WF3 env python
(/home/danliba/parcels-wyatt-env) with PYTHONPATH = the clone (bc714add); machine lock exclusive, then gpu lock, then a
timeout wall limit; worker reads the release file (per-particle release_t -> the fork's ParticleSet t), M31 fieldset,
to_windowed_arrays(torch, cuda, NoPrefetcher), DeleteOnError kernel, one execute, Parquet every 14,400 s.
2M gate `--gate-1m-json`: N >= 2M only if the 1M JSON has max_memory_reserved <= 4.5e9 B (decimal GB, the stricter
reading). Particle-step denominator: sum over released particles of floor((T - release_t)/dt).
New bench/test_case2_wyatt.py. No src/, tests/ or fork write; fork imported only in the worker.

## Tests
bench/: 23 passed.

## Smoke (layout (a), 10k, 1 day; /home/danliba/oracle-scratch/p5w1/)
status ok; execute 22.5 s, setup 76.4 s, import 12.3 s; worker wall 142 s (wall_total 540 s includes the machine-lock
wait: the driver timer starts before the lock); peak RSS tree 6.26 GB; max_memory_reserved 2.793 GB; 334 released in
day 1, particle_steps_released 24,048; rows 2,672; 28 B/row; bench_dirty true (run before commit).

## Not matched vs BC1 (in the JSON)
W from the file's vovecrtz (not continuity + residual); no KELP RK4 3-D path, codes or bottom-cell rules; a
DeleteOnError kernel; one execute / one file, no daily segments; no state dumps or BC9; no probe / cold-read modes;
the fork's Parquet output; its own end-of-data and release handling; no setup/output split or CUDA-event timings.

## Precheck for P5-P0b (BC12 style, arithmetic, not measured)
28 B/row uncompressed (t f64, z/y/x f32, particle_id i64), zstd Parquet. Upper bound with all live from t = 0:
1M ≈ 180M rows ≈ 5.0 GB; 2M ≈ 10 GB.

## Refusals
A chained heredoc edit was refused by the permission classifier; not rephrased; Edit tool used instead.
Conductor notes: the wall_total_s includes the lock wait (driver behaviour, shared with the other builds).
