# P6-T2h test-engineer report: G6.10 INFO-line path normaliser + tests refreeze to v1.99
Brief: briefs/P6-T2h-test-engineer-g610-path-refreeze.md · Saved by the conductor (condensed). Commit 31808617 (main).

## Changes
- tests/contract/biogpu/_bglib.py: `_RESUMED_RE` + `norm_info_line`, applied to both sides of the "KELP path:" /
  "KELP device plan:" lines. Only <path> in "resumed from checkpoint <path> at step <n> device=<d>" is normalised;
  the step, the device and all other lines stay exact. Matches v1.99 BS14 / P6.G6.10 (no question).
- New tests/contract/biogpu/test_g610_info_normaliser.py: 3 tests, all pass.

## Runs
- biogpu --gpu -k "info_normaliser or g610": 4 passed, 4 failed (0000000073). The 4 failures (identity and dry-ring
  ×cpu/cuda) are the stub NotImplementedError (kelp_biology_state, run_child.py:126), not the path.
- 0000000072: a run without --gpu collected nothing (counts 1/5).

## Freeze
- `verify_manifests freeze tests`: 213 files.
- `check`: only the 71 expected "golden: not in manifest p6/..." problems (re-checked by the conductor).

## Notes
- No expected_ids file exists for bio / biogpu; no freeze-ids run.
- The commit carries a "Co-Authored-By: Claude Sonnet 5.5" trailer (the agent's own; noted, not rewritten: no
  history rewrite).
- No guard refusal.

Cost: 36,001 tokens, 20 tool uses, 185.9 s (agent usage).
