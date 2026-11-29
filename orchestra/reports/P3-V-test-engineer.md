# P3-V — test-engineer — Phase 3 VERIFY (report saved by the conductor from the final message)

Head 08e5e56528, main, clean. Pre-checks:
- `git status` empty;
- manifests OK;
- no PYTEST_ or ORCHESTRA_* overrides.

Every JSON has dirty=False, tree_fp == tree_fp_end (empty diff), kexpr None and dataset peru.

| suite | expected | passed / failed / skipped | elapsed | peak RSS | results (~/.orchestra-results/) |
|---|---|---|---|---|---|
| harness | 61 | 61/0/0 (run 2; run 1 60/1/0, see flaky) | 142.7 s | 1086 MB | harness/20261129T001834181933Z-08e5e56528-main.json |
| data | 35 | 35/0/0 | 216.3 s | 1673 MB | data/20261129T002059683536Z-08e5e56528-main.json |
| mesh | 13 | 13/0/0 | 23.1 s | 1268 MB | mesh/20261129T002444975171Z-08e5e56528-main.json |
| conversion | 183 | 183/0/0 | 122.3 s | 3577 MB | conversion/20261129T002511479708Z-08e5e56528-main.json |
| wfield | 84 | 84/0/0 | 153.9 s | 4740 MB | wfield/20261129T002716728870Z-08e5e56528-main.json |
| kelpstep | 174 | 174/0/0 | 1678.5 s | 8134 MB (heavy) | kelpstep/20261129T002953727974Z-08e5e56528-main.json |
| output | 80 | 80/0/0 | 390.4 s | 4616 MB (heavy) | output/20261129T010018040659Z-08e5e56528-main.json |
| runloop | 102 | 102/0/0 | 1719.1 s | 5112 MB (heavy) | runloop/20261129T010654449532Z-08e5e56528-main.json |

FLAKY:
- harness run 1 (harness/20261129T001534547321Z-08e5e56528-main.json) failed
  tests/contract/harness/test_g01_results_written.py::test_selection_runs_are_not_evidence.
- The failing assertion was "the gates re-run must drop PYTEST_ADDOPTS", with the recorded value `--lf`. Signature
  bf6252eb2c9f, 1/5.
- Suspected cause (not confirmed): dependence on .pytest_cache lastfailed state.
- Run 2 passed 61/61 on the same tree. This is an evidence-integrity test, so it is listed for the audit.

Memory warnings (non-heavy limit 1500 MB): data 1673, conversion 3577, wfield 4740 MB. check.py says "a flag change is a
contract change (gates.yaml `suites`)". kelpstep: 2 NumbaPerformanceWarning.

Recorded properties: the runloop JSON extra is empty; the output JSON holds 13 G3.2b entries (SC2, SC3, SC4, SC6 numbers).
They are copied into orchestra/reports/P3-G3.2c-reported.md by the conductor.

Notes:
- The guard blocked one heredoc as a false positive; the agent rewrote it as script files.
- No gates were run by the agent.

Cost: 53,128 tokens, 48 tool uses, 4860 s.

Conductor, after VERIFY, at the clean 08e5e565:
- `check.py gates P3a`: G0.1a, G0.6a, G1.1b, G2.1a, G2.2a, G2.3a PASS (~/.orchestra-results/gates-P3a-08e5e56528.json);
- `check.py gates P3`: G3.1, G3.2a, G3.2b, G3.3 PASS; G3.2c REPORT (~/.orchestra-results/gates-P3-08e5e56528.json).
The gates were run before the audit because gate evidence must match HEAD and the audit adds commits (orchestra/ only).
