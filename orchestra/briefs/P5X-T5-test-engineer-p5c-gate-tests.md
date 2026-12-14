# P5X-T5 — test-engineer: P5c gate tests, the WC12 dry run, freeze (DRAFT brief — spawn only after P5X-T4)

## Goal
Write the P5c tests of the approved v1.81:
- `tests/contract/wfield/test_g14c_wc_gate.py` (G1.4c, CPU, WC1-WC11);
- `tests/contract/gpu/test_g14d_wc_gate_gpu.py` (G1.4d, GPU device array copied back, CPU == GPU bitwise);
- `tests/contract/kelpstep/test_g23d_parity_refusal.py` (G2.3d, the WD2 refusal and the WD7 scan).

Add the expected_ids for wfield, gpu and kelpstep.

Run the WC12 dry run before the freeze: the box-wide per-day max |W − (−W_fixed)| outside X-R4E, over all 31
records, CPU and GPU, in m/s. If it is above abs/3 of the approved tolerance, stop and report; the conductor takes it
to the human (no widening).

Expected state on today's code:
- G1.4c and G1.4d PASS;
- G2.3d FAILS, because the refusal is not built yet (tests before code). It goes into the P5c rule as approved.

Freeze tests/MANIFEST.sha256. Units: m/s only.

## Files to read
- v1.81 (WC*, WD2, WD7, PX*, TF46);
- gates.yaml and tolerances.yaml P5c;
- the PL-1b scripts in /home/danliba/bench-runs/p5x-pl1b-evidence/ (how CPU and GPU W were obtained);
- tests/contract/gpu/test_g41_record_upload.py;
- tests/contract/wfield/*.

## Files you may write
- the three test files;
- tests/contract/expected_ids/{wfield,gpu,kelpstep}.json;
- tests/MANIFEST.sha256 (refreeze).

## Tests that must pass
- `orchestra/bin/run python tests/check.py --suite wfield` and `--suite gpu --gpu`: the new ids PASS;
- kelpstep: G2.3d is collected and fails for the documented reason only.

## Attempt budget
5.

## Dependencies
P5X-T4 committed.

## Out of scope
- the WD2 build;
- switching existing tests (P5X-T7);
- fixtures.

## Timing rule
No gate or heavy run between 01:30 and 03:00 CET.

## Report
orchestra/reports/P5X-T5-test-engineer.md.
