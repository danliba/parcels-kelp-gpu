# P5-P1r: D-196 coastal identity reference and cold-read identity check

## Hash check

`sha256sum /home/danliba/oracle-scratch/p5o1b/release_layout_c_100000.npz`
= `452b7d30924fb45bc6647c6b7e9b24c6a98e1f0b94a2bfe9bd96e31f214079c2` (matches the D-196 value).

## Part 1: reference run on 4e8eb57e

Command (run via `orchestra/bin/run` of `/home/danliba/bench-runs/gates-4e8eb57e`, backgrounded, no outer lock):
`python /home/danliba/bench-runs/gates-4e8eb57e/bench/case2.py run --build gpu --layout c --n 100000 --days 10 --release-file /home/danliba/oracle-scratch/p5o1b/release_layout_c_100000.npz --out-dir /home/danliba/bench-runs/identity_ref/ref_c_100000_10d --json-dir /home/danliba/bench-runs/identity_ref/json --tag ref4e8eb57e`

- Status: completed, exit code 0, driver printed `[case2] gpu layout c N=100000: ok rc=0`.
- Wall time: about 34 min from directory creation (14:45) to last output (15:19), of which about 1972 s was waiting for the machine lock. `EXECUTE_S` reported by the run: 22.74 s.
- Output directory: `/home/danliba/bench-runs/identity_ref/ref_c_100000_10d`
  - `state_day01.npz` (present, 3401500 B)
  - `state_day10.npz` (present, 3401500 B)
  - traj parquet files: 10 (`traj_day01.parquet` to `traj_day10.parquet`)
  - also `kelp_case2.toml`, `run.log`, `worker.json`
- Run log: `/home/danliba/bench-runs/identity_ref/ref_c_100000_10d/run.log`
- Run JSON: `/home/danliba/bench-runs/identity_ref/json/case2_gpu_c_100000_ref4e8eb57e.json`

## Part 2: identity tool on cold-read pair (CPU only)

Command: `/home/danliba/bench-runs/gates-8afbc759/bench/identity_case2.py --ref-dir /home/danliba/bench-runs/case2/coldpair/warm_a_2000000 --cand-dir /home/danliba/bench-runs/case2/coldpair/cold_a_2000000 --out /home/danliba/bench-runs/identity_ref/coldpair_identity.json`

Verdict: **identical** (JSON `verdict` = `identical`; `no_output_files` false).

Per-field counts (all `n_differ` = 0):
- Dumps day 1 and day 10: fields `failure_reason`, `kelp_status`, `lat`, `lon`, `particle_id`, `z`; `n_ref` = `n_cand` = 133334 (day 1) and 733337 (day 10); no ids only on one side; no duplicate ids; both days `identical` true.
- Traj rows, `traj_day01` to `traj_day30` (30 files; row counts equal on both sides, from 533336 to 14000000 rows); columns `t`, `z`, `y`, `x`, `particle_id`, `kelp_status`, `failure_reason`; no columns only on one side; all `identical` true.

Full JSON: `/home/danliba/bench-runs/identity_ref/coldpair_identity.json`

## Environment block (per the P5 benchmark tables, as in P5-G5.9-profile.md)

| Field | Value |
|---|---|
| Machine lock | `lock.py machine --exclusive` taken by the driver (no outer lock) |
| CPU model | Intel(R) Core(TM) i5-9400F CPU @ 2.90GHz, nproc 6 |
| WSL2 memory | MemTotal 10186856 kB, SwapTotal 8388608 kB |
| GPU | NVIDIA GeForce RTX 2060, CC 7.5, 6144 MiB |
| Driver | NVIDIA 621.40 |
| Fork checkout (Part 1) | `/home/danliba/bench-runs/gates-4e8eb57e`, commit 4e8eb57e9a6a40e0cd5dea740b69a6ca18bb77f4, `git status --porcelain` empty |
| Part 2 tool checkout | `/home/danliba/bench-runs/gates-8afbc759` (CPU, no GPU) |
| Model IDs of agents | not recorded |

## Notes

- No command failed. No process was killed, and no script or parameter was changed.
- These are identity results only; no performance interpretation is made.
