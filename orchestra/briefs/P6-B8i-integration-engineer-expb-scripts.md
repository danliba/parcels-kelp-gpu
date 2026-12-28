# P6-B8i integration-engineer: Exp B scripts for v2.02 and the G1 / G2 report
Read orchestra/briefs/_phase6.md, D-307 to D-311 first.

**Goal.** bench/expb/ ready for the two 30-day runs, and for the later Exp B prototype with passive larvae.
**Start.** In your worktree: branch p6-b8i at 8266c00f (contract v2.02 on main).
**Read.** bench/expb/*; MERGE_SPEC BC1, TS4 (last part: counting larvae at boundaries), GR7-GR9, BS9, BO1; reports/P6-B6p, P6-B6g, P6-T1q.
**Write.** bench/expb/** only.

**What**
1. New setting keys (`egg_duration_a`, `_b_per_degc`, `_c`, `_d`, `_i`; no `length_init_mm`) in the example file, the library and the tests.
2. Three ready settings files, no SET_ME left: run_g1.toml, run_g2.toml, and run_hatch.toml (as G1, output every 20 minutes, to be run for 4 days).
   Common values: release 2013-10-01 12:00 UTC only, 40,000 larvae, band 14-18.5 S, 100-150 nm, `nearest_land`, 0-50 m, seed 12345, dt 1200 s,
   output 6 h, lifetime 31 days (so that no larva is removed in 30 days), Wc. Biology: D-308 (egg constants, 2.2 mm, 3.2 mm, G1 / G2), lethal 12 /
   24 degC, one class, 24 h, `beaching` false, vmax 0, Kz 0. Unused required keys get placeholders, marked as such.
3. expb_prototype.toml: the same biology, 20,000 larvae per day (D-281), SET_ME only for release days, release hours, lifetime and the growth
   set (G1 or G2). `check` must name them.
4. A report script report_g1g2.py for the runs, values and simple figures, no judgement: egg duration min / median / max in hours (from the 20-minute
   run; hatching time within one step) and how many eggs never hatched; dead in %, by cause, and when (age and date, histogram); length distribution
   at day 30 for living larvae (min, 5 %, median, 95 %, max, histogram), stages at day 30; larvae still alive but beached; larvae that met the
   coast, the surface or the floor case (TS4's definition; say that 6-hourly rows give a lower bound, and give `bio_nan_t_steps`); temperature range
   met. The G1 / G2 comparison side by side. The word PROVISIONAL in the title. Deaths are counted by stage 0, never by cause alone (BS9): correct
   report_expb.py and run_expb.py in the same way.
5. Tests in test_expb.py on synthetic tables with known answers. CPU only. The new keys are not in the code yet: tests that need them may fail
   until P6-B8n is merged into a trial branch; list them.

**Budget.** 3 attempts. **Out of scope.** src/, tests/, tools/, running G1 / G2, speed claims.
**Working rules.** One command per Bash call; long runs in the background, no polling; Edit / Write, no heredocs, no `sed -i`; commit, no co-author
trailer, no push; after a guard refusal do not retry with another command, log it. Keep turns for the report.
**Report** (final message; reports/P6-B8i-integration-engineer.md): commit, files, the exact commands for the three runs and the report, open points.
