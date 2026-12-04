# P5-P0-3 case 2 baseline Part 3 (KELP point) — perf-runner — run 1 STOPPED (driver gap)
Brief: briefs/P5-P0-perf-runner-case2-baseline.md · Cost: run 1 73,475 tokens, 9 tool uses, 26 s (from the agent's returned usage)
- Driver gap: case2.py BUILDS = ("gpu", "cpu") (l. 45); run() launches via orchestra/bin/run only (l. 454-458); no
  KELP path; bench/worker.py run_kelp is case 1's. Stopped before any run (as the brief requires).
- KELP precheck (Read of kelp/writers.py to l. 1282 of 1819): lon, lat, z float64, status int32, vel_u, vel_v float64,
  failure_reason int8 = 37 B/row; + vel_w float64 for 3-D = 45 B (not verified whether vel_w is declared); zlib 4.
  94 M rows -> ≈ 4.2 GB (≈ 5.0 GB at 53 B). df / 877 G avail; free -m avail 8963, swap 7914 free.
Conductor: P5-I3 (integration): case2.py --build kelp via run-oracle + worker from the invoking checkout; then rerun.
