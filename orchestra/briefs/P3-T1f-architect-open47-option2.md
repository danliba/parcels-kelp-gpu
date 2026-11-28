# P3-T1f — architect — write OPEN-47 option (2) into the contract (D-078) + pending text clarifications

Goal: the human approved OPEN-47 option (2) exactly as recommended in DECISIONS.md "OPEN-47 ... ### P3-T1e analysis"
(D-078). Write it into the contract, mark every change "P3-T1f (reason D-078)" with date 2026-11-28. Items:
 1. v1.40 SC5: closed form with fac = (ra·DEG2RAD)/M, ra = 6371229.0 m (the F-A mesh's), float64, evaluation order
    as in option (1)/(2): λ(t) = λ0 + ((t·u0)·fac)/(M·cos(φ0·DEG2RAD)); one sentence on the source (KELP divides flux
    u·e2u·e3u, e2u from ra, by its own edge length M·Δφ; nemo_cgrid.py:100-107, 184-193); also state
    λ_M(t) (fac = 1) as stock Parcels' scheme (facts F2). Update the z0 sentence for the new layout if needed
    (z0 values unchanged: 5, 15, 25, 35, 43 m).
 2. v1.40 SC4: text of (1) and (2) unchanged as gates (thresholds, 60 rows, empty deletion logs); reported items:
    stock (float64) vs λ_M, fork vs stock (KELP's metric factor, ~61 m max expected), KELP vs SC5. Stock run uses
    pclass get_default_particle(np.float64) (parcels._core.particle.get_default_particle, D-076 (2)).
 3. v1.43 F-A design per option (2): K = 6, e3t_1d = 10 m per level, mbathy = 5 in every column, level 5 land
    everywhere (tmask/umask/vmask 0 at k = 5, NEMO jpk), e3t_0 = (10, 10, 10, 10, 6, 10); H 46, hdept 43, hdepw 46
    unchanged; vozocrtx = u0 at every face of levels 0-4 and the fill value at level 5; vovecrtz 0 at interfaces 0-4
    and fill at 5 (depthw 0..50 m), deptht 5..55 m; closed_form.npz adds lon_m (60, 61) f8 and fac () f8; self-check
    (1) KELP vs SC5 with fac; (3) adds "level 5 is land"; new (6) stock vs lon_m with h max ≤ 1e-5 m and v max
    ≤ 1e-6 m (on failure the oracle-keeper stops and reports). Stock pclass as item 2. Keep everything else.
    Specify "the fill value" concretely (the real files' land encoding: NaN in float32 as in ~/data/raw, or say which).
 4. tolerances.yaml P3.G3.2b analytic_interior: one fac sentence in the h reason; replace the stock sentence by F3
    (float32 storage in default particles; float64 pclass now used). P3.G3.2c reported quantity adds "stock (float64)
    vs λ_M; fork vs stock (KELP's metric factor)". NO number, metric, horizon or threshold change.
 5. OPEN-44 row: dated note "SC5/F-A amended by D-078 (OPEN-47 option (2))". OPEN-47 in DECISIONS: set
    "Decision: option (2), D-078". Mention RISKS R-010, R-011 where SC5 / F-A cite R-006.
 6. Pending clarifications to fold in (already approved by the conductor under D-054, text only):
    D-076 (2) (F-O: `parcels._core.particle.get_default_particle`, not a top-level name) and D-077 (F-M self-checks
    (3) finite where status != 4, (4) bit-identical by bit pattern incl. NaN; codes.npz lon/lat/z NaN at index >= 1
    where status is 4).
 7. Change-log / status lines at the top of MERGE_SPEC as the previous passes did.
If any item would change a gated number, tolerance, metric or an SC4 expected outcome, STOP and report it as a
question instead of writing it (D-075).

Files to read: DECISIONS.md D-073, D-076, D-077, D-078, OPEN-47 incl. "### P3-T1e analysis" (lines ~865-1000);
MERGE_SPEC.md v1.38 OPEN-44 (:1640), v1.40 SC4/SC5 (:1679-1698), v1.43 (:1735-1781), the top status lines (:1-40) and
the change log near :160-180; tolerances.yaml P3 block (:1700-1820); RISKS.md R-006, R-010, R-011;
orchestra/reports/P3-T1e-architect.md. Read-only reference: oracle/p3_analytic_sphere.py (current builder).
Files you may write: orchestra/contracts/MERGE_SPEC.md, orchestra/contracts/tolerances.yaml,
orchestra/contracts/gates.yaml (only if a reference text needs it; no gate change), orchestra/DECISIONS.md
(OPEN-47 decision line, your own D-079 entry listing what you changed).
Contract sections: v1.38 OPEN-44, v1.40 SC4, SC5, v1.43 F-A, F-M, F-O; tolerances P3.G3.2b analytic_interior, P3.G3.2c.
Tests that must pass: none (no Bash). Conductor checks afterwards: YAML parses, only text changed in tolerances
(numbers identical), stubs untouched.
Attempt budget: one session.
Dependencies: D-078 (human), commit 11d2110f.
Out of scope: src/, interfaces.py, tests, fixtures; any change of number/threshold/gate.
Report: final message (conductor saves orchestra/reports/P3-T1f-architect.md): each edit with file:line, the D-079
text, and any question you did not resolve.
Git: do not commit. No Co-Authored-By trailers anywhere (CLAUDE.md).
