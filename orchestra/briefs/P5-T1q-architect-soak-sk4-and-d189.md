# P5-T1q — architect — soak SK4 reading (D-191) and D-189's ordering text

**Goal.** Contract text only; no number, tolerance abs/rel, gate kind or test changes.
1. D-191: in v1.73 SK8 (and SK4's "soak reading not decided" note, SK9 / G5.8 report contents, tolerances.yaml P5.G5.8
   report_contents if it names SK4, gates.yaml P5 G5.8 note if it does), write the soak's SK4 reading: from the soak's
   release schedule (SK1-SK2: release rate, lifetime, length), state the day the build-up ends (ACTIVE + PENDING reaches
   its steady level; show the arithmetic), baseline B = median of the RSS of the 3 day boundaries right after it, the
   max rule over all later days and the slope rule over the same later days (state the window, the sample count, the
   slope formula as in SK4 with its centring constant, and the fitted rise = slope × (last − first day of the window)
   <= 100 MB). Flag only (G5.8 is R). Mention what the report lists (per-day RSS, B, both values).
2. D-189: write into v1.78 P5-P1 (and the BC8 / P5-P1 one-commit sentences if needed) the ordering change: P5-P1 started
   on main 4e8eb57e before G5.7 was green (G5.7 waits only on the F-B fixture); G5.7 runs on the same code once F-B is
   in; the OPEN-109 test change merges after the cold-read pair, before the soak. Also: P5-I2's G5.9 profile tool
   (bench/ only) runs from its branch worktree whose src/ and tests/ equal 4e8eb57e, and merges after the cold-read
   pair (conductor's brief-level arrangement; state it as such).
Dated notes "2026-12-04, P5-T1q, reason D-191 / D-189", old text kept as "was". Change-log line.
**Read.** MERGE_SPEC v1.73 SK1-SK9, v1.78 P5-P1, BC8; tolerances.yaml P5.G5.8; gates.yaml P5 G5.8; DECISIONS D-189,
D-190, D-191; orchestra/reports/P5-T1p-architect.md.
**Files you may write.** orchestra/contracts/MERGE_SPEC.md, tolerances.yaml, gates.yaml (YAML must stay parseable).
**Tests.** None run. **Attempt budget.** 1. **Out of scope.** everything else; raise questions as "noticed" in the report.
**Report.** Final message = section 8 report; saved as orchestra/reports/P5-T1q-architect.md.
