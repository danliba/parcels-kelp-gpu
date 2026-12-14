# P5X-T5 attempt 1 — test-engineer: P5c tests; STOPPED before the freeze (WC12 dry run above the limit)

Cost: 156,729 tokens, 57 tool uses, 429 s.
Evidence: /home/danliba/bench-runs/p5x-t5-dryrun/ (dry_cpu.json, dry_cpu.py, dry_gpu.py; the conductor copied them
there from the scratchpad).

## Dry run (WC12): per-day max |W − (−W_fixed)| outside X-R4E, 31 records, m/s
- **Box-wide max, CPU and GPU: 1.19763e-9 m/s**, on record 9 at (k, j, i) = (41, 358, 235). Ratios:
  - to abs_e = 1.0e-9: 1.198;
  - to abs_e / 3: 3.59.
- Only record 9 exceeds 1.0e-9, at 2 points.
- Other records: daily max 6.86e-10 to 9.93e-10 (record 17: 9.931e-10 at (45, 198, 291); record 0: 9.448e-10).
- Points above abs_e / 3: about 1,630-2,350 per record.
- Column max over the box: median 8.5e-11 to 8.9e-11 m/s; p95 2.2e-10 to 2.3e-10 m/s.
- CPU == GPU bitwise: 0 differing values out of 7,418,970 on every record.
- Surface, floor (k = nlev) and every k ≥ nlev: exactly 0 on all records, CPU and GPU (D-256 holds).
- Self-checks:
  - X-R4E is still needed: its smallest per-record column max is 1.64e-7 m/s.
  - The residual W is detected on every record: smallest surface max 1.0e-4, smallest max over E 5.4e-7 m/s.
- Facts:
  - C_wet = 121,243; C = 121,236;
  - X-R4E = {(111..117, 371)};
  - nlev = mbathy_raw everywhere;
  - the golden's times and its mbathy_raw match M31 and the mesh.

**Consequence.** With the approved abs 1.0e-9 m/s, the CPU and GPU equality tests would FAIL on today's code (record 9
only). The agent did not widen anything. The decision goes back to the human (D-254 precondition: the dry run must be
≤ abs / 3, otherwise back to the human).

## Files written (UNFROZEN, untracked, left in the working tree)
- tests/contract/wfield/test_g14c_wc_gate.py:
  - test_default_config_is_continuity_fixw
  - test_reference_preconditions
  - test_wc_surface_floor_and_equality_cpu
  - test_exclusion_still_needed_cpu
  - test_residual_w_is_detected
  - test_blend_keeps_surface_and_floor_zero
- tests/contract/gpu/test_g14d_wc_gate_gpu.py:
  - test_wc_surface_floor_and_equality_gpu
  - test_gpu_w_equals_cpu_w_bitwise
  - test_exclusion_still_needed_gpu

Not done:
- test_g23d_parity_refusal.py;
- the expected_ids;
- the stub-run record;
- the suite runs;
- the refreeze.

Run time: the CPU pass takes about 34 s, the GPU pass about 30 s; CPU peak memory about 3.1 GB.
