# P5-T1c — architect — short revision of the Phase 5 draft, using the archived P5-T1 draft as a reference

**Status: READY (2026-12-01).** Human (2026-12-01): after P5-T1b, compare with the archived P5-T1 draft and revise only
where the archive clearly helps. The conductor compared them; two points qualify. Work in the main checkout on the
uncommitted P5-T1b draft (MERGE_SPEC v1.67-v1.78, YAML P5 / P5a blocks). Do not commit. Everything stays "proposed".

**Goal (only these items).**
1. G5.2 cold reads (v1.71 DW2, and DW1 / DW4 / the G5.2 tolerance and gate entries if they need to follow).
   DW2 says dropping the page cache "needs root and is not done by an agent", so the cold probe is "where possible".
   The archive (PD2) names a mechanism that needs no root: `os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)` on each
   forcing file of the run, applied by a bench/ wrapper around the record reader (never in src/), before each record
   read, so every load comes from disk; the report runs warm and cold-read. Rewrite DW2 to use it (or state precisely why
   not), with the judgement rule for the cold-read runs. Keep the "no wall clock" rule (TM1).
2. Layout (b)'s measure (v1.68 BC3). BC3 fixes cell-uniform. D-158 asks for "the worst case for memory access"; the
   archive (OPEN-99) made the measure an open question and recommended volume-uniform (cells weighted by
   e1t·e2t·e3t_0: starts in the deep open ocean, neighbours in id far apart in memory). Turn it into OPEN-97 with options
   (a) cell-uniform, (b) volume-uniform, (c) any other you judge better, and your recommendation with the reason tied to
   D-158's "worst case for memory access". BC3 keeps the recommended option, marked as depending on OPEN-97.
3. Question (answer in the report, no file change): did you (P5-T1b) create LICENSES/KELP-BSD-3-Clause.txt (untracked,
   08:51)? If yes, why; if no, say so.

**Files to read.** orchestra/archive/P5-T1-partial-draft.diff (reference: PD1-PD5 and OPEN-99 only; do not import
anything else), MERGE_SPEC v1.68 BC3 and v1.71 DW1-DW4, the P5 G5.2 / G5.6 entries in tolerances.yaml and gates.yaml,
DECISIONS D-158.
**Files you may write.** orchestra/contracts/MERGE_SPEC.md (rows BC3, DW1-DW4, the v1.67 OPEN table, change-log entry
for this revision), orchestra/contracts/tolerances.yaml and gates.yaml (P5 entries for G5.2 / G5.6 only if they must
follow). Nothing else.
**Contract sections.** v1.67 OPEN table, v1.68, v1.71. **Tests that must pass.** None; YAML must still parse
(conductor checks).
**Attempt budget.** One short session. **Dependencies.** P5-T1b draft (uncommitted, snapshot in
orchestra/archive/P5-T1b-draft.diff).
**Out of scope.** Any other row; Phase 0-4 entries; deciding OPENs; other archive content.
**Report.** Final message: rows changed (ids, one line each), new OPEN, answer to item 3. Saved by the conductor as
orchestra/reports/P5-T1c-architect.md.
