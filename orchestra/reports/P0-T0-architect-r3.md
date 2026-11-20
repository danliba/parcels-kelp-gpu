# P0-T0 Contract v0, final pass (D-011, D-012) — architect (claude-opus-5-5, effort as set by the conductor)
Brief: conductor message (P0-T0 final pass; D-011 and D-012, approved by the human 2026-11-20) · Worktree branch: main (no worktree) · Commits: none (no Bash; the conductor commits)

Cost (conductor, from agent usage): 50,385 tokens · 26 tool uses · 141 s · model opus (architect definition), effort high
Conductor check: diff vs pre-pass snapshot shows only the D-011 and D-012 edits (tolerances.yaml byte-identical; P0 gates identical except G0.4 note) -> contract v0 approved under the human's rule of 2026-11-20.

## Result
PASS — I made the two edits (D-011 in MERGE_SPEC.md, D-012 in gates.yaml) and added a change-log entry to each file. Nothing else changed.

## What changed
Line numbers are for the files after the edit.

D-011, orchestra/contracts/MERGE_SPEC.md
- Lines 16-18: new change-log entry (2026-11-20, P0-T0 architect final pass, reason D-011). It says only the last sentence of section 3 rule 4 changed.
- Lines 84-87 (section 3 rule 4, last sentence; rule 4 is now lines 74-87): the old text "(RISKS.md R-003; data request for a forcing box extended east to ~69°W, option c)" is gone. The new text: "Option (a) is permanent (amended 2026-11-20, reason D-011): the data end at the coast, and the 7 landed cells are a one-cell sliver south of the nursery zones (6-16°S); RISKS.md R-003 accepted." The rule itself, R, xe, the mask-check sentence, the "Consequence: ... wall at 70.08°W" clause and the test ideas (including |R| == 7) are unchanged.
- I searched all three contract files (MERGE_SPEC.md, gates.yaml, tolerances.yaml) for "option (c)", "option c", "69°W", "~69" and "data request", case-insensitive. The only match was the rule 4 sentence above (old lines 82-83), so no other place needed fixing. The remaining "option a" mentions are correct and unchanged, because option a is now permanent:
  - MERGE_SPEC.md lines 10 and 136
  - gates.yaml line 18
  - tolerances.yaml lines 7 and 178
- DECISIONS.md was not edited, as instructed.

D-012, orchestra/contracts/gates.yaml
- Lines 22-27: new change-log entry (2026-11-20, P0-T0 architect final pass, reason D-012).
- Lines 29-30: new header comment that defines the gate groups: "P0 = Phase 0 gate. P2b = judged after the Phase 2 gate, before Phase 3 (D-012)". The deferred gates keep their G0.* ids.
- Line 69 (P0): G0.3 removed. A comment marks the move: "# G0.3 moved to P2b (2026-11-20, reason D-012)".
- Lines 71-85 (P0, G0.4): kind P, suite harness, gpu false and the 3 test prefixes are unchanged. In the note, the probe-protocol sentence and "This P result alone does not close G0.4" are replaced. The new note says:
  - the per-agent probe part is gate G0.4p in P2b (moved 2026-11-20, reason D-012);
  - G0.4 in P0 is decided by this P result;
  - ORCHESTRA.md G0.4 as a whole closes only when G0.4p is judged;
  - until then live enforcement is unprobed (RISKS.md R-004).
- Lines 146-147: new top-level key `P2b:`, with a comment "judged after the Phase 2 gate, before Phase 3 (added 2026-11-20, reason D-012)".
- Lines 149-161 (P2b, G0.3): moved unchanged (same kind R, report, contenders, case and note), with a comment line marking the move.
- Lines 163-171 (P2b, G0.4p): new gate.
  - Keys: kind R, report orchestra/reports/P0-T7-probes.md.
  - Note: the probe protocol text taken from the old G0.4 note: "P0-T7: deliberate failing writes by each live agent, which identity mode works, whether --agent replaces the system prompt ... judged by the conductor and the human".
  - The note also says that ORCHESTRA.md G0.4 closes when G0.4 in P0 passes and G0.4p is judged, and points to R-004.
- Format: P2b is a top-level mapping of gate id -> dict, like P0, with no non-gate keys under it. The comments are YAML comments, so `check.py gates()` (tests/check.py:113-153) reads it unchanged:
  - `spec.get("P2b")` returns both gates as kind R. They are listed as REPORT with their report paths.
  - `check.py gates P0` no longer lists G0.3.

Not changed: tolerances.yaml, DECISIONS.md, RISKS.md, any tolerance value, and any other gate's kind, suite, test list or gpu flag.

## Tests
None run (no Bash). I checked the format by reading `gates()` in tests/check.py.

## Attempts
Not applicable (no suite runs; contract edit only).

## Contract issues
I left all of these unchanged, as instructed. Each one is for the conductor or the human:
1. **My standing instructions conflict with the brief.** My standing instructions say to add a DECISIONS.md entry for every change. The brief says not to edit DECISIONS.md. I followed the brief, since D-011 and D-012 already record these changes.
2. **R gates have no gpu key.** G0.3 and G0.4p have no `gpu` key, as G0.3 did before; the gates.yaml header defines gpu only for suite runs. If every gate must list gpu (including R gates), `gpu: false` would need to be added to both. That would be a format change, so I did not make it.
3. **`check.py gates P2b` output can mislead.** P2b has only R gates, so the command prints "all pass/fail gates PASS" with zero P gates and exits 0. That exit code says nothing about G0.3 or G0.4p; the conductor must judge both reports.
4. **`make_report.py P2b` will miss attempts and reports.** It selects attempts whose task starts with "P2b-" and reports matching reports/P2b-*.md. The P2b work keeps its P0-T7 and P0-T8 task ids and reports (for example P0-T7-probes.md), so the generated P2b report will show no attempts or reports. Either the conductor names the deferred tasks P2b-*, or make_report.py learns the mapping. Neither is a contract edit.
5. **G0.4p's report path breaks the naming pattern.** orchestra/reports/P0-T7-probes.md does not follow the ORCHESTRA.md section 8 task-report pattern reports/P{n}-T{m}-{agent}.md. I used the path given in the brief.

## Out of scope, noticed
- orchestra/bin/bootstrap.sh:66 still says "During Phase 0, gate G0.4 checks the guard identity mode". That check is now G0.4p in P2b.
- ORCHESTRA.md still lists G0.3 and the full G0.4 under Phase 0, superseded by D-012.
- MERGE_SPEC.md line 53 (section 2, W10 row) cites "benchmark case 1 (G0.3)". The id is unchanged, so this is still correct; G0.3 now sits in P2b.
