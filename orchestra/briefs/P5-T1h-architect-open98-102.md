# P5-T1h — architect — write D-169 (OPEN-98..OPEN-102, noise band, gap answers)

**Status: READY (2026-12-03).** Main checkout; the P5-T1g draft is in the working tree, UNCOMMITTED (MERGE_SPEC,
gates.yaml, tolerances.yaml, DECISIONS D-168). Build on it. Do not commit. Marks "2026-12-03, P5-T1h, reason D-169",
old text kept as "was". No other agent runs.

**Goal.** Write D-169 (last entry of orchestra/DECISIONS.md) into the contract:
1. OPEN-98..OPEN-102: set each to "decided (x), approved 2026-12-03, human (D-169)" in the v1.67 table "Open items
   raised 2026-12-03"; OPEN-101 with the fallback (P5a.G4.2b on the baseline commit; if it cannot run there without
   P5-B1's code, P4 G4.1 instead).
2. Replace each pointer note P5-T1g left (PW1, the v1.76 tolerance paragraph, DW2 (2), BC13 (3), BC8 precondition,
   v1.78 P5-P0 / P5-P1 / P5-B1 order, tolerances.yaml P5.G5.9 and gain_per_change, gates.yaml G5.9 case) with the
   decided text.
3. Noise-band reading (D-169 (6)): record it as approved where BC8 states it.
4. Gap answers D-169 (7) (a)-(e): exactly as worded there.
5. D-168's status line: OPENs "decided, D-169". Change-log entries in every file touched.

**Files to read.** DECISIONS D-167..D-169; orchestra/reports/P5-T1g-architect.md; `git diff` scope of the draft rows
(MERGE_SPEC v1.67 new table, v1.68 BC8 / BC12 / BC13, v1.71 DW1-DW2, v1.76 PW1 / PW8 and tolerance paragraph, v1.78
BUILD split); tolerances.yaml P5.G5.2 / G5.6 / G5.9; gates.yaml header, G5.2, G5.6, G5.9.
**Files you may write.** orchestra/contracts/MERGE_SPEC.md, tolerances.yaml, gates.yaml (text, change logs, header
status line); orchestra/DECISIONS.md (D-168 status line only).
**Contract sections.** v1.67, v1.68, v1.71, v1.76, v1.78; P5.G5.2, P5.G5.6, P5.G5.9.
**Tests that must pass.** None run; YAML must parse (conductor checks; prefer folded `>-` for grown fields).
**Attempt budget.** One short session. **Dependencies.** P5-T1g draft; D-169.
**Out of scope.** Any number, threshold, test id, gate kind, suite, gpu flag; stubs; tests/; new OPENs unless
unavoidable (then list, do not decide).
**Report.** Final message: rows changed per goal item, one line each; out of scope noticed. Saved by the conductor as
orchestra/reports/P5-T1h-architect.md.
