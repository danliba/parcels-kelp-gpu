# P2-T1f Clarification pass after BUILD (D-054) — architect (opus, high, maxTurns 60), main checkout
Goal: decide for each item below whether it is a pure clarification under D-054 (no change to any number, tolerance,
gate or expected test outcome; follows KELP or an existing contract convention). If yes: write the clarifying text into
the contract (MERGE_SPEC.md, with a dated "clarified 2026-11-22, P2-T1f, D-054" note; the relevant stub docstring in
src/parcels/gpu/step/interfaces.py or src/parcels/kelp/run/interfaces.py; signatures unchanged) and log it in
orchestra/DECISIONS.md as D-064 "Clarifications (D-054) in P2-T1f". If no (it would change an expected outcome, or the
merged code contradicts a rule that a frozen test or a gate relies on): do NOT write it; list it under "For the human"
with the two options and your recommendation.
Items (from orchestra/reports/P2-B1-numerics-engineer.md and P2-B2-integration-engineer.md; merged code on main d409b283):
1. kelp_rk4_step writes failure_reason of a failing ALIVE particle unconditionally (as KELP), while the stub docstring
   says "failure_reason is sticky (set only where it is NONE)". Check whether an ALIVE slot with a non-zero reason can
   ever reach the step in v1 (derivation table v1.12, K5/K6 user writes v1.30, the reset of unhandled 51/60 to Success:
   does it touch kelp_status/failure_reason?). Only if it cannot, the two readings are equivalent.
2. time_dir other than +1.0 / -1.0 -> ValueError.
3. dt_to_next ignored when vel_next is None (the collapsed bracket passes 0.0).
4. find_elements returns -1 for non-finite lon/lat.
5. User kernels see the ACTIVE slots, OUTSIDE included, not PENDING (test_g23_user_writes relies on OUTSIDE being seen).
6. RETIRED slots during the step call: P2-B2 holds them at NOT_RELEASED for the call and restores RETIRED afterwards so
   they stay frozen (v1.30 U6 / v1.13: values unchanged from then on). State the rule at the contract level (what must
   hold), not the mechanism.
Files to read: orchestra/briefs/_common.md; the two reports above; MERGE_SPEC.md v1.12, v1.13, v1.24 (K5, K6), v1.30;
src/parcels/gpu/step/interfaces.py (kelp_rk4_step, find_elements); src/parcels/kelp/run/interfaces.py; read-only for
evidence: src/parcels/gpu/step/_cpu.py, src/parcels/kelp/run/_run.py (grep the relevant functions).
Files you may write: orchestra/contracts/MERGE_SPEC.md; src/parcels/gpu/step/interfaces.py and
src/parcels/kelp/run/interfaces.py (docstrings only); orchestra/DECISIONS.md. Not tolerances.yaml, gates.yaml, tests.
Tests that must pass: none run by you; the stubs must still import (docstring edits only; no signature or binding change).
Out of scope: anything not listed. Report: final message -> orchestra/reports/P2-T1f-architect.md: per item the verdict
(clarification written / for the human), the exact text written, file:line.
