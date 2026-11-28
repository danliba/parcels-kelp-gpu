# P3-T1h — architect — text pass: slot_stability wording, T = 0 pair, AU1 options (no AU1 edit)

1. tolerances.yaml P3.G3.1 slot_stability quantity (:1525) still quotes the old SL8 (3) wording. Align it with SL8 (3) as restated
   by D-088 (text only; abs/rel/metric/horizon unchanged). Clarification (D-054).
2. T = 0 pair: SC2 (1) ("pair at T equals F-E at index T/1200") and SC4 (1) ("at every write time count (ALIVE, NONE) == 60")
   vs O3 / SC1 ((NOT_RELEASED 4, NONE 0) for every particle at T = 0, before step 0, S10). The tests apply SC1/O3 at
   T = 0 and SC2 (1) / SC4 (1) for T > 0 (orchestra/reports/P3-T4b-test-engineer.md). If this follows from the existing rows,
   write it as a clarification (D-054) in SC2 (1) and SC4 (1). If it changes an expected outcome, do not write it; report it.
3. AU1 vs M5 (DO NOT EDIT AU1 or tolerances). AU1 (v1.41, P3a.G2.1a cpu_math_mode) forbids `parallel=True` "(M5)". M5 forbids
   only parallel floating-point reductions or scans on the parity path. Merged Phase 2 code has parallel=True at
   src/parcels/gpu/step/_cgrid.py:208 and _search.py:282, 590, 1619, 1884 (read these). It is per-particle or per-column prange,
   which gave the 6-core fork CPU numbers in G0.3 (orchestra/perf/P0-G0.3-cpu-baselines.md). Write in DECISIONS.md, as
   OPEN-48, the facts: what each site loops over, whether any site reduces floats across iterations, and the G2.1
   bit-identity evidence. Write the options with consequences:
   (a) follow AU1 as written, so P3-B1 removes parallel=True and the fork CPU runs single-threaded;
   (b) amend AU1 to M5's rule: parallel=True is allowed where no float reduction or scan crosses prange iterations, the scan checks
       that, and the tolerance text changes;
   (c) other.
   Give a recommendation. This is for the human.
Files to read: MERGE_SPEC.md v1.33 SL8 (as restated), v1.40 SC1, SC2, SC4 (:1715-1735), v1.39 O3, v1.12 S10, v1.17 M1-M5
(:1010-1030), v1.41 AU1 (:1755); tolerances.yaml P3.G3.1 (:1500-1560), P3a.G2.1a (:1990-2020);
orchestra/reports/P3-T4a-test-engineer.md, P3-T4b-test-engineer.md; DECISIONS D-086, D-088, D-089;
src/parcels/gpu/step/_cgrid.py, _search.py (read only, the five sites).
Files you may write: orchestra/contracts/MERGE_SPEC.md and tolerances.yaml (items 1-2, text only), orchestra/DECISIONS.md
(D-090 for items 1-2; OPEN-48 for item 3).
Tests that must pass: none (no Bash). Attempt budget: one session. Dependencies: 499677fc.
Out of scope: numbers, gates, stubs, AU1 text.
Report: final message (conductor saves orchestra/reports/P3-T1h-architect.md).
Git: do not commit. No Co-Authored-By trailers (CLAUDE.md).
