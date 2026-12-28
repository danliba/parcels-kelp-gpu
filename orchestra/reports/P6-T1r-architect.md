# P6-T1r architect report: interface stubs of v2.02 (IF5 (6))
Brief: briefs/P6-T1r-architect-v202-stubs.md · Saved by the conductor (condensed; diff read). Branch p6-b8-base = stubs + p6-v202 (8266c00f).
`import parcels` raises ImportError on it until the implementation (P6-B8n) is there: by design (D-205).

## Names and order
- Keys (35, was 31): seed, temperature_file, temperature_variable, length_hatch_mm, length_feeding_mm, egg_duration_a,
  egg_duration_b_per_degc, egg_duration_c, egg_duration_d, egg_duration_i, growth_c1_mm_per_day, ... rest unchanged. `length_init_mm` is an unknown key.
- `BiologyConstants`: at the end `egg_b`, `egg_f0`. `DeviceBioTables.t_axes` at the end (default None). `upload_bio_tables(constants,
  kz_nsub_const, ny, nx, t_axes)`: X, Y, Z end to end, float64. Plan entry `bio_t_axes`, 6,504 B on Peru.
- `convert_mesh` result: attributes glamt, gphit (ny, nx) and gdept_1d (K,), float64, or None.

## For the next contract edit
- BC1's table lists the egg keys before `length_feeding_mm`, IF5 (6) after it: align BC1.
- The refusal of a mesh that is not separable is also in `sample_temperature` (the architect's reading of TS2).

Guard check: no refusals. Cost: 233,286 tokens, 74 tool uses, 216.3 s.
