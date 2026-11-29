# P4-T1c Phase 4 contract: fold in the human's approval — architect (opus, high)
Brief: orchestra/briefs/P4-T1c-architect-phase4-approved.md · main checkout · Commits: none (conductor commits)
(Saved by the conductor from the agent's final message; condensed where marked.)

## Result
PASS. The Phase 4 draft reads "contract v1, approved 2026-11-29 (D-104)"; OPEN resolution cells filled; the
conditional wording for G3.3a / G0.1c removed; D-104 (1)-(4) stated as settled; CR4 has the D-104 sentence. Text only.

## What changed (condensed)
- MERGE_SPEC.md (~180 marks): status block 38-57; change log 339-356 (P4-T1a/T1a-resume/T1b entries keep their draft
  wording as a record, P1-T1c precedent); dated pointers in v1.17, v1.19, v1.24 K3, v1.27, v1.33 SL5, v1.34 CK12,
  v1.37 MP1, v1.45 PA1 (D-104 (1)); part A header 2139-2154; v1.46-v1.66 section headers; 117 "(draft)" row marks;
  OPEN-49..58, 61 (2195-2207) and OPEN-62..66 (2527-2531) -> "decided (a), human 2026-11-29 (D-104)"; v1.56 status
  cells; part B header 2481-2504; CR4 (~2545) + "A code flip whose separation is <= 1e-6 m (the R-009 knife-edge) goes
  to the human; there is no automatic exemption (D-104)"; PA5 D-104 (1); OV5 D-104 (4); v1.63 deferred list, v1.66
  gate map and BUILD-split conditional clauses removed.
- gates.yaml (~22 marks): header 5-7, change log 104-111, suites.gpu comment, P3a G2.1a note (D-104 (1)), P4a header,
  notes of G0.1b, G0.6b, G2.1b, G2.3b, G3.1a, G3.3a, G0.1c, P4 header, G4.1-G4.7 notes.
- tolerances.yaml (~58 marks): header, change log 159-167, P4 / P4a block comments, 32 P4 + 9 P4a status lines,
  rss_tree quantity, G2.1b reason, G3.3a / G0.1c conditional wording.
- Stubs cuda/, device/, rng/ interfaces.py: docstrings and comments only; _CONTRACT_NAMES unchanged (29 / 10 / 3).

## Tests
None run (no Bash). Conductor check: both YAML files parse; parsed diff against the pre-approval draft = text only
(gates.yaml 15 `note` strings; tolerances.yaml 45 `quantity` / `reason` / `status` strings; no key, number, bool or
list change); the three stubs' ASTs are identical ignoring docstrings; all import; numba.cuda not loaded.

## Attempts
1 of 1 session.

## Contract issues
1. Approved-option consequences not yet in their rows (out of a text-only pass): v1.19 B3 still 88 MB float32
   (OPEN-53 (a) says 117.5 MB); v1.17 M2 test idea (2) still "PTX of every parity-path kernel" (OPEN-52 (a): scan
   twin); v1.34 CK9 (`build` key, OPEN-56 (a)) and CK11 step (1b) (OPEN-57 (a)) lack pointers; v1.25 C6 and v1.39 O7
   lack the `device=` pointer (OPEN-50 (a)). -> conductor: follow-up P4-T1c2.
2. No DECISIONS entry (brief forbade it).

## Out of scope, noticed
Historical draft wording kept in change-log entries; part A "Tolerance proposals" tables, FK1/FK8/FK10 "proposal"
module-name words, AS6 "proposed gate G4.7" row name and the v1.66 "BUILD split (proposed)" heading left as written.
Inputs changed for the test-engineer: none; G3.3a and G0.1c now unconditional, so test_g33a_resume_checks.py and
test_g01c_evidence_order.py must be written at the Phase 4 freeze.

Cost: 250,157 tokens, 193 tool uses, 652 s (opus, high).
