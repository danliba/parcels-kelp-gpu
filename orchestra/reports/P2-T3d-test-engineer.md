# P2-T3d Test fixes during BUILD: two kelpstep test defects (D-063) — test-engineer (sonnet, medium)
Brief: briefs/P2-T3d-test-engineer-two-test-defects.md · Main checkout · Commits: conductor
## Result
PASS — both defects fixed, outcomes unchanged; kelpstep 139/139 on main 0066a7fa.
## What changed
- test_g22_derivation.py:155, :158: ast.walk(value) guarded for value None (second call, "reason" check, had the same flaw).
- test_g22_status.py:225: use ec["info"] (already a dict from p2lib).
## Tests
Both targets pass, no assertion failure (no code finding). kelpstep 139/139:
~/.orchestra-results/kelpstep/20261122T131213447066Z-0066a7facb-dirty-main.json. Ids unchanged. Tests re-frozen (63);
manifests OK (conductor re-checked).
## Attempts
1 of 3.
## Contract issues
none
Cost: 14,226 tokens, 9 tool uses, 375 s (sonnet, medium).
