# P5-T1i Pre-freeze clarifications; D-170 / D-171 additions — architect (opus, high)
Brief: briefs/P5-T1i-architect-pre-freeze.md · Main checkout (no branch) · Commits: none yet (OPEN-103 / OPEN-104 pending human)
Cost: 215,859 tokens, 83 tool uses, 658 s (from the agent's returned usage)

## Result
PASS: all goal items written as clarifications; two OPENs raised. Conductor checks: gates.yaml and tolerances.yaml
parse; src/parcels/gpu/backend/interfaces.py parses and imports with its three contract names.

## What changed
1. P5-T1h carried items:
   - BC8: the perf-runner records which precondition held, in G5.6 next to the gates-run line. A non-PASS G4.2b stops
     for the conductor (D-169 (4)).
   - BC8 and v1.78 P5-P1: one commit, from a fixed checkout, for the re-check, the head repeats, G5.9 and the
     cold-read pair; no merge touching src/, bench/ or tests/ in between.
   - BC8: probe figures → OPEN-103; meanwhile P5-P0 runs 5 repeats per N.
   - BC10: the day 1 / 10 / 30 dumps for the head repeats, the cold-read run and its warm partner. DW2 (ii) compares
     their day-30 dumps.
   - A note in v1.78 P5-P0.
2. D-170:
   - WF3 extended to G5.6: layout (a), 1M, and 2M only if the 1M VRAM peak is ≤ 4.5 GB; GPU only; report only; never
     in BC8, BC13, PW8 or any acceptance rule.
   - Its own G5.6 section, with R-010 / R-011 notes and the public label "WY GPU (comparison)".
   - Notes in OPEN-86, AC11 and BC8.
   - New BUILD items P5-W1 (integration-engineer, bench/ only) and P5-P0b (perf-runner).
   - tolerances.yaml P5.G5.6 quantity text; gates.yaml G5.6 note.
3. D-171 (2): the float64 share (of kernel time and of per-step time, at least at 1M layout (a)) added in PW1, the
   v1.76 tolerance paragraph, tolerances.yaml P5.G5.9 and the gates.yaml G5.9 note. Method → OPEN-104.
4. Test-engineer questions:
   - (a) GB2 / GB3 and the stub docstring: the selecting string is the registered name "nemo".
   - (b) AC12: the message names every item that differs: size, sha256, or both.
   - (c) AC3: the pending count is `len(numba.cuda.current_context().memory_manager.deallocations)`.
   - (d) AC1: compile_scan_twin reads the targetoptions at call time, passes fastmath= explicitly, and compiles on
     every call.
   - (e) AC7: AO3's staging is pageable and not on the allow-list; a pinned allocation would be a finding.
   - (f) RW1: the lookahead record is optional at depth 4 and at depth 3.
5. Change logs in all four files; D-174 in DECISIONS.

No number, threshold, metric, horizon, gate, kind, suite, gpu flag, report path, test id, signature or
_CONTRACT_NAMES entry changed.

## Tests
None run (conductor parse / import checks above).

## Attempts
n/a.

## Contract issues
Both pending human:
- **OPEN-103**, the baseline's probe figures when the early baseline stands. Recommends (a): the re-check's B medians,
  mirroring D-169 (7) (c). P5-P0 keeps 5 repeats per N and reports the shift of the same commit between sessions;
  no rule reads that figure.
- **OPEN-104**, the method for G5.9's float64 share. Recommends (c): Nsight Compute fp64-pipe metrics when the
  counters are accessible, plus always a static lower bound N · n64 / (R64 · kernel time), from the production
  kernel's float64 SASS count and the card's float64 rate at the measured clock.

## Out of scope, noticed
1. The header status lines of tolerances.yaml and gates.yaml were not updated.
2. The D-169 (4) fallback is effectively dead: G4.2b passes on 8f955426 without P5-B1, so a G4.2b failure at P5-I1 is
   a real regression. BC8 says so.
3. AC3 case B: the test uses `numba.cuda.close()` as the close path, while AC3 cites DM4 / GS2. Not changed.
4. The AC1 fix needs P5-B1's twin builder to pass fastmath and compile on every call (part of the existing bug fix).
5. The P5-W1 / P5-P0b briefs must state the D-172 label. P5-W1 has no smoke run in the contract; P4-W2 had a 1k smoke.
6. AO3 was left untouched; only AC7 says "pageable".
