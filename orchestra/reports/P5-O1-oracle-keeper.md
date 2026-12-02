# P5-O1 — P4b month golden, fixtures F-W and F-G — oracle-keeper (sonnet, medium)
Brief: briefs/P5-O1-oracle-keeper-month-fw-fg.md · Worktree: /home/danliba/bench-runs/p5o1/wt-gate-P4 (detached, gate-P4
667b2634, conductor-created) · Commits: by the conductor (scripts, golden manifest)
Cost: 153,334 tokens, 50 tool uses, 1,399 s (oracle-keeper, sonnet, medium).

## Result
PASS — month golden, F-W, F-G built at gate-P4; every self-check passed; golden manifest frozen (137 files, was 112).
F-B not built (out of scope; needs bench/release_case2.py from P5-I1).

## What changed
- ~/data/golden/p1/fixw/W_2013-10fc_peru.nc 3,627,170,385 B, sha256 ef7a112bca21cebc5e3d6af81daddadb47c5c37b87f570c81e86b7ee3e203fce;
  PROVENANCE_month.json / .md. Same vars / dtypes / attrs / NaN rules as the day file; time-dependent vars gain time_counter (31).
- ~/data/golden/p5/cpu_wrap/ (F-W, 12 MB): cycle_day28_to_34/ and backward_day12_to_8/ (traj.parquet, final_state.npz,
  records_order.json), PROVENANCE.json / .md.
- ~/data/golden/p5/gpu_ref/ (F-G, 444 MB): day10_w10_10k.npz, day10_final_kelp_state.npz, restart_i/*, rng/{h,u1,u2,g1,g2}.npy,
  PROVENANCE.json / .md (RTX 2060, driver 621.40, CUDA runtime 12.9, numba 0.68.1, numba-cuda 0.30.4).
- Scripts: oracle/fixture_fixw_month.py, oracle/p5_cpu_wrap.py, oracle/p5_gpu_ref.py.

## Tests (self-checks)
- Month: record 0 == fixw_20131001_peru.nc bit for bit (NaN positions incl.); per-record NaN / finite / surface-zero checks. 92.6 s, 991 MB.
- F-W: gate-P4 CPU == gate-P3 per_step bitwise (165/165 arrays). Cycle run 432 steps, 10,000 alive, 370,000 rows;
  backward 288 steps, 10,000 alive, 250,000 rows. Build order: cycle [28, 29, 30, 0, 1, 2, 3]; backward [11, 12, 10, 9, 8].
  Peak RSS 5.84 GB.
- F-G: rerun bit-identical per particle_id (8 columns x 60 segments); vs F-C main day 10: h max 3.95e-10 m (median, p95 0),
  v 0, no code mismatches; restart (i) i2 == U bit for bit on 31 members; RNG h, u1, u2 == F-R (0 / 1e6), g1, g2 within
  4.9e-16 rel.
- verify_manifests check: no golden mismatch; only the 3 expected tests-scope contract mismatches.

## Attempts
No design failures; two own-script bugs fixed before the final builds (_FillValue attr; _rl import path).

## Contract issues
- RW1 / v1.70 test idea gives the backward build order as [12, 11, 10, 9, 8]; the recorded CPU order is [11, 12, 10, 9, 8].
  The test-engineer must use the recorded order; architect to align RW1 (added to Q2).
- F-W's in-script build-order check is looser than FW5 (first 7 only; record 4 not built, allowed by RT3 lookahead).

## Out of scope, noticed
- F-G scripts import the frozen tests' helpers (p2lib, _gpulib, _g42lib, _rl) from the gate-P4 worktree, by design.
- The guard falsely blocked Bash commands naming orchestra/bin/run-oracle or lock.py inside a heredoc (human-only infra).
