# P4-I1a2 resume line device=, SB3 copy (D-128) — integration-engineer

Brief: orchestra/briefs/P4-I1a2-integration-resume-line-sb3.md (amended D-129).
- Branch worktree-agent-a759ccd028e4ca543: merge 8c6216b9 (the P4-I1a branch, no conflicts) + code dbaad5f8.
- MERGED into main with P4-I1a: 2a45bf93.
Cost:
- first spawn (could not reach the other worktree): 12,842 tokens, 4 tool uses;
- retry: 51,483 tokens, 40 tool uses, 2,927 s.

## Result
PASS.
- **Resume line:** `_run.py` `_resumed_run` logs
  `KELP path: resumed from checkpoint <path> at step <n> device=<device>` (CK11 / RD2).
- **SB3:** `_conversion.py` has a private `_decode_land(values, kind, fill, copy)`.
  - Public `decode_land` = copy=True, unchanged: always a fresh array, so there is no contract question.
  - Only `_velocity_from_raw` (face_velocities, face_velocities_from_sgrid) uses copy=False. It only reads the decoded
    array and returns a new array from np.where.
  - read_tsw keeps the public call.
  - No test asserts aliasing.
- **Left for P4-I1b:** SB2 (2) (the queue flag in kelp_output_codes).

## Suites at clean dbaad5f8
| Suite | Result | Results file |
|---|---|---|
| runloop | 116/116 | seq 26 |
| output | 80/80 | seq 27 |
| conversion | 183/183 | seq 28 |
| kelpstep | 215/218 | seq 29 |
| wfield (run by the conductor, merge check) | 84/84 | seq 30 |

The kelpstep failures are the known out-of-scope three:
- test_g23b_mixed_paths x2 (MX1 -> P4-I1b);
- test_g23b_no_cuda_import::test_cx2 (parcels.gpu.cuda._step -> P4-B2).

## Conductor merge check
- `verify_manifests branch`: 4 files, 0 outside the engineering paths. `check`: OK.
- All results files are commit dbaad5f86e, dirty false.
- The seven D-121 tests pass. D-122 (2) applies from 2a45bf93.

## Note
The brief's check command needs `python`: `orchestra/bin/run python tests/check.py suite <name> --task <id>`.
