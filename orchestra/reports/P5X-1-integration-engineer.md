# P5X-1 integration-engineer report: TM2 clock investigation (D-230) — cause partly shown, no code change

Brief: orchestra/briefs/P5X-1-integration-engineer-tm2-clocks.md. Saved by the conductor from the agent's hand-back
(condensed; wording and numbers the agent's).

Cost: 68,659 tokens, 52 tool uses, 880 s. One investigation pass; no fix attempt; nothing committed.

Evidence (copied by the conductor from the scratchpad, durable): /home/danliba/bench-runs/p5x1-evidence/ (exp1-exp4
scripts + JSON, exp3-console.txt (idle/load series with nvidia-smi clocks), gs1_instr.py, run1-3/rec_x.json,
analyze*.py). Inputs: gpu 0000000368 (failure), P5-B4 report line 77.

## Shown
1. The CUDA-event clock runs slow against perf_counter on this machine: event/host ≈ 0.945 for an event pair enclosed
   by the host interval (3 instrumented GS1 runs, 1,296 gathers); a host sleep of 50 ms between two events reads ≈ 0.957
   against a host stamp inside the event pair. The ratio depends on the GPU power state (idle P8 0.955-0.973; load P2
   0.945-0.953) and steps within a run (0.9466 -> 0.9500-0.9506). Timer resolutions are irrelevant at this scale.
2. Placement is correct (no code defect): in _timed_transfer host t0 precedes e0.record(); the host end is taken at
   resolve after e1.synchronize(); the host interval contains the event pair (head 0.08-0.17 ms, tail ~0.09 ms).
3. Why gathers: d2h() resolves right after the gather, so host_s ≈ t1 - t0 with no slack; step kernels / scatters are
   resolved later (large slack). Gathers are the longest transfers (57-128 ms). Inferred from code and timings, not A/B.

## Not shown
A failure needs event/host ≥ 1.0; never seen (max 0.9524 over 1,296 gathers). The failing launches in 368 had ≈ 1.004,
a ≈ +5 % excursion beyond the measured ≈ 3 % spread; cause unknown. CPU contention (12 busy processes / 6 cores) did not
move the ratio (0.9424 vs 0.943). Candidates: a Windows-side GPU / timer transient, a rare timer-rate state, other GPU
users during earlier failing runs (this investigation ran on a quiet machine). No TM2 failure reproduced.

## Proposed (needs the human; none applied)
A. Test / contract wording (agent's preference): TM2's strict `event_s <= host_s` assumes one clock; the two are
   independent. A1: `event_s <= host_s * (1 + eps)`, eps set by the human (agent: ~2 % covers what has been seen).
   A2: `0 < event_s <= host_s * k` plus a lower bound (typical ratio 0.95). Either with a TM2 sentence: event and host
   clocks are independent and agree only to a few percent.
B. Code: no defensible fix (clamping would falsify the measurement; delaying resolve hides the disagreement).

## Out of scope noticed
FreeSampler thread active in all runs (no control without it). numba.cuda alone does not compile without importing
parcels.gpu.cuda first (NumPy 2.5 shim, np.row_stack; known DM7) — trap for scratch scripts only.
