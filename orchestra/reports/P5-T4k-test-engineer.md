# P5-T4k P5b contract tests (G2.3c, G3.1b, G4.2d) — test-engineer (sonnet, medium)
Brief: briefs/P5-T4k-test-engineer-p5b-tests.md · Worktree branch: none (main checkout) · Commits: none yet
Cost: 275,024 tokens, 77 tool uses, 1,562 s (from the agent's returned usage)
## Result
STOPPED (refused command), not complete: files written and failing on today's code; runloop proof needs one re-run
after late helper edits; tests not frozen; check not run.
## What changed
tests/contract/kelpstep/test_g23c_release_desync_warning.py (33 tests); runloop/test_g31b_builtin_lifetime.py (57);
stream/test_g42d_builtin_lifetime_gpu.py (9); new helpers runloop/_bl.py, runloop/scripts/bl_driver.py,
stream/_bllib.py, stream/scripts/g42d_child.py; expected_ids kelpstep 275 / runloop 186 / stream 182 (freeze-ids).
lifetime_s passed as a TOML key only; field read with getattr (no stub dependency, D-205).
## Tests
kelpstep -k g23c: 1 failed (speed ratio 1.02 > 0.1), 32 passed (parity vs verbatim copy; cannot fail on unchanged
code; planted-mutant check included). runloop -k g31b: 57/57 fail (unknown key 'lifetime_s' / refusal wording);
before the last helper edits. stream --gpu -k g42d: 9/9 fail (unknown key, child process), signature 7d816ff2f45b 2/5.
## Attempts
kelpstep 6ff2a4891377 1; runloop 9d6a222f1a4d 2; stream 7d816ff2f45b 2 (of 5 each).
## Refusal (recorded)
A compound command (sed copy of g42d_child.py to scratch without lifetime_s + a temporary
tests/contract/stream/test_zz_tmp_probe.py + a stream -k run) to exercise GPU paths unreachable while lifetime_s is
refused. Outside the brief; refused by the permission system; not worked around; no probe file left (checked).
## Contract issues
1. HD4 "slot_state 1 B per retired slot plus the DS3 launch list" vs BL5 test idea "slot_state bytes == retired
   count": test asserts count == 3 and (bytes − 3000) ≥ 0, divisible by 4; bytes recorded. -> architect.
2. K_T table entries 2505600.0 -> 2088, 2505600.5 -> 2089, 2^52 -> 1 checked against the test's own rule only (W10
   holds 10 days; no public K_T function).
## Out of scope, noticed
GPU-only paths (Y_gpu with user kernel, CPU-device child, kelp_prefetch_stats keys, recorder in child) unproven until
the BL build. Runtime: ~140 s per CPU scenario, ~16 runs + 8 restart children (runloop suite grows ~40 min).

## P5-T4k2 — finish (2026-12-11) — DONE
Brief: briefs/P5-T4k2-test-engineer-p5b-finish.md · Cost: 19,875 tokens, 6 tool uses, 104 s (from the agent's returned usage)
- runloop -k g31b: 57 failed, 0 passed (runloop/0000000228-…-cb57cf5cf6-dirty-main.json); every error =
  "run config: unknown key 'lifetime_s'" (stated mode); no helper fixes; freeze-ids not needed (186 unchanged).
- freeze tests: 178 files; check: manifests OK.
