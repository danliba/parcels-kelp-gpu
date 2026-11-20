# P0-T0 Contract v0 amendment r5 (D-018, dt 20 min for benchmark case 1) — architect (claude-opus-5-5, effort as set by the conductor)
Brief: conductor message (P0-T0 amendment under D-018, approved by the human 2026-11-20) · Worktree branch: main (no worktree) · Commits: none (no Bash; the conductor commits)

Cost (conductor, from agent usage): 23,378 tokens · 13 tool uses · 132 s · model opus (architect definition), effort high
Conductor check: diff vs scratchpad/contract_pre_d018: gates.yaml only the G0.3 `case` dt value and one change-log line; tolerances.yaml and MERGE_SPEC.md identical -> within D-018.

## Result
PASS. In gates.yaml, gate P2b G0.3 `case` now says "dt 20 min" instead of "dt 5 min", and a change-log line records it. Nothing else changed.

## What changed
orchestra/contracts/gates.yaml (line numbers after the edit)
- Line 14: new change-log line, placed first in the "Change log" block: `2026-11-20  P0-T0 architect (r5). Reason: D-018. P2b G0.3 `case`: "dt 5 min" -> "dt 20 min" (dt value only).`
- Line 157 (P2b G0.3 `case`): "dt 5 min" -> "dt 20 min". The rest of the line is unchanged (W10 = 10 days, RK4, 30 release points, 1k to 2M particles, Peru crop).
- Unchanged: every kind, suite, tests, gpu, report, contenders and note value; every other gate.

Not changed: tolerances.yaml, MERGE_SPEC.md, DECISIONS.md.

## Tests
None run (no Bash). `case` is an extra key that check.py ignores (gates.yaml header), so the edit has no effect on any P gate.

## Attempts
Not applicable (contract edit only, no suite runs).

## Contract issues
Search of the three contract files for "5 min", "5-min", "dt" and other time-step values (case-insensitive patterns `5[ -]?min`, `\bdt\b`, `time ?step`, `minute`, `step`, `outputdt`, `delta t`, `300`, `1200`, and numbers followed by s/min/h):
- gates.yaml: no other dt value. The only hits are the edited line 157 and the new change-log line 14.
- tolerances.yaml: no dt value. These hits are not time steps:
  - line 60: "< 1 min on the test piece" (G0.1 runtime limit);
  - lines 308 and 336: "~1200 Peru columns" (a column count, D-016);
  - line 223: "NEMO partial-step rule" (mesh, not time).
- MERGE_SPEC.md: no dt value. These hits are not time steps:
  - lines 56-57: the window lengths of W10 (864000 s) and M31 (2592000 s);
  - line 216: the 60 s suite limit;
  - lines 131 and 140: "partial-step" (mesh).
- So the contract now states dt only in G0.3 `case`. It gives no dt for the golden runs (G0.2), which D-018 also sets to 20 min. That is not an inconsistency, because the golden dt goes into PROVENANCE.json run config, but no gate checks that the golden dt is 20 min. I added no check.

Standing instructions vs brief: my standing instructions ask for the full ORCHESTRA.md section 6 contract and a DECISIONS.md entry for every change. The brief limits this task to one edit and forbids editing DECISIONS.md. I followed the brief; D-018 records the change.

## Out of scope, noticed
- ORCHESTRA.md line 273 (section 7, benchmark case 1) still says "5-min steps". D-018 supersedes it, the same way D-004 supersedes the OceanTracker mention there.
- orchestra/DECISIONS.md line 37 (an earlier decision) says benchmark case 1 keeps "5-min steps". D-018 supersedes it, but the old text is not marked.
- orchestra/reports/P0-T0-architect.md line 161 quotes the old "dt 5 min" text. This is historical and correct for its date.
