# P5-T1g — architect — case 2 baseline moved early (D-167 (1))

**Status: READY (2026-12-03).** The human approved the change in D-167 (1), the last entry of orchestra/DECISIONS.md.
You work in the main checkout on the committed contract at 4255522b. Do not commit. Mark each change
"2026-12-03, P5-T1g, reason D-167" and keep the old text as "was". No other agent is running. The test-engineer
re-freezes the contracts afterwards, in P5-T4.

**Goal (only this).** Write D-167 (1) into the contract:
1. **v1.68 BC8.** The G5.6 case 2 baseline (layouts a, b, c; GPU and CPU; OPEN-86's KELP point; the BC13 probes)
   runs right after P5-I1 is merged into main, before P5-B1 / P5-B2 and before any v1.76 performance change.
   Was "after G5.1-G5.4's code, before any v1.76 change".
   - Its precondition: the merged P5-I1 commit with its task suite passing. This is the conductor's reading. If you
     find a reason it is not enough (for example a P gate that must hold for the baseline numbers to mean anything),
     do not add one yourself; list it as a question for the human (see 4).
   - Add the re-check from D-167 (1). Before the first performance change, the perf-runner reruns the BC13 1-day
     probe (interleaved, 5 repeats, 100k / 1M / 2M), comparing the baseline commit with the head after P5-B1 / P5-B2.
   - Within BC13's noise band, the early baseline stands. Outside it, only the GPU layout (a) month runs (100k, 1M, 2M)
     are repeated at the head, and they become the baseline. The BC13 chain then starts there.
2. **v1.78 BUILD split.**
   - Move the baseline out of the P5-P1 line into its own perf-runner item right after P5-I1. Give it the BC12
     precheck first, a stop-mode-only run (no wrap), and the drivers / sampler P5-I1 ships.
   - P5-O1b and P5-B1 may run alongside it only as far as the machine lock allows (benchmarks hold it exclusive).
     Say so in one line.
   - Add the re-check probe as a step before P5-B3.
   - Keep the rest of P5-P1 (G5.9 profile, G5.2 cold-read run, G5.8 soak) after the P5 / P5a P gates, unless (3)
     shows it must change.
3. **Consequences: find them, change them only if they are pure wording.** Some rows name "the BC8 baseline commit"
   or depend on when the baseline runs: PW1 / G5.9 (the profile "on the BC8 baseline commit"), v1.71 DW2 (2) (the
   cold-read run "on the same commit as the warm 2M run"), BC12's run count / disk estimate, BC13 (7), PW8, the
   tolerances.yaml P5.G5.6 / P5.G5.9 texts, and the gates.yaml G5.6 / G5.9 descriptions.
   - Where the only change needed is wording that follows D-167 directly, make it (D-054 clarification).
   - Where it changes when or on which commit something is measured beyond what D-167 says, for example whether the
     G5.9 profile runs on the early baseline commit or on the head after P5-B2, do NOT decide. Write it as a
     numbered question with options and a recommendation (OPEN-98 onward, marked "pending human").
4. **Bookkeeping.** Change-log entries in each file you touch. Add one DECISIONS entry, D-168: "Approved by: human,
   2026-12-02 (D-167)" for (1)-(3), and "pending human" for any OPEN you raise.

**Files to read.**
- orchestra/DECISIONS.md: D-162, D-167.
- orchestra/contracts/MERGE_SPEC.md: v1.68 (BC1-BC13, especially BC8, BC12, BC13), v1.71 DW2, v1.76 (PW1-PW8), and
  v1.78 "BUILD split" (around lines 3560-3609).
- orchestra/contracts/tolerances.yaml: P5.G5.6, P5.G5.6 gain_per_change, P5.G5.9.
- orchestra/contracts/gates.yaml: G5.6, G5.9 entries (around lines 1110-1160).

**Files you may write.**
- orchestra/contracts/MERGE_SPEC.md.
- orchestra/contracts/tolerances.yaml and gates.yaml: description / reason / horizon text and the change logs only.
- orchestra/DECISIONS.md: D-168 only.

**Contract sections.** v1.68, v1.71, v1.76, v1.78; P5.G5.6, P5.G5.9.
**Tests that must pass.** None are run. The YAML must still parse; the conductor checks.
**Attempt budget.** One short session.
**Dependencies.** Committed contract at 4255522b; D-167.
**Out of scope.** Any number, threshold, tolerance, test id, gate kind, suite or gpu flag; the stubs; tests/;
check.py (D-167 (2) goes to the test-engineer in P5-T4); anything else noticed goes under "out of scope, noticed".
**Report.** Your final message gives:
- rows changed per goal item, one line each;
- any OPENs raised, with your recommendation;
- out of scope, noticed.

The conductor saves it as orchestra/reports/P5-T1g-architect.md.
