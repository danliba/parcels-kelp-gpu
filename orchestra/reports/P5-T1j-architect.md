# P5-T1j Write D-175 (OPEN-103, OPEN-104, AC3 close path) — architect (opus, high)
Brief: briefs/P5-T1j-architect-open103-104.md · Main checkout (no branch) · Commits: committed by the conductor with P5-T1i
Cost: 112,044 tokens, 57 tool uses, 238 s (from the agent's returned usage)

## Result
PASS: D-175 items 1-4 are written. The conductor's YAML parse is OK (gates.yaml, tolerances.yaml).

## What changed
1. OPEN-103 (a):
   - the v1.67 table entry is decided;
   - BC8: if the early baseline stands, the re-check's B medians are its probe figures. P5-P0 keeps 5 repeats per N,
     and G5.6 reports their medians, spread and ratio to B at the same N; no rule reads the ratio;
   - the pointers in v1.78 P5-P0 / P5-P1, tolerances.yaml P5.G5.6 report_contents and the gates.yaml G5.6 note are
     replaced.
2. OPEN-104 (c), written into PW1:
   - (i) always the static bound N · n64 / (R64 · kernel time per step) at 100k, 1M and 2M. n64 comes from
     inspect_sass (PTX if nvdisasm is missing); R64 = SMs × fp64 units per SM × the SM clock from nvidia-smi;
   - (ii) when the counters are accessible under WSL2, the Nsight Compute fp64-pipe fraction and the float64
     instruction counts by class at 1M layout (a); otherwise "not measured", with the reason;
   - condensed in the v1.76 tolerance paragraph, tolerances.yaml P5.G5.9 and the gates.yaml G5.9 note.
3. AC3 case B (D-054 clarification): "the fork's own close path" is numba.cuda.close() (CX5), as the test already
   uses, so no test change is needed.
4. D-174 status line updated; change logs; the header status lines of tolerances.yaml and gates.yaml now cover
   P5-T1i and P5-T1j.

No number, threshold, metric, horizon, gate, kind, suite, gpu flag, report path, test id or signature changed.

## Tests
None run.

## Attempts
n/a.

## Contract issues
None.

## Out of scope, noticed
1. tolerances.yaml P5a.G4.4a context_reset and the gates.yaml G4.4a note still say "the fork's close path" without
   naming the call. They point to AC3 (for P5-T4d's information).
2. PW1 does not say how the per-step float64 figure treats the SB1 host time outside kernels. Only the kernel figure
   has a fixed method.
3. D-174's body still says "Raised, pending human" above the OPEN list; only its status line was changed.
