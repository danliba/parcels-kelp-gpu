# P5-T1g Case 2 baseline moved early (D-167 (1)) — architect (opus, high)
Brief: briefs/P5-T1g-architect-baseline.md · Main checkout (no branch) · Commits: none (draft uncommitted; OPEN-98..102 pending human)
Cost: 141,243 tokens, 46 tool uses, 508 s (from the agent's returned usage)

## Result
PASS: D-167 (1) is written into BC8 and the v1.78 BUILD split, with five OPENs raised for the human. YAML parse was
checked by the conductor: gates.yaml and tolerances.yaml OK.

## What changed
1. v1.68 BC8 rewritten.
   - The baseline (layouts a, b, c; GPU and CPU; KELP point; probes; BC9 / BC10) runs right after P5-I1 merges,
     before P5-B1 / P5-B2 and before any v1.76 change.
   - Precondition: the merged P5-I1 commit with its task suite passing.
   - Re-check: the BC13 1-day probe (5 interleaved repeats, 100k / 1M / 2M), baseline commit vs the head after
     P5-B1 / P5-B2. It is not a change, so BC13 (6) does not apply; its pair table is appended to G5.6.
   - Within the noise band the baseline stands. Otherwise only the GPU layout (a) month runs are repeated at the head
     (BC12 precheck first) and become the baseline; layouts b / c, the CPU runs, the KELP point and parity stay from
     the early run.
   - Architect's reading: "within the noise band" means B·(1−ν) ≤ C ≤ B·(1+ν) at every N, so a shift at any one N
     triggers the repeats.
2. v1.78 BUILD split.
   - New item P5-P0 (perf-runner, right after P5-I1): BC12 precheck, stop mode only, a checkout fixed at the baseline
     commit, plus a machine-lock line for P5-O1b / P5-B1.
   - P5-P1: the re-check is step (1); G5.9, the cold-read run and G5.8 stay after the P gates.
   - P5-B3 waits for the re-check.
   - Pointer notes in P5-I1 and P5-B1.
3. Wording only.
   - BC12: one precheck per item.
   - BC13: a note on the re-check.
   - PW8: "against BC8" means BC8 as fixed by the re-check.
   - The v1.68 tolerance row and tolerances.yaml P5.G5.6 report_contents (quantity, horizon, reason).
   - gates.yaml G5.6 case / note.
   - Rows whose commit is an open question (PW1, the v1.76 paragraph, DW2 (2), P5.G5.9, gain_per_change reason,
     gates G5.9 case) only got a pointer to the OPEN.
4. Change-log entries in the three contract files. D-168 in DECISIONS.md: approved (D-167) for (1)-(3); OPENs
   pending human.

## Tests
None run; YAML parse OK (conductor).

## Attempts
n/a.

## Contract issues
These are all pending human, in a new v1.67 table "Open items raised 2026-12-03":
- **OPEN-98**, which commit the G5.9 profile runs on. Recommends (b): the head after P5-B2.
- **OPEN-99**, which commit the cold-read run uses, and its warm partner. Recommends (b): the head, plus a warm 2M
  month on the same commit (at most +1 GPU month, ~5.6 GB, 6-26 min).
- **OPEN-100**, which commit is "B" in the first BC13 pair. Recommends (a): the change's parent (the head after
  P5-B2); BC8 stays the reference for PW8 and the BC13 (7) ladder.
- **OPEN-101**, whether the precondition is enough. Recommends (b): also require P5a.G4.2b to pass on the baseline
  commit. This depends on G4.2b's test running without P5-B1's code, which was not checked.
- **OPEN-102**, whether P5-B1 must merge after P5-I1. Recommends (a): yes.

The new OPEN-99 is not the archived draft's OPEN-99; the new table says so.

## Out of scope, noticed
1. If OPEN-99 (b) is chosen, gates.yaml G5.2 case, tolerances P5.G5.2 and DW2 (1)'s "no extra run" need wording.
2. The source of the first measured noise band ν is not stated: the baseline's probes (repeat count unstated) or the
   re-check's 5 repeats.
3. If the baseline moves to the head, it is not stated whether the head's probe medians also become the baseline
   probe figures.
4. BC13 (2): if the environment block changes between P5-I1 and the head, the re-check is void, and no rule says what
   follows.
5. The gates.yaml header status line (line 9) was not updated.
