# P5X-T3b — architect: Wc gate and fixw as the required default (DRAFT, D-248, D-251)

Cost: 296,304 tokens, 207 tool uses, 1,743 s.
Brief: orchestra/briefs/P5X-T3b-architect-wc-gate-fixw-default.md.
Conductor checks (2026-12-13 23:56):
- only the three contract files changed (README.md is the human's held edit);
- gates.yaml and tolerances.yaml parse with yaml.safe_load, and both have a P5c group;
- a manifest mismatch on tolerances.yaml is expected until the refreeze after approval (as after P5X-T1).

## Result
The DRAFT amendment is in MERGE_SPEC v1.81 (l. 4830-5003), gates.yaml group P5c and tolerances.yaml group P5c. It has
eight open decisions for the human (OPEN-119..OPEN-126). Every conflicting approved line got a dated DRAFT pointer
(old → new); no approved text was edited.

- **WC1-WC12, the Wc gate.**
  - W under test, CPU: `build_record_velocity` with the resolved default, which must be (CONTINUITY, FIXW).
  - W under test, GPU: `load_record` into a one-slot ring, then `slot.w` copied back.
  - Reference: −W_fixed, record to record and level k to level k.
  - Surface and floor must be 0.
  - Equality to −W_fixed at k < nlev, outside X-R4E = {(111..117, 371)}. X-R4E is temporary until the new data, and it
    excludes only the equality check.
  - Self-checks: every X-R4E column must still miss; the residual W must fail.
  - CPU == GPU bitwise. The GPU math mode is unchanged.
  - A dry run before the freeze.
- **WD1-WD7, fixw required.**
  - Enforcement: `parity = true` at `load_run_config`. Resume is exempt, and an accepted parity run logs one WARNING.
  - FILE + FIXW is allowed.
  - Benchmark label: "a first view on uncorrected W (continuity + residual), not official (D-250, D-251)".
  - Helpers write the W pair explicitly; a static scan finds residual users.
- **PX1-PX5, the parity exception.**
  - At most N steps of 1200 s from reference states.
  - The reference is KELP (F-P, F-E) or a fork CPU residual fixture whose per-step agreement with KELP is gated.
  - "Bit-identity" means the same W bit for bit; positions keep the existing 1e-6 m tolerances.
  - Fork self-comparisons are not parity tests. The list is closed.
- **TF1-TF46:** the tests-and-fixtures table, with action, owner and dependencies.
- **gates.yaml P5c:**
  - G1.4c (P, wfield, CPU): `tests/contract/wfield/test_g14c_wc_gate.py`;
  - G1.4d (P, gpu): `tests/contract/gpu/test_g14d_wc_gate_gpu.py`;
  - G2.3d (P, kelpstep): `tests/contract/kelpstep/test_g23d_parity_refusal.py`.
- **tolerances.yaml P5c:** wc_config_default, wc_surface_zero (abs 0), wc_floor_zero (abs 0), wc_equals_w_fixed
  (abs 1.0e-9 m/s proposed), exclusion_still_needed, residual_detected, cpu_gpu_identity (abs 0), parity_refusal,
  residual_users_listed.

## Open decisions (recommendation first)
1. **OPEN-119, gate placement.**
   - (a) New group P5c (G1.4c CPU, G1.4d GPU, G2.3d refusal and scan). It must PASS before Phase 6 and at every later
     phase head. [recommended]
   - (b) One GPU gate with both the CPU and GPU parts.
   - (c) Add the tests to P5a.
2. **OPEN-120, tolerance of W vs −W_fixed (m/s).**
   - (a) abs 1.0e-9, rel 0. [recommended] This is 3x the per-day maximum at the standard points (3.3e-10), about 8x
     the monthly maximum (1.2e-10), 30x below the median miss of uncorrected W (2.9e-8), and 160x below the smallest
     X-R4E daily value (1.6e-7).
   - (b) abs 1.0e-9 + rel 1.19e-7·abs(ref).
   - (c) abs 5.0e-10.
   - (d) abs 1.0e-8.

   Precondition: the dry run must show the box-wide per-day maximum ≤ abs/3. Otherwise it goes back to the human, with
   no automatic widening.
3. **OPEN-121, surface and floor tolerance.**
   - (a) abs 0 (exact by construction). [recommended]
   - (b) abs 1e-15.
4. **OPEN-122, enforcement.**
   - (a) `load_run_config` refuses residual unless the config sets `parity = true`; one WARNING; resume exempt.
     [recommended]
   - (b) An environment-variable permission.
   - (c) A separate parity-only config value.
   - (d) A WARNING only.
   - (e) Documentation only.
5. **OPEN-123, the FILE source in non-parity runs.**
   - (a) FILE + FIXW allowed, not gated. [recommended]
   - (b) Refused.
   - (c) Allowed and gated.
6. **OPEN-124, step limit N for a parity test.**
   - (a) 1.
   - (b) 3. [recommended] F-E's S4 / S10 rows and user_writes item (4) need steps 2-3.
   - (c) No limit.
7. **OPEN-125, multi-step KELP-fixture tests (F-M, the p0 KELP golden, F-B's KELP check).**
   - (a) Keep all of them on residual.
   - (b) Class KX: G2.1 trajectory and G3.2b multistep_counts stay on residual, labelled, in the closed gates P2 / P3
     only. Every fork-vs-fork test switches to fixw, with regenerated fixtures F-C2, F-W2, F-B2 and F-G2. F-B2 loses
     the stock-KELP code check. [recommended]
   - (c) Retire them.
   - (d) Wait for a KELP correction.
8. **OPEN-126, the exclusion self-check.**
   - (a) Gated. [recommended]
   - (b) Report only.

Also for the human:
- D-248's "bit-identity with an uncorrected reference" is read as "the same W bit for bit".
- The E-W1 message wording is to be settled at approval.

## Post-approval work list
1. The human decides OPEN-119..126. The architect changes DRAFT to approved and adjusts the rows.
2. Test-engineer: G1.4c / G1.4d tests, the dry run, the expected_ids, the freeze. The tests should PASS on today's
   code.
3. Oracle-keeper (under OPEN-125 (b)), each needing a human fixture checkpoint:
   - F-C2 (gate-P3, CPU);
   - F-W2 and F-B2 (gate-P4, CPU);
   - F-G2 (gate-P4, GPU).
4. Integration-engineer: the WD2 enforcement in `parcels.kelp.run`. One merge with step 5.
5. Test-engineer:
   - the helper split;
   - switch the TF tests;
   - metadata asserts;
   - `test_g23d_parity_refusal`;
   - point the tests at the new fixtures;
   - refreeze (conductor approval).
6. Gates P4a, P4, P5a, P5, P5b and P5c on the merged head.

## Out of scope, noticed
- Section 3 rule 4 says "permanent (D-011)" while X-R4E is "until the new data". The architect reads the new data as a
  different crop, so there is no conflict.
- PL-1b did not report the box-wide per-day maximum outside the 7 columns; the WC12 dry run closes that gap.
- The tolerances.yaml manifest mismatch remains until the refreeze.
- Under OPEN-122 (a), bench/case2.py, soak.py and profile_g59.py would be refused as written. This is intended (no
  re-run, D-250); any future re-run needs a contract change.
- G2.3d's resume case assumes a checkpoint can be read without running a step.
