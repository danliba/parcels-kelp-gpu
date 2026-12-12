# P5-T1x write D-209: OPEN-116 (b), (P1)-(P4), old-checkpoint rule — architect (opus, high)
Brief: briefs/P5-T1x-architect-d209.md · Worktree branch: none (main checkout) · Commits: conductor
Cost: 187,042 tokens, 88 tool uses, 597 s (from the agent's returned usage)
## Result
PASS. YAML parse OK; `git apply --check orchestra/archive/P5-T1x-stub-lifetime_s.diff` OK (conductor).
## What changed
MERGE_SPEC: header, change log; C2 pointer to new diff; C3 (P1) default lifetime_s = none; CK7 (P3) format stays 1,
old checkpoints load with None and continue bit-identically (CK12 scope), test ideas; HD4 `h2d:lifetime` = slot_state
only (OPEN-116 (b)); PW9 (P2) pointer; BL5 OPEN-116 (b) clause + (P4) note + test idea (cohort of 10 at step 180,
never retires in 216 steps); BL6 (P4); BL7 (P3) rule in bold with GPU / CPU test ideas; tolerance table rows; OPEN-116
"Decided (b), D-209"; (P1)-(P4) approved.
tolerances.yaml: new P5b.G3.1b legacy_checkpoint (F-C ~/data/golden/p4/cpu_ref/resume/ck_day5.npz, gate-P3 CPU build,
resumed to day 10 vs F-C traj/w10_10k.npz at 30 times, abs 0 rel 0, lifetime_s None) and P5b.G4.2d legacy_checkpoint
(F-G restart_i/i1_ckpt.npz, steps 360 -> 720 via ck13_driver vs i2_s720.npz and i2_call0.parquet rows, abs 0 rel 0,
lifetime_s None); comments. gates.yaml: comments only. New orchestra/archive/P5-T1x-stub-lifetime_s.diff (P5-T1v hunks
+ resolve_run_config / load_run_config docstrings incl. "Keys:" list).
## Tests
None (no Bash).
## Attempts
1 of 1.
## Contract issues
1. CPU variant found: F-C ck_day5.npz (gate-P3 build; already resumed by P4.G4.1 cpu_to_gpu_resume).
2. Stub docstring "Keys:" list also gains lifetime_s (restates C2). Conductor: accepted (consistent with the approved
   C2 rule; docstring only).
3. Diff blank context lines empty (git apply --check passes).
4. (P3) format-version test idea has no tolerance quantity naming it (lifetime_config covers the meta key only).
5. For P5-T4l: both new tests fail today by the stated mode (no lifetime_s field); bitwise parts pass today; tests go
   into the two gated files; CK11 (i) WARNING expected (checkpoints predate `forcing`); resume pclass as saved (CK11 (2)).
## Out of scope, noticed
HD2 (vii) text not marked plain-path only; P5-T1v change log names the old diff (history); CPU legacy test adds ~5
simulated days of 10k W10 to runloop.

## P5-T1x-apply (D-205)
lifetime_s stub applied to src/parcels/kelp/run/interfaces.py in the BL merge commit; byte-identical to the file tested on p5-bl-cand.
Cost: 29,976 subagent tokens, 8 tool uses, 40 s (recorded by conductor).
