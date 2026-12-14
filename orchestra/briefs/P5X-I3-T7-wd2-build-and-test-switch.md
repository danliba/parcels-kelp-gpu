# P5X-I3 + P5X-T7 — integration-engineer (WD2 build) and test-engineer (test switch), one merge (DRAFT brief — after P5X-T5 and P5X-O1 approval)

## P5X-I3 — integration-engineer (worktree)
Build WD2 as approved (OPEN-122):
- `load_run_config` refuses a residual config unless `parity = true`;
- one WARNING when a parity config is accepted;
- resume is exempt.

Also the docstring lines of `resolve_run_config` and `load_run_config` (WD6, D-205 practice).

- **Files you may write:** src/parcels/kelp/run/_run.py (and the stub docstrings only as WD6 allows).
- **Tests that must pass:** P5c G2.3d, plus the kelpstep and runloop suites, after P5X-T7's switch on the same branch
  state.
- **Attempt budget:** 5.

## P5X-T7 — test-engineer (main checkout; conductor approval of the frozen-test change, logged in DECISIONS)
WD5: split the helpers (p2lib PARITY, _gpulib gpu_run_env, _rl, _bl.write_cfg) into parity and non-parity. Then:
- switch the TF rows: (ii) to fixw, and (i) and KX to the parity helper with `parity = true`;
- update the metadata asserts:
  - test_g32a_schema l. 236;
  - test_g33_checkpoint_file l. 179;
  - test_g33_resume l. 68-75;
- point the tests at F-C2, F-W2, F-B2 and F-G2;
- refreeze.

## Merge
One merge (D-205 style). The conductor runs `verify_manifests.py branch`, then `check`, then the task suites.

## After the merge
Gates P4a, P4, P5a, P5, P5b and P5c on the merged head, outside 01:30-03:00 CET. P5c PASS is required before Phase 6.

## Reports
orchestra/reports/P5X-I3-integration-engineer.md and P5X-T7-test-engineer.md.
