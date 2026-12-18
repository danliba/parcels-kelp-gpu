# P6-T1k architect report: contract aligned with the Milestone 1/2 re-plan and the suite policy (v1.98 amended)
Brief: briefs/P6-T1k-architect-replan-alignment.md · Saved by the conductor (condensed; full sentence list in the diff).

## Changes (texts only; marked "2026-12-18, P6-T1k, reason D-281 / D-286")
- **VG10:**
  - heading "BUILD split and order: Milestones 1 and 2 (D-281)"; the Order sentence follows D-281;
  - B6 = Exp B in Milestone 1 with the human's Exp B settings (numbers not copied), Exp A once defined;
  - Suite policy sentence: touched suites per merge, all at gate P6, and G6.10 touched by every task that changes the
    run path or the kernels.
- **VG5a:** G6.10 runs at such merges and once at gate P6. (d) T4 = S, N and W each ≥ 1. (f) T2 = ring_count_method
  at the top level.
- **BS14 test idea:** P2-P5c gates PASS unchanged when all suites run once, at gate P6.
- **VG4 / test map (T3):** driver tests/contract/bio/scripts/g64b_sweep.py.
- **VG7, VG8, test map G6.8, tolerance table G6.7 / G6.8:** Exp B in Milestone 1, Exp A once defined.
- **gates.yaml:** P6 block comment (suite policy), G6.7 / G6.8 / G6.10 notes, change log.
- **tolerances.yaml:** G6.7 prototype_replay and G6.8 prototype_report texts (the reason is now a folded scalar);
  change log.
- Bookkeeping: status paragraphs, coverage rows D-281 / D-286, v1.98 item 9, end marker, header change log.
- No number, entry, gate, kind, suite, gpu flag, test, report path or stub changed. T5: no contract change.
  No guard refusal. YAML not parsed (no shell).

## Questions for the human (D-285) — nothing changed for these
1. The Exp B numbers are kept out of VG10 (equation forms only) and VG10 points to D-281. Quote them?
2. "Suite" in the suite policy: the gates.yaml suite (bio / biogpu) or the task's own tests? A whole-biogpu run at the
   1+2 merge includes G6.7 / later G6.5 files that fail until their tasks exist.
3. Which tasks touch G6.10 (likely B1-B6, not recruitment): the conductor's call per merge.
4. Wc before B5: the Milestone 1 prototype runs before task 5's enforcement. Its run config must set continuity + fixw
   itself. Acceptable?
5. Prototype length: G6.7 prototype_restart is fixed at checkpoint step 360 → 720 (10 days at 1200 s), and G6.8 reports
   at day 10. Exp B therefore needs ≥ 10 days at dt 1200 s.
6. Exp A later: added to F-PROTO / G6.7, which means changing a frozen fixture, or only in the G6.8 report?
7. Can G6.8 be accepted at gate P6 with Exp B only, leaving "Exp A vs B depends on behaviour" until Exp A exists?
8. OPEN-P6-17 and related texts (status paragraph, end marker, tolerances P6 comment, coverage D-267 (e), DV7 / RC3,
   the G6.8 report file name "exp-ab") still say "parked until BUILD task 6". Update OPEN-P6-17?

Conductor checks: only the 3 contract files changed; no abs / rel / kind / suite / gpu / tests / report line changed;
src/ and tests/ unchanged.

Cost: 197,411 tokens, 70 tool uses, 380.1 s (agent usage).
