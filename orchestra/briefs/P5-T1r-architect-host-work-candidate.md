# P5-T1r — architect — host-work-per-step candidate (D-197) and pending contract notes

**Goal.** Contract text only; no tolerance number, gate kind or test changes.
1. D-197: add a new row in v1.76 next to PW4-PW7 (next free PW id; PW8 is taken by the cumulative factor, so e.g. PW9;
   say which): a performance candidate that reduces host work per step outside the kernels on the GPU run path (SB1's
   quantity, measured by G5.9's tool as execute per step minus kernel event time per step), under exactly PW4-PW7's
   rules: result-neutral (MM6, PW3: G4.2b identity, output rows equal, RNG keys, restarts bitwise, all four gate sets),
   judged by BC13 against its parent, one change per commit, the perf-runner's pair table (P5-P2). Must respect SB1's
   rules (no O(N) host work per step beyond SB1's listed exceptions; a change may only remove host work). Name what it
   may touch (run loop, launch preparation, per-step bookkeeping, prefetch handshake, output staging calls) and what it
   may not (any result, the kernel's arithmetic, record bytes). Ranking for P5-B3 (v1.78): PW5, the new row, PW6, PW4,
   PW7 (G5.9 ranking with D-197). Cite G5.9's figures (orchestra/perf/P5-G5.9-profile.md).
2. Record notes (dated, reason as given) for decisions not yet in the contract text:
   - D-192 / D-193 / D-194 / D-195: report-only extra comparison points (WY at (a) 1k/10k/100k, (b) 1M, (c) 1M; KELP at
     (a) 1k/10k/100k/2M, (c) 1M; stock Parcels at (a) 1k-1M with the R-007 stop rule; our GPU before / after tuning
     ladder 1k-2M) extending v1.55 WF3 and OPEN-86 (a) for reporting only; never in BC8, BC13, PW8 or a gate.
   - D-196: PW3's application for the weekend: a change may merge with G5.7 failing only by F-B skips, provided the
     layout (c) coastal identity check (100k, 10 days, F-B's starts, candidate vs 4e8eb57e, bitwise per id) passes;
     G5.7 runs on every merged commit once F-B is in; failure -> trace and revert.
   - Task id fix: the G5.9 profile tool task is "P5-I2 (G5.9 tool)" (id clashed with the earlier P5-I2 case 2 parity);
     write it as P5-I2g wherever v1.78 names it (P5-T1q's ordering note (iv)).
   - P5-I3s / P5-I4 / P5-I5 / P5-W2 (bench-only tasks added by the conductor: soak driver, identity tool + case2
     probe-field fix, bench integration branch, stock adapter) in v1.78's BUILD split as a dated note.
**Read.** MERGE_SPEC v1.76 (PW1-PW8, SB1, MM6), v1.78 P5-P1 / P5-B3, v1.55 WF3, OPEN-86; DECISIONS D-189 to D-197;
orchestra/perf/P5-G5.9-profile.md; orchestra/reports/P5-P1-2-perf-runner.md.
**Files you may write.** orchestra/contracts/MERGE_SPEC.md, tolerances.yaml, gates.yaml (YAML parseable).
**Attempt budget.** 1. **Report.** Final message = section 8 report; saved as orchestra/reports/P5-T1r-architect.md.
