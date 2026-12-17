# P5X-AUDIT — gate-auditor: independent review of Phase 5X (gates P4a, P4, P5a, P5, P5b, P5c on f323902c)

## Goal
Independent review of Phase 5X before the human's gate checkpoint: Wc gate work (v1.81 WC / WD / PX / TF / CL1-CL5;
new gate group P5c G1.4c, G1.4d, G2.3d), the P5X-I3 WD2 refusal (src/parcels/kelp/run/_run.py), the P5X-T7 test switch to
the fixw fixtures F-C2 / F-W2 / F-B2 / F-G2, the P5X-O1b fixture rebuild, and the gate results on merge commit f323902c.
Check in particular:
1. Tolerances: no loosening in tolerances.yaml / gates.yaml beyond what DECISIONS records as human-approved (D-254,
   D-256, D-257 Wc abs 5.0e-9 m/s, surface / floor 0). Quote each changed number and its decision.
2. Tests vs contract: the T7 switch follows v1.81 TF1-TF46, WD5, WD7, CL1-CL5 and D-265 (CL3 reading confirmed); no
   test weakened (assert removed / tolerance widened / skip added) without contract text. G2.3d scan + planted cases.
3. src: _run.py WD2 implementation vs WD2 / WD6 / PX1 / E-W1 text; resume exempt; default (CONTINUITY, FIXW) unchanged.
4. Evidence: each gate decided on complete, clean (not dirty) results at f323902c; gates JSON vs suite JSON; manifests.
5. Golden: F-C2 / F-W2 / F-B2 / F-G2 in the golden manifest; their self-checks (O1b report) vs D-260 approval rule.
6. Known issues are recorded and not hidden: two test_g21_golden_content path failures (D-264, PL-6; must not be in any
   P gate of P4a-P5c), oracle env installed (D-264), roadmap PL-7 and PL-8.
7. Process: T7 attempt-2 parallel agents (attempt2a report), the guard workaround noted there, P5X-I3 heredoc deviation.

## Files to read
orchestra/contracts/MERGE_SPEC.md (v1.81 sections; change log), gates.yaml, tolerances.yaml; `git diff gate-P5 f323902c`
(src, tests/contract, tests/check.py, bench, oracle/p5x, contracts); ~/.orchestra-results/gates-{P4a,P4,P5a,P5,P5b,P5c}-f323902c26.json
and the suite JSON they cite; orchestra/reports/P5X-*.md (task reports); orchestra/DECISIONS.md D-247 .. D-265;
`python3 -I orchestra/bin/verify_manifests.py check` (read-only). Perf reports cited by the R gates (orchestra/perf/P4-G4.6*,
P4-G4.7*, P5-G4.2c*, P5-G5.2*, P5-G5.6*, P5-G5.8*, P5-G5.9*): say whether anything in the 5X diff could change them.

## Files you may write
orchestra/reports/P5X-AUDIT.md only. If the guard refuses that path, return the full audit as your final message.

## Contract sections
MERGE_SPEC v1.81 WC1-WC6, WD1-WD7, PX1-PX5, TF1-TF46, CL1-CL5; gates.yaml groups P4a, P4, P5a, P5, P5b, P5c.

## Tests that must pass
None to run (read-only review; do not run suites).

## Attempt budget
1.

## Dependencies
f323902c (merged); gate results above.

## Out of scope
Any edit outside the audit report; running suites or gates; deciding PASS / FAIL (the conductor judges; you list findings
with severity: blocker / major / minor / note, each with file:line evidence).

## Report path
orchestra/reports/P5X-AUDIT.md (audit report format, ORCHESTRA.md section 8).
