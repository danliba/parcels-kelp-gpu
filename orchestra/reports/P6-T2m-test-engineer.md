# P6-T2m test-engineer report: frozen-test errors N1 and N2 (D-303)
Brief: briefs/P6-T2m-test-engineer-n1-n2.md · Saved by the conductor (condensed). Test-only commit 0505842b (on 60c670e9),
merged into main. f79376ad is a local merge for running only.

## Changes (reviewed by the conductor: exactly what D-303 approves)
- N1, bio/test_g66_config.py `_stock_run` (BC2): `m.replace(str(out), "<output>")` on each returned message; the comparison,
  order and number of messages stay exact.
- N2, bio/test_g63_migration.py (GR4, BS8 (6), (7)): `_rig` gains `length=5.0`; only test_dv1_only_feeding_larvae_migrate
  passes 1.0 / 2.5 / 5.0 mm. Expected values unchanged.

## Results (checked by the conductor)
bio -k "g66_config or g63_migration" on f79376ad: 110/112, bio/0000000108. g66_config all pass. The 2 failures are the
sun-table placeholders of task 3.

## Guard check
No refusals.

Cost: 49,208 tokens, 18 tool uses, 85.7 s.
