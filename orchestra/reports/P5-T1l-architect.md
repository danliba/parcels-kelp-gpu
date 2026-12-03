# P5-T1l BUILD notes after D-180 (GB5 _face, test_g23b C6 field, BC4 land) — architect (opus, high)
Brief: briefs/P5-T1l-architect-build-notes.md · Main checkout · Commits: committed by the conductor
Cost: 194,918 tokens, 61 tool uses, 388 s (from the agent's returned usage)

## Result
DONE. Text-only notes, marked "2026-12-03, P5-T1l, reason D-180 B / C"; D-181 written. OPEN-105 raised (rename of the
g23b test id; (a) keep, recommended; pending human; (a) holds until decided). Conductor check: tolerances.yaml and
gates.yaml parse OK (scratch parse.py, read-only).

## What changed
1. GB5 (D-180 C (a)): "time blend … stay in _step.py" means FK4's host part (step_scalars / StepScalars) and the
   passing of its scalars and slots A, B, N; the device function `_face` moves to _nemo with `_interp`, text unchanged
   (same _rn calls, order, literal fastmath=False / lto=False / cache=True). GB1 note; v1.78 test map G5.1
   time_interp note.
2. test_g23b (D-180 B): v1.78 "Frozen-test changes in Phase 5" gains a dated note and a paragraph "test_g23b's C6
   assertion": one whitespace-separated name=value field is exactly `device=cpu` (value, not position). Rest of the
   test unchanged; process AC6 via P5-T4e. v1.47 DM5 test idea note; tolerances.yaml P4a.G2.3b quantity note.
3. BC4 land: no edit, no OPEN. v1.68 BC4 + v1.6 P5 (nlev 0 on land, R and frame) + section 1 C4 (frame row 0 /
   column 0, inside band (ii) since j ≤ 3 or i ≤ 3) give the same eligible set under every reading while w_c ≤ w_o
   (both 3). Recorded in D-181 item 4.

No number, threshold, gate, kind, suite, test path, test id or contract name changed.

## Contract issues
OPEN-105 (pending human): rename test_cx1_a_…_the_c6_line_ends_with_device_cpu? (a) keep the id (recommended);
(b) rename in a logged change (second stub run + re-freeze if decided after P5-T4e).

## Out of scope, noticed
1. GB5 / GB4 name _step as the skeleton module; on the P4 build the kernel source is in cuda._kernels and P5-B1 keeps
   the skeleton there. The GB4 scan allow-list (test_g21c_backend_scan) decides in practice.
2. The Phase 5 status paragraph near the top of MERGE_SPEC does not list OPEN-98..105 (cosmetic).
3. BC4's equivalence relies on w_c ≤ w_o.
