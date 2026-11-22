# P3-T3 — oracle-keeper — Phase 3 fixtures (part 1)
Cost: 126,921 tokens, 45 tool uses.
F-O parcels_schema: done, 3/3 self-checks pass (parquet sha256 5ccd1882..., PROVENANCE 9f9f9a44...; script
oracle/p3_parcels_schema.py ddf753c2..., helper oracle/p3_common.py 4274d19d...); 2.6 s under the exclusive lock.
Approved by the conductor (D-076 (1)). Wording: get_default_particle lives in parcels._core.particle (D-076 (2)).
F-A analytic_sphere: FAILED self-check (1): KELP vs SC5 closed form h max 61.37 m (median 31.2 m) vs 1e-5 m; v = 0;
checks (3), (4) pass. Cause: KELP's metric M = 111120 m/deg vs NEMO ra·DEG2RAD = 111198.9 m/deg in e2u, so KELP's u =
1.000710254·u0; with that factor the closed form matches to 5.4e-7 m. Outputs moved to
/home/danliba/oracle-scratch/p3_analytic_failed_attempt1/. Held: OPEN-47 (human). Attempt 1 of 2 used.
F-M: not started (stop rule). Golden not frozen. Continued as P3-T3b.
