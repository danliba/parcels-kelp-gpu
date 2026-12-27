# P6-B6g perf-runner report: first GPU run of the Exp B scripts (DUMMY values)
Brief: briefs/P6-B6g-perf-runner-expb-gpu-smoke.md · Saved by the conductor (condensed; run.json, logs and outputs checked).
Main 24c0ddac. Folder /home/danli/bench-runs/p6-expb-smoke/. SMOKE TEST: no number here is an Exp B result.

check, prepare, run --device cuda, run --device cpu and report_expb.py all ran, one attempt each. 40,000 larvae, 1 day, 72 steps,
clock mode, Kz 0, Wc.

| | GPU | CPU |
|---|---|---|
| Execute wall time | 54.4 s | 27.1 s |
| Setup | 11.9 s | 11.1 s |
| Host memory peak | 5.7 GB | 5.8 GB |
| Alive / dead by temperature | 982 / 39,018 | 982 / 39,018 |

- traj.parquet, GPU against CPU: 280,000 rows, all 13 columns byte for byte equal after sorting by larva and time (conductor's check).
- GPU ledger: current = peak = plan = 818,570,052 B (capacity 2,500,000 slots, ring depth 4). WARNING lines: 0 in both runs.
- Speed: the GPU was slower here. The cause was not measured. 98 % of the dummy larvae die, so there is little work per step, and the
  run is short, so fixed costs (such as compiling the kernels) weigh more. Not a basis for any speed statement or for Exp B's run time.

Not covered: a full month, 20,000 larvae a day over many days, astronomical mode (task 3), resume.
Guard check: no refusals. Cost: 24,895 tokens, 17 tool uses, 179.1 s.
