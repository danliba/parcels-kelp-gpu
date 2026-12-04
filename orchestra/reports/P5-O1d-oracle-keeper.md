# P5-O1d stock KELP on F-B's 100,000 starts (D-187 (2), report only) — oracle-keeper — DONE
Brief: briefs/P5-O1d-oracle-keeper-kelp-boundary.md · Cost: 110,713 tokens, 47 tool uses, 612 s (from the agent's returned usage)
Script oracle/p5_kelp_boundary.py, commit 1ff2b6b8. Outputs /home/danliba/oracle-scratch/p5o1d/.

- Stock KELP 1.1.0 @ e72e3b76 via run-oracle only, no fork code. 1 of 2 runs, exit 0, 344.5 s, machine lock +
  8960M cap. Config as bench/worker.py run_kelp: RK4 3-D, dt 1200 s, nemo_cgrid, temporal interp, output every
  14,400 s (60 records, no t = 0 row), 720 steps, stop. W: KELP rebuilds it from continuity of u, v (file W not read).
- Codes at t = 864,000 s (identity mapping KELP ParticleStatus / FailureReason = fork KelpStatus / FailureReason):
  1/0 81,228; 3/1 18,771; 3/2 1 — identical for KELP and F-B; 100,000 / 100,000 ids agree.
- BC9-style counts by KELP's own mesh builder and element lookup (121,954 elements, 711 dry ring): land 2; open edge
  S 6,073, N 6,412, W 6,287; other OUTSIDE 0 — equal to F-B's (on KELP's state and on F-B's state).
- Positions of the 81,228 ALIVE on both: h and v separation 0.0 m at median, p95 and max (bit-identical).
- Shared inputs: the release file (fork sampler), the Peru mesh_mask in derived p0 (sha256 296c1ed8…), the w10
  forcing files. Not shared: convert_mesh or any fork code.
- Limits (agent): bit-identical positions show port fidelity under shared inputs, not algorithm correctness; the
  boundary counts come from independent code paths (KELP's lookup vs the fork's convert_mesh + gate-P4 functions), the
  evidence against a common-mode convert_mesh fault. traj.parquet not compared (brief: final codes only).
- Conductor: F-B's common-mode concern (P5-O1b run 1) is answered for codes and boundary counts.
