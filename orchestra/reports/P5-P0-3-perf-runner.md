# P5-P0-3 case 2 baseline Part 3 (KELP point) — perf-runner — DONE (run 2)
Brief: briefs/P5-P0-perf-runner-case2-baseline.md (+ addenda 1, 2) · Cost: run 1 73,475 tokens, 9 tool uses, 26 s;
run 2 167,982 tokens, 22 tool uses, 6,209 s (from the agents' returned usage)

## Run 1 — STOPPED (driver gap)
- Driver gap: case2.py BUILDS = ("gpu", "cpu") (l. 45); run() launches via orchestra/bin/run only (l. 454-458); no
  KELP path; bench/worker.py run_kelp is case 1's. Stopped before any run (as the brief requires).
- KELP precheck: 45 B/row without vel_w (corrected in run 2: 53 B/row with vel_w). df / 877 G avail.
Conductor: P5-I3 (integration): case2.py --build kelp via run-oracle + worker from the invoking checkout; merged 8b6bc430.

## Run 2 — DONE (OPEN-86 (a), D-186)
- Host before: free -m avail 8949 MB, swap 7909 MB free; df / 877 G avail.
- Memory probe 100k x 1 day: peak RSS tree 1,592,292 kB; 1M estimate 1.87 GB < 8 GB stop line.
- KELP point, layout (a), 1M, 30 days (2160 steps, dt 1200 s), oracle env, all cores, machine lock exclusive:
  status ok, exit 0; execute_s 6400.74; wall_total_s 6405.21; peak RSS tree 2,685,920 kB (1.44x the 1-day estimate,
  not analysed); output 7,451,690,388 B on disk, 9,576,001,440 B uncompressed est.; 180 M rows (1M x 180), 41.4 B/row
  on disk; alive at end 992,673, outside 7,327.
- ns per particle-step (D-186 definition, execute_s x 1e9 / (N x 2160)): 2963.3. Side by side, not a like-for-like
  ratio: fork GPU 268.2, fork CPU 3214.4 (per released particle-step; denominator ~0.52x KELP's).
- Precheck corrected: 53 B/row uncompressed (lon, lat, z, vel_u, vel_v, vel_w float64; status int32; failure_reason
  int8); driver estimate 53.2 B/row.
- Not matched vs BC1: all particles start at t = 0; KELP's own W treatment; one run/one NetCDF, no daily segments;
  KELP NetCDF output; no state dumps, no BC9.
- Commit drift (conductor check): probe JSON 470d3a08, 1M JSON 11ad3da9 — orchestra-only commits made during the run;
  `git diff 8b6bc430 11ad3da9 -- src bench tests` is empty, so the code that ran = 8b6bc430.
- Outputs: /home/danliba/bench-runs/case2/json/case2_kelp_a_{100000,1000000}.json; run dirs kelp_a_1000000,
  kelp_a_100000_d1. Perf files: orchestra/perf/P5-G5.6-bench-case2.md section 11, .json key kelp_point (JSON parses).
