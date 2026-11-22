# P2-T3c Test fix during BUILD: layout construction (D-062) — test-engineer (sonnet, medium)
Brief: briefs/P2-T3c-test-engineer-layout-fix.md · Main checkout · Commits: conductor
## Result
PASS — bad layouts (periodic=True; fold="T") built bypassing __post_init__; outcome unchanged (ValueError from build_step_mesh).
## What changed
tests/contract/kelpstep/test_g21_step_mesh.py, one test body only (loop over two overrides; comment cites D-062). Same
test id; expected_ids unchanged (139). tests/MANIFEST.sha256 re-frozen (63 files).
## Tests
Stubs: the test fails with NotImplementedError from the build_step_mesh stub (interfaces.py:126), not from layout
construction; kelpstep 10 pass / 129 fail as before. manifests OK (conductor re-checked).
## Attempts
1 of 3.
## Contract issues
none
Cost: 15,534 tokens, 10 tool uses, 204 s (sonnet, medium).
