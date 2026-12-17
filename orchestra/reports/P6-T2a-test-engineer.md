# P6-T2a DRAFT bio tests — test-engineer (sonnet, medium)
Brief: briefs/P6-T2a-test-engineer-bio-drafts.md · Main checkout · Commits: none

## Result
BLOCKED (guard refusal; stopped correctly) — no files written, no checks run (0 of 5 stub-failure runs).

## The refusal
A Bash python heredoc that only READ orchestra/contracts/tolerances.yaml (yaml.safe_load, print P6 entries for G6.2,
G6.3, G6.4, G6.6) was refused by guard.py --as test-engineer: "test-engineer may not write
.../orchestra/contracts/tolerances.yaml (rule /orchestra/contracts/)". The command wrote nothing. The D-267 exception
(refused only for naming a protected path AND every file written is allowed -> use Write / Edit) does not fit a read, so
the agent stopped instead of switching tools. Same false-positive class as the conductor's own YAML-parse refusal at CP1
(F3) and the cp-source refusal (STATUS guard log).

## Agent's proposal (for the human)
(1) tests load tolerances.yaml through a test helper (e.g. tests/contract/bio/_biolib.py) that reads, never writes it —
conductor note: this is ESTABLISHED PRACTICE, e.g. tests/contract/p0lib.py and runloop / mesh tests
(test_g31b_builtin_lifetime.py, test_g33_checkpoint_file.py, test_g05b_*.py) read tolerances.yaml at test time; or
(2) the conductor supplies an extract of the numbers.

## Read so far (reusable by the restart)
Brief, _phase6.md; MERGE_SPEC v1.82-v1.95 (l. 5178-5643); src/parcels/gpu/bio/interfaces.py; gates.yaml P6 and suites
(suite `bio` already listed heavy; G6.2/3/4/6 file names match); P6-O1 report and staging files; tests/check.py (takes any
suite name; no change needed once tests/contract/bio/ exists); tests/contract/conftest.py and runloop/_rl.py (helpers do
not assert; plain imports); stub classification needs NotImplementedError raised from a src/parcels/**/interfaces.py
file (tests must call the stubs directly, no failing import-time work).

## Contract gaps noticed (not blocking)
SN1 "12 dates" vs tolerances / F-SUN first-of-month 2013; F-KZ _FillValue 1.0e20 vs NEMO 9.96921e36; no variable /
dimension names for synthetic Kz files (votkeavt / depthw used); curved profile needs c_curv < ~4.5 for n > 1.

## Guard-rule exception uses
none.
Cost: 109,955 tokens, 15 tool uses, 43.2 s (agent usage).

# P6-T2a2 DRAFT bio tests, G6.2 / G6.3 / G6.4 (restart) — test-engineer (sonnet, medium)
Brief: briefs/P6-T2a2-test-engineer-bio-drafts.md · Main checkout · Commit: conductor (drafts, no freeze)

## Result
DONE. 49 draft tests in tests/contract/bio/, and all 49 fail on the stubs with NotImplementedError from
src/parcels/gpu/bio/interfaces.py. No collection errors, passes, skips, or other / assert classes. Stub-failure runs:
2 of 5 (bio results 0000000027 and 0000000028, both at 2b6f8e16, dirty). Nothing was frozen and no manifest was edited;
tests/check.py is unchanged.

## Files
- _biolib.py: P6_FIXTURE_ROOT (staging, one-line switch to golden); tolerance(name), a read-only reader for
  tolerances.yaml P6; the independent NumPy references (SplitMix64 / RW5 checked equal to rng_hash, the Visser walk
  with the fold, RW4 sub-step counts, KZ3 cleaning from the raw NetCDF, the GR1 recursion); column picker; run drivers.
- Test files:
  - test_g62_growth.py (5), test_g62_lethal.py (6), test_g62_death.py (7)
  - test_g63_sun.py (3), test_g63_migration.py (8)
  - test_g64_random_walk.py (8), test_g64_kz_file.py (8), test_g64_well_mixed.py (4, including the naive-scheme test)
- A guard test asserts the three approved numbers: 1e-12, 120 s, 0.07.

## Inputs
- dt 1200 s (43,200 s for exact-landing growth).
- Biology numbers: C1 0.1, C2 0.02, T_thres 10; lethal limits (10, 25), class limits (5, 12) / (25, 30); D = 0, 1 h, 100 h.
- Well-mixed: N 1e5, 144 steps, 20 bins, c_curv 0.025, c_jump 0.5, kz_substep_max 256.
- Columns: deep 5350 m, shelf 170 m, partial bottom 855 m, thin 25 m.

## Contract gaps (for the architect / human at CP2)
1. **G-1:** RW6's fold H − |m − H| is not the identity in float64 for an in-range z off H's ulp grid. RW3 / DV4 / DV6
   assume it is. test_rw3_kc_zero_identity_arbitrary_z states the identity on purpose, to force a decision.
2. **Curved-profile well-mixed:** the reference scheme gives a max deviation of about 0.07 at n ≈ 160-179 (shelf
   column). It is borderline at the approved 0.07. The test uses c_curv 0.025 (n ≈ 179 ≤ 256).
3. **Naive-scheme test:** it discriminates only at the shelf column, linear profile (≈ 0.99 at day 2). The deep and
   partial columns give about 0.1.
4. **SN2 sun_table** takes a ConvertedMesh, which holds no glamt / gphit; the test reads them from the derived mesh file.
5. **RW4 n_outside_valid:** whether land and negative values count as outside-valid is not stated.
6. **RW4 K'':** the tests read the definition literally; tie integers depend on that reading.
7. **Fixtures:** SN1 says "12 dates" but F-SUN holds the first of each month; the F-KZ _FillValue is 1.0e20; variable
   and dimension names are not specified; the curved profile needs a small c_curv.
8. **Out of reach at function level:** BS4 second-execute, BS11 run timing, bio_step_scalars α (G6.1), host vs device
   tables (G6.5 / G6.6 / G6.7).

## Conductor notes
- **Process:** the agent ran plain python3 (scratchpad text-edit scripts and a `print(1)`) and one `sed -i` on its own
  _biolib.py. That breaks the "every Python command through orchestra/bin/run" rule; no guard refusal was involved.
  Repeat the rule in the next brief.
- **Conflict with the T1' stub (P6-T1d2):** test_g62_death.py::test_bs11_release_values_and_allocation uses np.float64
  at l. 148 / 153 / 157. Under D-273 M2 it must use np.float32 and add np.float64 as a refusal case. This follows the
  human's decision, not a contract question; it is fixed in the next test-engineer task.

## Guard exceptions
None.
Cost: 227,815 tokens, 47 tool uses, 1,449.7 s (agent usage).
