# P5-T1j — architect — write D-175 (OPEN-103, OPEN-104, AC3 close path)

**Status: READY (2026-12-03).** Main checkout; P5-T1i's changes are in the working tree, UNCOMMITTED (MERGE_SPEC,
tolerances.yaml, gates.yaml, backend interfaces.py docstring, DECISIONS D-174). Build on them. Do not commit. Marks
"2026-12-03, P5-T1j, reason D-175", old text kept as "was". A test-engineer (P5-T4b) works in tests/ in parallel.

**Goal.** Write D-175 (last entry of orchestra/DECISIONS.md):
1. OPEN-103 -> "decided (a), approved 2026-12-03, human (D-175)"; replace the pointer in BC8 / v1.78 P5-P0 with the
   decided text.
2. OPEN-104 -> "decided (c), approved 2026-12-03, human (D-175)"; write the method into PW1, the v1.76 tolerance
   paragraph, tolerances.yaml P5.G5.9 and the gates.yaml G5.9 note where P5-T1i left pointers.
3. AC3 case B: one line saying which close path is meant (numba.cuda.close() as the test uses, CX5; or the fork's
   DM4 / GS2 path). Follow what the existing rows (DM4, GS2, CX5, AC3's I2-2 origin) already imply; this is a wording
   clarification (D-054). If they really leave both open, pick neither: write it as an OPEN and say so.
4. D-174's status line: OPENs "decided, D-175". Change-log entries; also update the header status lines of
   tolerances.yaml and gates.yaml (P5-T1i noticed 1).

**Files to read.** DECISIONS D-174, D-175; orchestra/reports/P5-T1i-architect.md; MERGE_SPEC v1.67 open-items table
(OPEN-103 / 104), BC8, v1.76 PW1 and tolerance paragraph, v1.77 AC3, DM4, GS2, CX5 (grep "^| DM4", "^| GS2",
"^| CX5"); tolerances.yaml P5.G5.9; gates.yaml header and G5.9.
**Files you may write.** orchestra/contracts/MERGE_SPEC.md; tolerances.yaml and gates.yaml (text, change logs,
header status lines); orchestra/DECISIONS.md (D-174 status line only).
**Tests that must pass.** None run; YAML must parse (conductor checks).
**Attempt budget.** One short session. **Dependencies.** P5-T1i draft; D-175.
**Out of scope.** Numbers, thresholds, test ids, gates; tests/; stubs.
**Report.** Final message: rows changed per item (one line each); the AC3 answer in one sentence; out of scope noticed.
Saved by the conductor as orchestra/reports/P5-T1j-architect.md.
