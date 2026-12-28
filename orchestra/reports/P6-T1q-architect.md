# P6-T1q architect report: MERGE_SPEC v2.02, trilinear temperature and egg development (D-308)
Brief: briefs/P6-T1q-architect-trilinear-egg-development.md · Saved by the conductor (condensed; diff read, both YAML files parse).
Branch p6-v202, commit **8266c00f**. Status: D-311.

## For the human (8 items; what the conductor did with each under D-310)
1. One land point among the 8: no temperature in that step (no development, growth or lethal clock). Given: D-309.
2. Above the first T level (about 0.5 m) the line through the two top levels is extended; standard depths also in partial bottom cells.
   Default of the code, D-308.
3. Seven cells of the last column and some of the outer frame count as land in our mesh but hold file temperatures: used as they are. Default.
4. A beached larva that is alive gets cause 2 with stage > 0; deaths are counted by stage 0 only. Applies "recorded, not a death".
5. The hatching step gives 2.2 mm plus one full step of growth. D-308's words.
6. The two "no land value" tests and the KELP temperature comparison no longer fit: retired. Consequence of D-308.
7. **New tolerance 1.0e-12 degC for reproducing a linear field (expected rounding about 1e-13). PARKED, needs the human.**
8. Setting names: `length_init_mm` goes; `egg_duration_a`, `_b_per_degc` (size at most 1, only to keep exp in range), `_c`, `_d`, `_i` come.

## Bytes (to be confirmed by the build)
24 B of biology and 139 B per larva, unchanged: an egg stores -F in `bio_length`. Kernel parameters +72 B: 3,600 B on main, 3,904 of 4,096 B
with tasks 3 and 4. Static device memory +6,504 B once.

## CPU = GPU
exp(b T) is one shared function of add, subtract and multiply; no library exp; fastmath and FMA off. Stated bound 4.4e-16 relative (derived).

## Counting larvae at coast, surface, floor
From the output rows by recomputing the 8 points; exact only if every step is written, else a lower bound. `bio_nan_t_steps` is exact in
larva-steps.

## Size
Code: small. Tests: about 14 files and the shared helper. bench/expb still uses `length_init_mm`.

Guard check: no refusals. Cost: 186,616 tokens, 150 tool uses, 632.5 s.
