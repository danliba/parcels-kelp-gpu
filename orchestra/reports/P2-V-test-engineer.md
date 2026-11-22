# P2-V Phase 2 VERIFY: full suite on main — test-engineer (sonnet, medium)
Brief: briefs/P2-V-test-engineer-verify.md · Main checkout at 9ad009fe18 · Commits: none
## Result
PASS — all six suites pass on the first run at a clean commit, no overrides, all expected ids.
## Tests
Preconditions: git status only `?? oracle/_search_copy.tmp`; manifests OK; no PYTEST_/ORCHESTRA_ data overrides.
| Suite | Passed / expected | Elapsed | Results JSON (~/.orchestra-results/) |
|---|---|---|---|
| harness | 52/52 | 125.9 s | harness/20261122T132948051383Z-9ad009fe18-main.json |
| data | 35/35 | 209.6 s | data/20261122T133154020099Z-9ad009fe18-main.json |
| mesh | 13/13 | 22.0 s | mesh/20261122T133525344738Z-9ad009fe18-main.json |
| conversion | 161/161 | 68.7 s | conversion/20261122T133547478809Z-9ad009fe18-main.json |
| wfield | 84/84 | 54.9 s | wfield/20261122T133945712555Z-9ad009fe18-main.json |
| kelpstep | 139/139 | 365.6 s | kelpstep/20261122T134041899548Z-9ad009fe18-main.json |
dirty=false in every JSON; kelpstep tree_fp == tree_fp_end.
Recorded properties (kelpstep):
- per_step: 11 states, 10000/10000 bit-identical each (main 9000, edge_surface 500, edge_bottom 500), 0 code mismatches,
  h, v median/p95/max 0.0.
- trajectory_main: day 1 and day 10 h, v median/p95/max 0.0 (n 9000); all 60 matched times 0.0; codes: 0 times with a
  mismatch (main, edge_surface, edge_bottom); trajectory_edge separations 0.0 at all 60 times.
- user_script: script run 1.30 s, median displacement 6026.14 m, 0 deleted.
- run_config: parity max h/v 0.0; default (continuity + fixw) vs parity (continuity + residual) max_v_main 6.5e-4 m.
- Longest test: test_matched_times_are_the_golden_output_times 180.6 s.
## Attempts
1 run per suite.
## Out of scope, noticed
oracle/_search_copy.tmp does not make the tree dirty. orchestra/briefs/P2-A-gate-auditor.md appeared during the runs
(conductor wrote it during VERIFY: repeat of P-8); kelpstep JSON still dirty=false.
Cost: 46,485 tokens, 16 tool uses, 1238 s (sonnet, medium); P2-V0 re-freeze 7,787 tokens.
