# P5-T4c P5a files in kelpstep / output / runloop; `--order reversed` scratch only — test-engineer (sonnet, medium)
Brief: briefs/P5-T4c-test-engineer-p5a-cpu-order.md · Main checkout (no branch) · Commits: none (uncommitted)
Cost: 188,498 tokens, 107 tool uses, 6,191 s (from the agent's returned usage)

## Result
PARTIAL. The four test files and the check.py change are done. `check.py freeze-ids kelpstep output runloop` was
refused by the auto-mode safety check ("Destructive or Unwanted Actions"); the agent did not work around it.
G3.2d passes on main, so it does not meet "fails or skips on stubs".

## What changed
- tests/contract/kelpstep/test_g21c_backend_identity.py (7 functions):
  - W10 10k set to day 10, compared with F-C by time value and particle_id; lon / lat / z bitwise, codes equal.
  - Each test first calls resolve_grid_backend("nemo").
  - Scratch check: with that call bypassed, current main equals F-C (/home/danliba/oracle-scratch/p5t4c/identity_check.out).
- tests/contract/kelpstep/test_g21c_backend_scan.py (17 ids): an AST import scan, with an allow-list of
  parcels.gpu.backend._registry only.
  - The tests fail on stubs only because _registry.py does not exist yet; the real tree has 0 findings.
  - The scanner was checked against planted import forms.
- tests/contract/output/test_g32d_stock_row_groups.py (5 tests): 1,100,000 stock-path particles in one write give
  1 row group, are read by read_particlefile, and are bitwise equal to a 2-row-group copy.
- tests/contract/runloop/test_g33b_forcing_identity.py (12 ids) + helper runloop/_forcing.py. It covers AC12 and
  the D-165 length cases (one entry more and one fewer: ValueError naming `forcing` with both lengths, before the
  per-file comparison). Unchanged copies are hard links.
- tests/check.py (+7 lines): `suite <name> --order reversed` outside scratch mode → stderr message, exit 2, nothing
  runs. Evidence: oracle-scratch/p5t4c/order_refused.txt (canonical, exit 2) and order_accepted.txt (scratch, 2
  passed, record "order": "reversed", "mode": "scratch"). No new test id.

## Tests
Stub failures (main 8f955426 + working tree):

| suite | tests | passed on stubs | stub | assert | code | other | results |
|---|---|---|---|---|---|---|---|
| kelpstep | 242 | 218 | 7 | 17 | 0 | 0 | kelpstep/0000000118-…-8f9554260d-dirty-main.json |
| runloop | 128 | 116 | 0 | 12 | 0 | 0 | runloop/0000000116-…-8f9554260d-dirty-main.json |
| output | 85 | 85 | 0 | 0 | 0 | 0 | output/0000000115-…-8f9554260d-dirty-main.json |

- All new kelpstep and runloop tests fail on stubs.
- All 5 new output tests pass: O1 (one row group per write) is already in src/parcels/_core/particlefile.py.
- Harness: 76 / 77. The failure is test_g01_timing[data], load-dependent, while P5-T4a's GPU runs were active.
  Results harness/0000000120-…-8f9554260d-dirty-main.json.

## Attempts
Harness signature 3498641dc57f: 1 of 5.

## Contract issues
1. G3.2d passes on main (O1 is already implemented): accept it as a regression lock, or another rule.
2. resolve_grid_backend(layout: str) says "the value detect_layout reports", but detect_layout returns a KelpLayout
   dataclass. The GB2 test idea passes "nemo", and the test does too. The contract should name the selecting string.
3. AC4 has no place for an `--order reversed` test; the evidence is scratch runs only.
4. AC12: the test requires the message to name "size" when sizes differ. Which item is named when both size and
   sha256 differ?
5. The identity test also checks the GB2 binding (device_module "parcels.gpu.cuda._nemo"). This is beyond GB4 / GB6 (2);
   it is what makes the identity run fail on stubs.

## Out of scope, noticed
- The kelpstep stub run waited about 471 s for the machine lock.
- The runloop run took about 33 min under shared load.
- freeze-ids not run (refused, above). Expected additions: kelpstep +24 (242), runloop +12 (128), output +5 (85).
