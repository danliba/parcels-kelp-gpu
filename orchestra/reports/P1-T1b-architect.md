# P1-T1b Contract v1 part B (seam rows, plan items 1/3/4/6) — architect (opus, high)
Brief: briefs/P1-T1b-architect-contract-v1-seam.md · Main checkout · Commits: none (draft uncommitted until step 3)
Cost: 135,762 tokens, 47 tool uses, 653 s (conductor, from agent usage)
## Result
PASS (draft) — part B rows written, marked "draft, pending human (checkpoint 1)"; D-033..D-041 pending; part A unchanged.
Conductor checks: tolerances.yaml parses (keys version, P0, P1, P2, P4, P4b); gates.yaml unchanged by part B (P0, P1,
P2b, P4b); verify_manifests: the 3 expected contract mismatches only. OPEN-16 checked by the conductor:
~/data/golden/p0/kelp/w10_10k/kelp_traj.nc stores lon, lat, z (and vel_*) as float64 -> no new golden needed.
## OPEN items (architect's recommendation)
- OPEN-12 after OUTSIDE: (a) KELP semantics: no exception, particle frozen in its slot, written with its codes; a user
  recovery kernel sees state 51/60 for that one step; (b) stock Parcels raise.
- OPEN-13 stock Particle float32 x/y/z: (a) KELP-path SoA always float64; the class dtype only for Parcels-visible arrays
  and output (keeps G2.3); (b) refuse float32 (breaks G2.3).
- OPEN-14 GPU math mode: (A) fastmath off; FMA contraction off on GPU, proven by a probe kernel (a = 1+2^-30,
  b = 1-2^-30, c = -1: a*b + c == 0.0) and a PTX scan for fma/mad; IEEE div/sqrt; libdevice transcendentals. W field and
  RNG hash/uniforms bit-identical CPU vs GPU; G4.1 by tolerance (cos in every RK stage); G4.2 GPU reruns bit-identical
  per particle id. (B) fork-owned cos/log/sin: G4.1 bit-identical but exact G2.1 per-step agreement with KELP lost.
  (C) fastmath rejected. Must be decided before Phase 4 tests are frozen; P4 tolerances are written for (A).
- OPEN-15 G2.1 edge sets: (a) gate per-step separation and codes on edge_surface and edge_bottom; day-10 metrics report
  only (amends D-020/D-021 "report-only" for per-step and codes).
- OPEN-16 KELP golden position dtype: must be float64 -> RESOLVED by the conductor's check (float64).
- OPEN-17 plan item 3: (a) Phase 5 gate = G5.1-G5.4 + G5.2; G5.5 deferred to Phase 8; a G5.5-proxy R report runs 223
  days on M31 cycled with records reloaded from disk; (b) keep G5.5 if ~24 GB of season data come before the Phase 5 freeze.
- OPEN-18 tracer placement: (a) KELP path samples KELP's T-cell values; Parcels-API sampling stays stock, half-cell shift
  documented; exact rule in the Phase 2 contract step.
- OPEN-19 memory: 2.5 M slots (25 % margin), ring depth 4 (min 3), peak VRAM <= 4.5 GB of 6 GB.
- OPEN-20 KELP path: dt whole seconds, release times on step boundaries, else refused in v1 (exact float64 clock).
## What changed
- MERGE_SPEC.md: change log; part "Contract v1 (seam rows) -- DRAFT": v1.11 OPEN table; v1.12 status codes S1-S13 (dry
  ring in domain with zero velocity; open S/N/W edges -> 51/60; closed E wall; exact grid edge/node incl. R-007
  x = -79.708336, code 52 never on the KELP path; surface clamped, 61 never, SURFACE_HIT reserved; BOTTOM_HIT reserved;
  delayed release; BEACHED never set; user Delete; time-window refusal); v1.13 SoA fields/dtypes, z in m not s, slot
  states FREE/PENDING/ACTIVE/RETIRED, no data moves between slots; v1.14 identity (particle_id int64, cf_role
  trajectory_id, fork id k = KELP index k); v1.15 RNG (SplitMix64 unchanged, key (seed, realization_id 0, particle_id,
  step_i, component); int64/uint64 promotion pitfall; 3-D C-grid step has no diffusion, so G2.1/G4.1 draw no randoms);
  v1.16 time (fork run loop owns the clock; bracket as KELP _resolve_time_bracket; I6-1 matched by time values);
  v1.17 math mode M1-M8; v1.18 package identity; v1.19 memory (~88 MB per record for the Peru crop; <= 140 B per slot);
  v1.20 plan items 1, 3, 4, 6; v1.21 tracer placement and what is left.
- tolerances.yaml: change log; P2: G2.1 per_step <= 1e-6 m horizontal and vertical, codes exact, all three sets;
  trajectory_main day 1 and day 10, horizontal median 0.01 / p95 0.1 / max 1.0 m, vertical 0.001 / 0.01 / 0.1 m;
  trajectory_edge codes gated, separations report only; G2.2 status_mapping. P4: G4.1 per_step 1e-6 m; day10 (plan item
  1) horizontal 0.1 / 1.0 / 10 m, vertical 0.01 / 0.1 / 1 m; w_field abs 0; G4.2 rerun_bit_identical and
  rng_hash_uniforms abs 0; rng_normals rel 8 eps. Test file names marked as proposals.
- gates.yaml: not edited (P2/P4 gates left for the Phase 2/4 contract steps). interfaces.py: not changed.
- DECISIONS.md: D-033 status codes, D-034 storage, D-035 identity + RNG, D-036 time, D-037 GPU math mode + G4.1 metric
  (plan item 1), D-038 G2.1 numbers (plan item 6), D-039 Phase 5 done-criterion (item 3), D-040 Ichthyop to Phase 6
  (item 4), D-041 package identity + memory budget. All "Approved by: pending (human)".
## Left (v1.21)
gates.yaml P2/P4 entries and final test names; Phase 2 fixtures (per-step states at t = 0, 24, .., 240 h — the P0 golden
has 4-hourly output only —, designed edge-case particles, time-bracket cases); oracle-keeper lists every libm call in
KELP's 3-D step besides cos in _z0; Phase 2 stubs; what a user kernel writing x/y/z does under OPEN-13 (a); R-006 stays
with the Phase 3 G3.2b contract.
## Out of scope, noticed
ORCHESTRA.md G2.1 says "10 looped days"; D-002 (amended) says real days. Followed D-002; conflict noted in v1.20 (v0.4).
