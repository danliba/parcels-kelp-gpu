# P5X-T4b — architect: WC6 tolerance amended to abs 5.0e-9 m/s (D-257)

Cost: 93,118 tokens, 56 tool uses, 278 s.
Conductor checks: only MERGE_SPEC.md and tolerances.yaml changed; both YAML files parse; 5 `abs: 5.0e-9` entries in
the P5c group.

## Result
OPEN-120 was amended in MERGE_SPEC v1.81 (WC6, WC8 (1) and (2), WC12, the tolerance paragraph, the OPEN-120 record and
the header / change log) and in tolerances.yaml P5c:
- G1.4c: wc_equals_w_fixed, exclusion_still_needed, residual_detected;
- G1.4d: wc_equals_w_fixed, exclusion_still_needed.

abs 1.0e-9 → 5.0e-9 m/s, rel 0. The binding text is marked "changed 2026-12-14, P5X-T4b, reason D-257; was ...".

Thresholds now stated:
- exclusion and residual over E: > 5.0e-9 m/s;
- residual at the surface: > 0 m/s;
- dry-run bound abs / 3 = 1.67e-9 m/s (P5X-T5 maximum 1.19763e-9 = 0.24 of abs, 0.72 of the bound).

Unchanged: surface and floor abs 0 (D-256), cpu_gpu_identity abs 0, every metric, horizon, test path and gate.
gates.yaml is unchanged.

## Contract issue (noted, no action)
The per-column median miss of uncorrected W (2.9e-8 m/s) is now only 5.8x abs_e (it was 29x), so in single columns a
missing fix could pass. The gated WC8 (2) uses the per-record maximum over E (≥ 5.4e-7, 108x), so the gate still
separates. This is stated in OPEN-120 and in the tolerance reason.

## For P5X-T5
Restate the dry-run maximum and its ratio against 5.0e-9 (0.24) in the freeze report, and confirm that the tests read
abs from tolerances.yaml.
