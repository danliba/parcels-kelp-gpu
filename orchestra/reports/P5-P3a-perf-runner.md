# P5-P3a perf-runner — D-196 coastal identity (lifetime off) and profiled 32-day soak with built-in lifetime (candidate C) — perf-runner (haiku, low)

## Result

- Part 1 identity (B = gates-f5d23bbf, main f5d23bbf; C = bl-cand): **identical** (exit 0). Per-field n_differ 0 for failure_reason, kelp_status, lat, lon, particle_id, z on dumps 1 and 10 (100,000 / 100,000 particles each, no ids only on one side); all 10 parquet outputs traj_day01..traj_day10 (700,000 rows each) identical on t, z, y, x, particle_id, kelp_status, failure_reason.
- Part 2 soak on C, 32 days, profiled: status ok, exit 0. wall_total_s 6,666.0; execute_s 423.5; execute_loop_s 412.1; host_s_per_step 0.1838; peak_rss_tree_kb 6,211,188. Flags sk3, sk4, sk5, late_count all false; restart_difference null (sk6 not run, --days 32 < 33). Ledger drift 0 bytes; capacity 2,475,000 (ok); violations none; late_count 0.
- Side by side with P5-P1p (4969aaf7): execute_s 2,024.3 (P1p) vs 423.5 (C); host 0.8785 vs 0.1838 s/step; user_kernel_round_trip 1,794.9 vs 73.5 s (cat a); wall_total_s 6,046.3 vs 6,666.0. Full category table and side-by-side in the perf file.
- Numbers only; no judgement made.

## What changed

- Nothing in the repository. Two files written: orchestra/perf/P5-P3a-bl-identity-soak.md and this report. Nothing committed.

## Tests

- No test suite run (not in brief).
- Checks made: sha256 of release_layout_c_100000.npz equals 452b7d30924fb45bc6647c6b7e9b24c6a98e1f0b94a2bfe9bd96e31f214079c2 (match); soak precheck ok (memory 6.65 GB available vs 5.36 GB need; disk ok).

## Attempts

- 1 of 2 budget used. Identity candidate run, identity compare, soak precheck, soak real run: each ran once, exit 0. No failures, no retries.

## Contract issues

- None observed. Note for the conductor: the soak JSON shows bench_dirty true and fork_dirty true (expected per brief, from the uncommitted lifetime_s stub and bench-side edits); bench_commit and fork_commit both e8821c1b.
- Measured fact for the record: the C run's fork commit (e8821c1b) is not the same as P5-P1p's (4969aaf7); the two soak runs are therefore not the same code. Recorded as measured; not interpreted.

## Out of scope, noticed

- The C soak's wall_total_s (6,666.0 s) is above P1p's (6,046.3 s) while its chain and worker walls are much lower (519.5 s vs 2,180.7 s). The gap is not explained by the JSON fields reviewed and is not investigated here.
- Category attribution shifts between P1p and C: _timed_transfer (1,542.1 s in P1p under cat a) is 73.3 s in C, and C's largest bucket is gpu_launch_wait / synchronize (296.4 s). Recorded as measured only.

## Cost

- Not recorded by this agent (conductor adds Cost from usage).

## Files

- /home/danliba/parcels-gpu/orchestra/perf/P5-P3a-bl-identity-soak.md
- /home/danliba/bench-runs/identity_ref/bl_identity.json
- /home/danliba/bench-runs/soak_json/soak_gpu_32d_bl32.json
- /home/danliba/bench-runs/soak_bl32/profile.txt
Cost: 50,897 subagent tokens, 23 tool uses, 7,224 s (recorded by conductor).
