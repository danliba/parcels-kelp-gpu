# P5X-T5 attempt 2 — test-engineer: P5c gate tests written and frozen

Cost: see the STATUS log (agent usage notification pending at the time of saving).
Attempt 1: orchestra/reports/P5X-T5-test-engineer-attempt1.md.

## Result
- **Dry run (WC12):** box-wide max |W − (−W_fixed)| outside X-R4E, 31 records = 1.19763e-9 m/s, identical on CPU and
  GPU. That is 0.2395 of abs 5.0e-9 and 0.72 of abs / 3, so it passes.
- **Suites** (orchestra/bin/run python tests/check.py):
  - wfield 92/92 PASS (G1.4c). Results file 0000000377.
  - gpu --gpu 274/274 PASS (G1.4d).
  - kelpstep: 299 passed, 12 failed. All 12 failures are in test_g23d_parity_refusal.py, as intended: WD2 is not
    built yet. Today a residual config is not refused, `parity` is rejected as an unknown key, and the WD7 scan finds
    17 residual writers outside the allowed classes. These are exactly the files the TF table switches in P5X-T7.
  - The 4 G2.3d regression guards pass.
- **Files:**
  - tests/contract/wfield/test_g14c_wc_gate.py and tests/contract/gpu/test_g14d_wc_gate_gpu.py. Both read every
    threshold from tolerances.yaml P5c; no number is typed in.
  - tests/contract/kelpstep/test_g23d_parity_refusal.py.
  - expected_ids: wfield 92, gpu 274, kelpstep 311 (16 new).
  - tests/MANIFEST.sha256 refrozen (183 files).
- **Stub run:** kelpstep stub-failures, 7 failed with no "other" class. That was before the last edit, which added 5
  more expected failures.
- **Manifest check:** FAILS only on the 32 golden "not in manifest p5x/..." entries. These are the P5X-O1 fixtures
  awaiting the human's freeze (Q5X-14). There is no tests/ mismatch.

## Contract questions (for the architect)
1. The WD7 allowed lists (`ALLOWED` in test_g23d) are the test-engineer's reading of PX5 / TF / PX4 / WD4. The helpers
   p2lib.py and _gpulib.py are allowed as helpers. The oracle class is the named residual scripts plus `oracle/p5x/`.
   The architect should confirm or correct them.
2. TF28: test_g33_resume's role-swap case should call the parity helper rather than write the residual text itself.
3. The WD6 unknown-key message listing `parity` is not tested separately; the resolver case implies it.
