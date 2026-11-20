# P0-T1 Harness, data and mesh tests — test-engineer (sonnet, medium)
Goal: write the Phase 0 tests named in orchestra/contracts/gates.yaml section P0, with exactly the file names listed
there (D-009 naming: tests/contract/<suite>/test_g<NN>[b]_<topic>.py), implementing tolerances.yaml P0 and the
conventions, crop rule, schema, windows, test piece and subsets of MERGE_SPEC "Derived mesh for KELP (Phase 0)".
Then freeze: `python3 -I orchestra/bin/verify_manifests.py freeze tests`.
- harness: G0.1 (timing on the PIECE dataset, warm run gated, cold reported; nested runs use a scratch ORCHESTRA_RESULTS),
  G0.4 automated part only (guard selftest; synthetic hook inputs for --project and --as <each agent>; planted change and
  planted extra file in a SCRATCH CLONE — never in this checkout), G0.6 (locks), G0.7 (import isolation in a scratch
  clone/worktree; results path). G0.3 and G0.4p are in P2b: no tests for them now.
- data: G0.2 (golden exists per layout ~/data/golden/p0/{parcels,kelp,analytic}/ + PROVENANCE.json; manifest verifies),
  G0.5 (crop rule incl. rule 4 / R, KELP reader vs raw via orchestra/bin/run-oracle subprocess, masks, provenance).
- mesh: G0.5b. The Fix_W re-implementation is NOT yours: call the oracle-keeper's reference script
  oracle/fixw_mesh.py (P0-T2) through orchestra/bin/run-oracle into a temp dir, with the slice from PROVENANCE.json; do
  not import the fork, kelp or tools/make_kelp_mesh.py in mesh tests (R-001). If oracle/fixw_mesh.py is not there yet,
  those tests SKIP with a clear reason.
Data-dependent tests (derived files, golden, oracle script absent) SKIP with a clear reason; harness tests must PASS now.
Evidence hygiene (architect report r1 issue 8, D-009): record the -k expression and ORCHESTRA_P0_DATASET in every results
JSON, and make `check.py gates` ignore results produced with -k or with a non-default dataset (it then re-runs the
suite). This tightens gate evidence; do not loosen anything else in check.py; keep its CLI.
Guard note: the guard resolves relative paths against the session's start directory and does not expand shell
variables; use literal absolute paths in Bash commands that write files.
Files to read: _common.md; orchestra/contracts/{gates.yaml,tolerances.yaml,MERGE_SPEC.md}; orchestra/DECISIONS.md
(D-001..D-013); ORCHESTRA.md sections 5, 7 (Phase 0), 9; tests/check.py; orchestra/bin/{run,run-oracle,lock.py,
pytest_results.py,verify_manifests.py,guard.py} (read only); for G0.5: E/kelp/readers/nemo/reader.py:150-780,
_mesh.py:16-230, _layout.py:200-430 (KELP read path named in tolerances forcing_kelp).
Files you may write: tests/contract/**, tests/check.py, tests/MANIFEST.sha256 (via freeze), ~/.orchestra-results/
(only through check.py). Do not commit.
Tests that must pass: `orchestra/bin/run python tests/check.py suite harness --task P0-T1 --budget 5` all PASS;
suites data and mesh collect with SKIP reasons only; `check.py gates P0` runs and reports (FAIL expected for data/mesh).
Attempt budget: 5.  Dependencies: contract v0 committed (conductor).
Out of scope: Phase 1+ tests; G0.3/G0.4p (P2b); editing orchestra/bin or contracts (contract gap -> stop and report).
Report path: final message -> orchestra/reports/P0-T1-test-engineer.md (conductor saves and adds Cost).
