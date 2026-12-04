# P5-I4 identity tool (D-196) + case2.py probe-field fix — integration-engineer — DONE (merge after the cold-read pair)
Brief: briefs/P5-I4-integration-identity-tool-probe-fix.md · Branch worktree-agent-ae4be1ef1b9828e74 @ 338efa77 (base
main, src/bench/tests = 4e8eb57e). Cost: attempt 1 34,428 tokens / 21 tools / 98 s (stopped: auto-mode refusal of a
heredoc append to bench/README.md, against the brief's Write / Edit rule; recorded); attempt 2 33,582 / 26 / 77 s.
Total 68,010 tokens.
- bench/identity_case2.py: per-id bitwise compare of state_day01 / state_day10 dumps (all fields, NaN payloads
  counted, id sets) and traj_day*.parquet rows (row for row, all columns, order counted); JSON counts, first 20
  differences, verdict; exit 0 identical / 1 differs. 6 planted tests.
- bench/case2.py: cause of the negative probe fields = the discarded warm-up execute's K3 setup in the same k3 bucket,
  subtracted from execute_s which excludes it. Fix: loop_seconds(exec_total, k3_total, k3_warm, jit) subtracting only
  k3_total − k3_warm; 3 hunks only. execute_s, particle_steps_released, ns_per_particle_step_released unchanged (diff);
  execute_loop_s, sb1_host_outside_kernels_s_per_step and ns_per_particle_step_loop move with loop.
- bench 30 passed (branch); branch check 5 files, 0 outside engineering paths; src / tests diff empty.
- Open: GPU confirmation (rerun a 100k / 1M probe on the merged code -> execute_loop_s positive), after the window.
