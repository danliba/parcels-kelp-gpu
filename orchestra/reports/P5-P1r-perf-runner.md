# P5-P1r D-196 reference coastal run + cold-pair identity — perf-runner — DONE
Brief: spawn prompt (conductor, 2026-12-05) · Cost: 34,219 tokens, 21 tool uses, 2,229 s (from the agent's returned usage).
File orchestra/perf/P5-D196-identity-reference.md.
- Release file /home/danliba/oracle-scratch/p5o1b/release_layout_c_100000.npz, sha256 452b7d30…79c2 (matches D-196).
- Reference run 4e8eb57e (gates-4e8eb57e), GPU, layout (c), 100k, 10 days: ok, execute 22.7 s (34 min wall incl.
  ≈ 33 min waiting for the machine lock); /home/danliba/bench-runs/identity_ref/ref_c_100000_10d (state_day01 / 10,
  traj_day01-10); JSON identity_ref/json/case2_gpu_c_100000_ref4e8eb57e.json.
- G5.2 test idea (ii): identity tool on the warm / cold 2M pair: IDENTICAL (dumps days 1 and 10, 133,334 / 733,337
  ids, all fields; traj days 1-30 all columns, rows equal). /home/danliba/bench-runs/identity_ref/coldpair_identity.json.
