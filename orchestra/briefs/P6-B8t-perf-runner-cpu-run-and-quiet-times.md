# P6-B8t — perf-runner — G6.8: Exp B prototype G1 on the CPU against the GPU; run times on a quiet laptop (D-316, D-270 F1)

## Goal
From the fixed checkout /tmp/claude-1000/s/920900419791/scratchpad/wt-proto (commit 0d414109, the one of the GPU runs; do not change it):
1. `ORCHESTRA_LOCK_TIMEOUT=21600 orchestra/bin/run python bench/expb/run_expb.py run /home/danli/bench-runs/p6-expb/proto_g1 --device cpu --days 30` (makes run_cpu; expected 40 min to 2 h).
2. `orchestra/bin/run python bench/expb/report_expb.py <proto_g1/run_cpu> <proto_g1/run_cuda> --out /home/danli/bench-runs/p6-expb/report_proto_cpu_gpu`: the statistical comparison of VG8
   (Kolmogorov-Smirnov and Hellinger distances, position differences at day 10, larvae whose stage or cause differs). It reads two files of 17.8 million rows: watch the
   memory (12 GB in all); if it does not fit, stop it and report, do not change the script.
3. Run times on a quiet laptop: G1, then G2, on the GPU again with `--out /home/danli/bench-runs/p6-expb/proto_g1/run_cuda_quiet` (and proto_g2/run_cuda_quiet), only when no other
   heavy job runs (check with ps before and after; state it). If the laptop is not quiet for 60 min, skip this step and say so. Compare traj.parquet's x, y, z, bio_stage and
   bio_length_mm of the quiet G1 run with run_cuda bit for bit (by particle_id and t).

## Files to read
orchestra/briefs/_phase6.md, D-316, bench/expb/*, orchestra/reports/P6-B8q-perf-runner.md (all in the fixed checkout or the main checkout).
## Files you may write
The new folders named above, and your scratch area. ## Contract sections: VG8 (report, no threshold). ## Tests: none. ## Attempt budget: 1.
## Dependencies: P6-B8q. ## Out of scope: code or settings changes, git, golden data, chmod (denied: start scripts with `bash <script>` from the beginning).
AFTER ANY REFUSED COMMAND: stop that step and report it. Do not start the same thing with another command (D-299); this was broken in P6-B8q.
Use background commands for the long runs and wait for their completion notices instead of polling.

## Report path
Final message, saved by the conductor as orchestra/reports/P6-B8t-perf-runner.md: the comparison tables in full, times and memory, what else was running.
