# P3-T2 check.py evidence rules and heavy-suite lock — test-engineer (sonnet, medium)
Brief: briefs/P3-T2-test-engineer-checkpy-evidence.md · Worktree branch: none (main checkout) · Commits: conductor commit after this report
Cost: not returned (the session ended during the one-week pause; the agent's final message was lost).

Reconstructed by the conductor on 2026-11-28 from the files and results on disk (as P2-T2d, D-061 precedent).

## Result
PASS — the done criterion is met: `check.py gates P3a` gives G0.1a and G0.6a PASS. P0 G0.1 and G0.6 also still PASS.

## What changed
- tests/check.py (+162/-16): v1.37 MP1-MP4 and MP6: heavy suites take the exclusive machine lock, with `peak_rss_mb` and `heavy` per run, and a warning
  when a non-heavy suite peaks above 1500 MB. E1-E6: reject_reason applied to fresh runs, one run per suite per `gates`
  invocation, incomplete or killed runs rejected, evidence file and exitstatus per row. New subcommand `stub-failures`.
- tests/contract/conftest.py (+57): evidence support for the above.
- tests/contract/harness/test_g01a_evidence.py (new, 6 ids in G0.1a), test_g06a_heavy_lock.py (new, 3 ids in G0.6a).
- tests/contract/expected_ids/harness.json: the new ids (harness now has 61 tests).
- tests/MANIFEST.sha256: re-frozen. `verify_manifests check` shows no mismatch in the tests scope.

## Tests
- Agent run, in a scratch detached worktree at 353ca9ab plus these files (script scratchpad/p3t2_wt_gates.sh):
  - gates P3a: G0.1a PASS and G0.6a PASS, evidence harness/20261122T205739214431Z-353ca9abc1-dirty-HEAD.json, exit 0.
  - G1.1b, G2.1a, G2.2a and G2.3a FAIL with missing files only. Those tests are P3-T4's, so this is expected per the brief.
  - gates P0: G0.1, G0.4, G0.5, G0.5b, G0.6 and G0.7 PASS.
  - G0.2 FAIL in data/test_g02_golden_manifest::test_verify_manifests_check_passes_with_golden_frozen. Cause: the
    F-O golden files (p3/parcels_schema) are approved (D-076) but not yet frozen into the golden manifest. This is not a
    check.py defect, and it clears at the P3-T3c golden freeze.
- Conductor rerun on main at db7d8106 with these files: harness 61/61 in 217.5 s,
  ~/.orchestra-results/harness/20261128T183731338988Z-db7d81061f-dirty-main.json.

## Attempts
No P3-T2 entries in attempts.jsonl (the agent ran suites without --task). Within budget by the run count (9 harness
result files on 2026-11-22 20:40-21:00 UTC, the last ones passing).

## Contract issues
None recorded. Observation: suite conversion peaked at 3577 MB and data at 1673 MB, though neither is heavy. check.py
warns and makes no change, because a flag change is a contract change. Carried to the gate summary.

## Out of scope, noticed
A leftover detached worktree remains at /tmp/claude-1000/-home-danliba-parcels-gpu/804518f8-99d7-412c-bb70-5c06836901a7/scratchpad/gwt.
Removing it is the human's job.
