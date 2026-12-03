# P5-T1h Write D-169 (OPEN-98..OPEN-102, noise band, gap answers) — architect (opus, high)
Brief: briefs/P5-T1h-architect-open98-102.md · Main checkout (no branch) · Commits: committed by the conductor with P5-T1g's draft
Cost: 113,881 tokens, 69 tool uses, 299 s (from the agent's returned usage)

## Result
PASS: D-169 is written into the contract, on top of P5-T1g's draft. YAML parse was checked by the conductor:
gates.yaml and tolerances.yaml OK. The only remaining "pending human" mentions of OPEN-98..102 are change-log history.

## What changed
1. v1.67 table "Open items raised 2026-12-03": OPEN-98 (b), 99 (b), 100 (a), 101 (b) with the P4 G4.1 fallback,
   102 (a); all "decided 2026-12-03, human (D-169)".
2. P5-T1g's pointer notes replaced with the decided text in:
   - PW1, the v1.76 tolerance paragraph, DW2 (1) / (2), the BC13 note;
   - BC8 (precondition with the fallback, merge order, B of the first pair), and BC12's OPEN-99 pointer (not in the
     brief's list, but a P5-T1g pointer);
   - v1.78 P5-P0, the P5-B1 heading, P5-P1 (2);
   - tolerances.yaml P5.G5.9 and gain_per_change; gates.yaml G5.9 case.
3. Noise band: B·(1−ν) ≤ C ≤ B·(1+ν) at each of 100k, 1M and 2M, recorded as approved in BC8, P5-P1 (1),
   tolerances P5.G5.6 report_contents and gates G5.6 case.
4. Gap answers (a)-(e):
   - (a) DW2 / G5.2 wording for the extra warm 2M partner;
   - (b) the first ν comes from the re-check's 5 repeats on the baseline commit;
   - (c) a moved baseline takes the head's probe medians;
   - (d) a differing environment block voids the re-check, and the head repeats follow;
   - (e) the gates.yaml header line.
5. D-168 status lines ("decided, D-169"); change logs in all three contract files; the tolerances.yaml header status
   line also updated (accepted by the conductor).

No number, threshold, metric, gate, kind, suite, gpu flag, report path or test id changed.

## Tests
None run; YAML parse OK (conductor).

## Attempts
n/a.

## Contract issues
none (no new OPENs).

## Out of scope, noticed
These are carried to STATUS for an architect pass before P5-P0; they do not affect step-3 tests:
1. Nobody is named to establish that G4.2b cannot run without P5-B1's code, and no place is named to record it.
   Suggestion: the perf-runner states in G5.6 which precondition held.
2. The tolerances.yaml header status line was updated beyond the brief.
3. When the early baseline stands, BC8's probe figures could come from P5-P0's own probes or from the re-check's B
   medians. P5-P0's probe repeat count no longer has a stated purpose.
4. The extra warm 2M partner month needs a day-30 kelp_state dump (DW2 (ii)). This is implied by BC10 but not stated.
5. "The head after P5-B2" is assumed to be one commit for the re-check, G5.9 and the cold-read pair. No rule forbids a
   merge between P5-P1's steps.
