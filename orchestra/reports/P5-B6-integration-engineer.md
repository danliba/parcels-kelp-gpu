# P5-B6 — integration-engineer — built-in lifetime (BL1-BL11)
Branch worktree-agent-aae36e0d379979e50 @ 51a4ae22: _run.py, kelp/io/_io.py, bench/soak.py. Stub (P5-T1x) applied in
the worktree, not committed. No device code. One python heredoc edit denied, redone with Edit.
Implementation: BL1 / C2 / C6 / BL8 lifetime_s validated (finite, 0 < T <= 2^52), C6 log line; BL2 K_T exact rational,
_RetireSchedule (n_del = r + K_T - 1, O(1) head check), filled at activation on CPU and GPU; BL3 / BL4 / BL6 state 30
for retiring rows after K5 (5), Delete path / U6 writes RETIRED (plain GPU: slot RETIRED directly); BL5 plain GPU:
mirror write + h2d "lifetime" of slot_state + launch list, one remove_indices pass after HD2 (vi); no h2d:lifetime with
user kernels (D-209 P4); BL7 lifetime_s in checkpoint meta only when set, schedule rebuilt from ACTIVE slots on resume,
old checkpoints load None; BL9 soak runs [KELP] only, lifetime_s in kelp_soak.toml, deletion record from the schedule.
Suites (--task P5-B6): runloop 173/187 (14 G3.1b failures: ParticleSetWarning from stock _warn_outputdt_release_desync
under pyproject filterwarnings=error; the reference run raises it too -> Q2 at the top of STATUS); kelpstep 294/295
(speed test only); output pass; gpu 265/265; bench/test_soak.py 27 passed (no "bench" suite in check.py). G4.2d: run by
the conductor. Known edge: a user kernel resetting state 30 -> 0 on a retiring row leaves the slot active (not handled).
## Cost
166,533 tokens, 75 tool uses, 15,266 s (agent usage as returned).
