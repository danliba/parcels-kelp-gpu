# P5X-T4 — architect: v1.81 marked approved (D-254)

Cost: 235,482 tokens, 183 tool uses, 664 s.
Conductor checks (2026-12-14):
- only the three contract files changed;
- gates.yaml and tolerances.yaml parse, and both have a P5c group;
- no `options` keys are left in the tolerances P5c group;
- the remaining "DRAFT, pending human" strings are the kept "was ..." record text;
- the tolerances manifest mismatch is expected until P5X-T5's refreeze.

## Result
v1.81, every DRAFT pointer, gates.yaml P5c and tolerances.yaml P5c are marked contract v1, approved 2026-12-14
(D-254). The eight answers equal the written recommendations, so these are all unchanged:
- every rule and number;
- the tolerances (wc_equals_w_fixed abs 1.0e-9 m/s rel 0; surface, floor and CPU-GPU identity abs 0);
- the gates and their kind, suite, gpu flag and tests (G1.4c, G1.4d, G2.3d).

The settled `options` keys were removed (8). Dead branches for options not chosen were removed and kept as "was ...".

## E-W1 settled
`PARCELS_KELP_CONFIG = '<path>': w_surface = "residual" (uncorrected W) is refused for particle runs; it is allowed
only in the per-step parity tests of MERGE_SPEC v1.81 PX1 and the KELP multi-step records of class KX (v1.81 TF20,
TF32), which set parity = true (D-248)`

Fixed parts the test checks: `residual`, `parity = true`, `v1.81 PX1`, `KX`, `D-248`.

The WARNING for an accepted parity config was changed to the same form. This goes beyond the brief: the KX tests also
set parity = true. The conductor accepts it, since it follows from OPEN-125 (b) as approved.

## Change list
Line-level list in the agent's hand-back; summary:
- MERGE_SPEC: header l. 189-197; change log l. 1221-1252; the pointers (OPEN-3, W7, W8, v1.22, OPEN-24, C1-C3, C5,
  v1.28, F-E, SL8, SC2-SC4, AU4, v1.43, F-M, F-A, CR8, RR1, GS1, F-C, CV3, BC1, BC11, SK1, PW1, F-W, F-B, F-G); the
  v1.81 header, status and row marks (l. 4875-5060).
- gates.yaml: l. 37-40, l. 321-334, the pointers at l. 615, 699, 828 and 1113, and the P5c block l. 1633-1696.
- tolerances.yaml: l. 46-49, l. 446-462, and the P5c block l. 4528-4821 (13 status lines; abs comments).

## For the conductor
- Next: P5X-T5. The G2.3d test checks the `KX` fixed part.
