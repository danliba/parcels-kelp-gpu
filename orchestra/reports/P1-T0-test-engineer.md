# P1-T0 check.py gate-evidence fix — test-engineer (sonnet, medium)
Brief: briefs/P1-T0-test-engineer-checkpy-evidence.md · Main checkout (no worktree) · Commits: conductor commit after a6dbf71a
Cost: 69,241 tokens, 24 tool uses, 580 s (conductor, from agent usage)
## Result
PASS — rules 1-8 implemented; harness 52/52, data 35/35, mesh 13/13; tests re-frozen (29 files); gates P0 all PASS.
## What changed
- tests/check.py: new results fields pytest_env, pytest_cmd, data_env, derived_manifest_sha256, golden_manifest_sha256,
  tree_fp / tree_fp_end (sha256 of `git diff HEAD --binary` + untracked names and content hashes, __pycache__ skipped),
  config_sha256 (tests/conftest.py, tests/contract/conftest.py, pyproject.toml). latest() rejects: other commit/branch,
  missing new fields (old files incl. the 4 scratch-data runs), kexpr, PYTEST_ADDOPTS/PYTEST_PLUGINS, -k/-m/-x/--lf/--sw/
  --deselect/--maxfail in pytest_cmd, non-default data variables, tree_fp(_end) != current, config or data-manifest hash
  change. gates re-run drops PYTEST_ADDOPTS, PYTEST_PLUGINS and the four data variables (ORCHESTRA_RESULTS recorded,
  not dropped: harness tests need scratch results). P gates: expected ids = frozen ids filtered by gates.yaml prefixes;
  FAIL on missing / unexpected / failing ids, on a missing frozen file, or on a pyproject.toml / tests/conftest.py hash
  differing from freeze time. Gate rows add unexpected, expected_count, tree_fp. New subcommand `freeze-ids [suite ...]`.
  Command line otherwise unchanged. Docstring updated; /mnt/t comment fixed.
- tests/contract/expected_ids/{harness,data,mesh}.json (new): 52, 35, 13 node ids + config hashes at freeze.
- tests/contract/harness/test_g01_results_written.py: 7 new tests (full default run is evidence; selection runs;
  expected ids decide; non-default data roots; changed data-manifest/config hash; tree fingerprint; config change since
  freeze) + existing test_gates_use_only_valid_evidence freezes ids in its scratch clone.
- tests/MANIFEST.sha256 re-frozen (29 files).
## Tests
- harness `suite harness --task P1-T0 --budget 5`: 52/52 (96.5 s). data 35/35, mesh 13/13 (one earlier data run 34/35:
  test_verify_manifests_check_passes_with_golden_frozen before the re-freeze; expected).
- Old-check.py failure record: HEAD's check.py copied in temporarily; all 7 new tests FAILED on behaviour; new check.py
  restored byte-identical.
- verify_manifests freeze tests (29 files), check -> manifests OK.
- gates P0 (dirty tree at a6dbf71aab): 7/7 PASS, ~/.orchestra-results/gates-P0-a6dbf71aab.json.
- G0.1 warm nested times on ext4: harness 16.09 s, data 8.05 s, mesh 4.60 s (limit 60 s; P0 was 49.1 s on /mnt/t).
## Attempts
One failing signature (data, stale tests manifest before re-freeze), 1 of 5.
## Contract issues
none (no gates.yaml change needed).
## Out of scope, noticed
- I3-1: tests/conftest.py and pyproject.toml still outside the tests manifest scope (verify_manifests.py:38-40, human);
  check.py mitigation only (gates FAIL on change, verify_manifests check does not). v0.4.
- pytest_env records PYTEST_CURRENT_TEST / PYTEST_VERSION when check.py runs nested inside pytest (noise, not rejected).
- After any contract-test edit: `check.py freeze-ids` before `verify_manifests freeze tests` (in the docstring).
