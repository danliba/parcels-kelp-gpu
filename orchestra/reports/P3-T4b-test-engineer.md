# P3-T4b output suite (G3.2a, G3.2b) and P3a test files — test-engineer (sonnet, medium)
Brief: briefs/P3-T4b-test-engineer-output-p3a.md · Worktree branch: none (main checkout) · Commits: at the step-3 commit (P3-T4c)
Cost: 360,540 tokens, 124 tool uses, 3054 s.
## Result
PASS (not frozen). Output has 80 tests, and the P3a files add conversion +22 and kelpstep +33. No suite has class "other".
## What changed
- tests/contract/output/:
  - _out.py;
  - scripts/p3_parcels_schema_kelp.py (one-token F-O copy);
  - scripts/oracle_read.py;
  - test_g32a_{schema, stock_reader, rows};
  - test_g32b_{edge_counts, multistep_counts, analytic, nonfinite}.
- P3a files: conversion/test_g11b_tsw_frame.py; kelpstep/test_g21a_math_mode.py, test_g21a_forcing_setup.py,
  test_g22a_step_pins.py, test_g23a_kernel_plugin.py.
- expected_ids: output 80, conversion 183, kelpstep 172.
## Tests (stub-failure record)
| Suite | Tests | Passed | stub | assert | code | other |
|---|---|---|---|---|---|---|
| output | 80 | 10 | 3 | 67 | 0 | 0 |
| kelpstep | 172 | 166 | 4 | 2 | 0 | 0 |
| conversion | 183 | 165 | 0 | 10 | 8 | 0 |

Passing tests are explained as follows:
- Output, 10 passing:
  - 3 F-O script text tests;
  - 5 F-A fixture-only checks;
  - 2 mechanism self-tests.
- Kelpstep, 27 of the 33 new tests pass on merged code: step_pins (14), kernel_plugin (9), math_mode (3 of 4), and one W10 grid_W run.
  - The 6 that fail are 4 record_builds (stub), AU6 (assert) and the AU1 parallel=True scan (assert).
- Conversion g11b: 4 of 22 pass (W frame-cell refusals already exist).
Results: output 20261128T192639229031Z-499677fcc9, kelpstep 20261128T193511480419Z-499677fcc9, conversion 20261128T191548788078Z-eaaaa17e70.
## Contract issues
1. AU1 says "no parallel=True (M5)", but M5 only forbids parallel float reductions. Merged code has parallel=True at
   gpu/step/_cgrid.py:208 and _search.py:282, 590, 1619, 1884. This goes to the HUMAN, and P3-T1h writes the options.
2. The T = 0 pair: SC2 (1) and SC4 (1) say "every write time", but SC1/O3 give (4, 0) at T = 0. The tests follow SC1/O3.
   This goes to P3-T1h as a clarification.
3. AU6 and AU8 message formats are unspecified. The tests use loose regexes, and the conductor accepts them (D-089).
## Out of scope, noticed
- .gitignore:8 `output` ignored tests/contract/output/. The conductor added `!tests/contract/output/`.
- conftest classifies a failure whose innermost frame is the Cython file scipy _ckdtree.pyx as "other" (relative-path resolution).
  The workaround is pytest.fail wrapping in test_g32b_nonfinite. A conftest fix is optional in P3-T4c.
- The conversion suite peaks at 1690 MB (non-heavy limit 1500 MB). This is carried to the gate summary.
- The agent used system python3 once for a text substitution, and nothing was executed with it.
