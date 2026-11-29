# P4-T4i stale frozen tests (D-128) — test-engineer

Brief: orchestra/briefs/P4-T4i-test-engineer-stale-c6-tests.md. Committed by the conductor, 4be71dc2.
Cost: 30,288 tokens, 14 tool uses, 239 s.

## Result
PASS. Re-frozen 142 files, manifests OK. MANIFEST sha256 7605169764630171ac497759cdabecba2f7a0f45059837e6b8c7b73a9e81950e.
The resume-line form is fixed by the contract: CK11's test idea reads
`KELP path: resumed from checkpoint <path> at step <step_next> device=<value>` (RD2, D-106 (4)). So there is no
contract question.

## Edits
- **C6 line, 6 assertions:** `.endswith("mesh_source=<x>")` -> `"mesh_source=<x>" in <line>.split()`. No device
  assertions added.
  - test_g23_user_script.py:118;
  - test_g23_run_config.py:187, :193, :199, :223, :232.
- **test_g33_resume.py:73:** `... at step 360` -> `... at step 360 device=cpu`.
- **test_g44_plan.py:90:** "MERGE_SPEC v1.51 AS2" is now a separate assertion on the raw message; the numbers are
  still checked through `digits`.
- No ids renamed.

## Runs (main)
- test_g23_run_config 26 passed; test_g23_user_script 7 passed.
- test_g33_resume: 9 passed, 1 failed. `test_saved_config_is_used_the_variables_are_not_read_and_the_log_lines` is a
  KNOWN failure on main until P4-I1a2 merges.
- test_g44_plan: 22 stub. The AS2 fix cannot be exercised until _device.py exists.
