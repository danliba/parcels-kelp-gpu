# P5-T1s — architect — PROPOSAL: built-in GPU-side lifetime (D-199) + PW9 host fix (status: proposed, pending human)

**Why.** orchestra/perf/P5-PW9-soak-host-profile.md (P5-P1p, 32-day full-rate soak, src 4e8eb57e): the HD2 (iv)
user-kernel round trip is 88.7 % of host time in execute (0.779 s/step; steady state execute 1.405 s/step vs step
kernel 0.400 s). The soak's user kernel is the SL7 lifetime idiom (bench/soak.py `make_lifetime`: age += dt; Delete
where age >= lifetime_s). D-199 (human): production runs always delete at a maximum age (100 days) and Phase 6 adds
temperature mortality, so the preferred PW9 fix is a built-in max-age deletion in the kernel, results identical to the
Python Lifetime kernel. The P3-AUDIT 9.3 sites are negligible (0.37 %).
**Goal.** Write contract text with status "proposed, pending human (D-199)" for:
1. A built-in lifetime: where the setting lives (run option / KelpConfig field / biology hook parameter; choose and say
   why, considering PL-2's plug-in slots and Phase 6's mortality), the age quantity (a particle variable `age` advanced
   by dt each step, or t − release time; whichever makes it bit-identical to the SL7 idiom: age accumulated in float64
   by repeated + dt, compared with >=), the step at which the test runs relative to RK4, the biology hook and the
   status codes (same step and order as a user kernel listed after the advection kernel), the status code / failure
   reason written (equal to the Python kernel's Delete path: rows, codes, deletion step, retirement and room writes),
   CPU and GPU builds both (the CPU path stays the parity reference), off by default (no change to any existing result).
   Identity rule: a run with the built-in lifetime equals the same run with the Python Lifetime kernel bitwise per id
   (dumps, output rows, codes, deletion step) on CPU and GPU, plus restarts. SB1: no per-step host work for it; HD2 (iv)
   round trip absent when no Python user kernel remains. Test ideas for the test-engineer. Name what the soak (G5.8)
   would use after it lands (a re-run is the human's call).
2. A PW9 host candidate found by the same profile: `_warn_outputdt_release_desync` (src/parcels/_core/particleset.py
   l. 528-530, called from ParticleSet.execute l. 451) runs a Python generator over every release time on each execute
   call: 87.9 s of 2,024 s (≈ 2.7 s per daily execute). Proposed: a vectorised test with the same warning condition and
   text (shared CPU / GPU code under src/parcels/_core; result-neutral; the warning fires in exactly the same cases,
   including NaN / inf handling). Say whether it is PW9 (host code of the GPU run path) or needs its own line, as it is
   shared with the CPU path.
3. Where these sit in P5-B3's order (PW5 in progress; then PW9 = these) and whether (1) is Phase 5 (PW9 extension) or a
   new phase item, given MM6 (result-neutral) and that it adds a feature.
**Read.** MERGE_SPEC SL7, HD2, SB1-SB3, PW1-PW9, MM6, FK1, K-rows on the biology hook and status codes (grep), G5.8 /
SK1; DECISIONS D-197, D-199; orchestra/perf/P5-PW9-soak-host-profile.md; orchestra/reports/P5-P1p-perf-runner.md;
bench/soak.py make_lifetime; src/parcels/kelp/run/_run.py (user-kernel path, _execute_kelp, advance_parcels_t);
src/parcels/_core/particleset.py l. 440-460, 520-535; STATUS PL-2 (plug-in roadmap).
**Files you may write.** orchestra/contracts/MERGE_SPEC.md, tolerances.yaml, gates.yaml (YAML parseable), proposed
rows only; mark each "proposed, pending human". No numbers or tolerances changed.
**Attempt budget.** 1. **Report.** Final message = section 8 report with a short phone-friendly summary of the
proposal and the questions for the human; saved as orchestra/reports/P5-T1s-architect.md.
