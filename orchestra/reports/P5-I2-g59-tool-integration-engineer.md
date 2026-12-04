# P5-I2 (G5.9 tool) — integration-engineer — DONE (merge waits until after the cold-read pair, D-189)
Brief: briefs/P5-I2-integration-g59-profile-tool.md (task id clashes with the earlier P5-I2 case2 parity; fix at the
next contract pass). Branch worktree-agent-a6a25b3d75aa22886 @ 07b3a125 (base main, src/bench/tests = 4e8eb57e).
Cost: run 1 73,649 tokens / 17 tools / 983 s; finish run 37,489 / 6 / 41 s (stopped: harness refusal, git in another
agent's worktree); attempt 2 45,592 / 20 / 658 s. Total 156,730 tokens (from the agents' returned usage).

## Change
bench/profile_g59.py (`run` driver -> `worker` under machine + gpu locks; case2.worker probe; production dispatcher
_kelp_step_kernel from parcels.gpu.cuda.interfaces.device_kernels()), bench/test_profile_g59.py, README section.
Branch check: 3 files, 0 outside engineering paths; `git diff 4e8eb57e -- src tests` empty. bench: 33 passed.

## Smoke (layout a, 100k, attempt 2; /home/danliba/oracle-scratch/p5i2/smoke2/g59_profile_a_100000.json)
Kernel per step (CUDA events) mean 24.22 ms, median 20.12 ms (≈ 242 / 201 ns per particle-step); execute per step
81.44 ms; SB1 host per step 57.22 ms. Regs/thread 164, local mem 192 B/thread (spill), shared 0, max threads 384;
occupancy at block 128 = 0.375 (register-limited). n64 = 11,752 static PTX f64 instructions (fma 1,680). SM clock
median 1950 MHz from 5 busy samples (coarse); share lower bounds kernel 0.415 / per-step 0.123 (valid). Bytes per
particle-step 775-834 -> 3.2-3.4 GB/s, ≈ 1 % of 336 GB/s peak. Not available: evaluated fraction per launch.
Smoke numbers are not G5.9's (the perf-runner runs the real profile).

## Notes
- Attempt 1 defects fixed: signature object for get_* (regs null), idle-clock sampling (share 2.92).
- Refused: a compound summary-print command (attempt 2) and the finish run's git in a foreign worktree; neither worked
  around. Conductor note: attempt 2 waited on its JSON with a zero-delay `until` loop (a busy spin during its own
  smoke; against the no-polling rule; smoke-only, no gated evidence affected).
- case2.py probe mode writes negative execute_loop_s / sb1 fields (finding recorded in STATUS; fix after the window).
