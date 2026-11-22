# P3-T1a/b Phase 3 contract rows (DRAFT for the human) — architect (opus, high, maxTurns 120), main checkout
Two sessions on this one brief: P3-T1a does part A, P3-T1b does part B (it reads what part A wrote and extends it).
Phase 3 = run loop and storage (ORCHESTRA.md section 7): G3.1 daily releases fill free slots, no particle moves in
memory; G3.2a output schema matches stock Parcels and opens with stock Parcels tooling; G3.2b status counts match KELP
on the edge cases and stock Parcels only on an interior analytic case; G3.3 restart from a checkpoint gives a
bit-identical continuation. Everything is a DRAFT until the human approves (checkpoint 1): mark new rows "draft",
put every real choice in a new OPEN item (continue from OPEN-31; options, consequences, a recommendation), and log the
draft as D-071 (part A) / D-072 (part B) "pending". D-054 pure clarifications of existing rows may be written directly
and listed. Do not change any existing number, tolerance or gate; do not edit tests.
Inputs already decided by the human (write them as rules, not OPEN items): DECISIONS D-066 (3) OPEN-30: refuse at
setup with a clear error unless dt divides the record spacing and the run start lies on the dt grid of a snapshot
(exact rule yours); D-066 (4) OPEN-31: a non-finite start position marks only that particle OUTSIDE (reason: your
proposal, following find_elements / v1.12) and the step does not raise for the call; D-066 (5) memory policy: heavy
suites take the exclusive machine lock (state which suites are heavy, e.g. a gates.yaml / suite-level flag, so the
test-engineer can implement it in check.py together with audit A6-1, A6-3, A9-1 as the first Phase 3 task).
Facts from the conductor's survey (verify before relying on them):
- Stock Parcels 4.0.4.dev7 and the fork write PARQUET (pyarrow), not zarr: parcels/_core/particlefile.py (fork file
  identical to stock): get_schema :32-49 (one Arrow field per Variable with to_write, field metadata = Variable attrs),
  set_metadata :127-134 (feature_type, Conventions, ncei_template_version, parcels_version, parcels_grid_mesh;
  parcels_kernels added in particleset.execute), write :146-186 (one row group per output time, long form, one row per
  particle and time, _to_write_particles :204), stock reader read_particlefile :230-290. Default columns t float64,
  z/y/x spatial dtype (float32 default), particle_id int64. MERGE_SPEC v1.14 I4 (:835) and ORCHESTRA G3.2a / G5.3 say
  zarr: resolve (OPEN item; recommendation: follow stock, i.e. Parquet, the gate wording "dims, variables, dtypes,
  attributes" becomes "columns, Arrow dtypes, field and schema metadata, row order").
- Schema reference: ~/data/golden/p0/parcels/{w10_10k,short_1k_1d}/parcels_traj.parquet (stock output, oracle/golden_parcels.py).
- Restart: ParticleSet.from_particlefile raises NotImplementedError in stock and fork (particleset.py:281-308 in the
  fork); there is no stock checkpoint mechanism: the contract must define one (what is saved: SoA columns, step_i, run
  clock, bracket state, record cache rebuildable or not, RNG key state (v1.15), next particle_id, config, mesh identity;
  file format; when written; how resumed; what "bit-identical continuation" compares).
- The KELP path writes output today only through the stock writer (visible x/y/z float32, t, particle_id); missing vs
  the contract: kelp_status / failure_reason int8 columns (v1.12 :747), parcels_fork_commit metadata (v1.18 PK4 :947),
  RETIRED -> FREE after the final output record (v1.13 :811), and which slots get rows (PENDING / RETIRED / OUTSIDE).
Part A (P3-T1a): new part "## Contract v1 (Phase 3 rows)" at the end of MERGE_SPEC.md, v1.32 open items, then rows:
  (1) slots and releases: daily releases, FREE -> PENDING -> ACTIVE -> RETIRED -> FREE, lifetime (if any; OPEN item
      if the plan does not fix it), capacity (v1.19 B1), "no particle moves in memory" as a checkable rule (G3.1);
  (2) checkpoint / restart (G3.3) as above, incl. v1.14 I2, v1.16 T4, v1.15 RNG; interface stubs (new names in
      src/parcels/kelp/run/interfaces.py or a new src/parcels/kelp/io/interfaces.py; signatures + docstrings,
      NotImplementedError bodies; v1.27 binding rules);
  (3) OPEN-30 setup rule and OPEN-31 non-finite rule (decided), placed as amendments of v1.24 K3 / v1.12 with dated notes;
  (4) the memory-policy statement (heavy suites) and the check.py evidence task statement (A6-1, A6-3, A9-1) as a
      gates.yaml header note / P3 note (the test-engineer implements).
Part B (P3-T1b): rows for
  (5) output (G3.2a): format (Parquet OPEN item), columns and dtypes incl. the fork extras (kelp_status, failure_reason
      int8; parcels_fork_commit), rows for which slot states and times, row order, metadata, "opens with stock Parcels
      tooling" = stock read_particlefile in the oracle env reads the fork's file; amend v1.14 I4;
  (6) status counts (G3.2b): KELP edge cases (which fixture: F-E or a new multi-step execute-level case, audit A4-1)
      and the interior analytic case vs stock Parcels with tolerances from the interpolation scheme (R-006; spherical
      case or not: OPEN item if needed); NaN handling in comparisons (A4-2);
  (7) carried test rows from the Phase 2 audit: A1-1 (K10 M2 probe + fastmath static scan), A2-4 (K1, K2, K9 tests),
      A4-3 (user kernel sees 51 and 60; F5 build-once counter), A2-1 / A2-2 / A3-1 (state whether the code follows the
      existing rule (v1.26 F3, v1.7 L3, v1.26 R6) or the rule changes: OPEN item only if it changes);
  (8) tolerances.yaml P3 entries and gates.yaml P3 (G3.1, G3.2a, G3.2b, G3.3: kind, suite(s), tests prefixes, gpu,
      notes), new suite name(s), heavy flag; a gate map table and a BUILD split (proposed task list) at the end of the part;
  (9) oracle fixtures needed (what the oracle-keeper must produce: e.g. stock schema reference, KELP multi-step status
      counts, analytic-case runs) with build rules, as v1.28 did for Phase 2.
Files to read: orchestra/briefs/_common.md; ORCHESTRA.md section 7 (Phase 3, Phase 5 G5.3); orchestra/reports/PHASE-P2.md
("Issues carried forward"), PHASE-P2b.md; orchestra/reports/P2-AUDIT.md (issues listed above); orchestra/DECISIONS.md
D-048..D-070, OPEN-30, OPEN-31; orchestra/RISKS.md R-001, R-006, R-007; MERGE_SPEC.md header/change log, v1.12-v1.19,
v1.24-v1.31 (grep headings; read the rows named above); gates.yaml header + P2; tolerances.yaml header + P2;
src/parcels/kelp/run/interfaces.py, src/parcels/gpu/step/interfaces.py; parcels/_core/particlefile.py and
particleset.py (fork, src/; stock under E/ = .pixi/envs/oracle/lib/python3.13/site-packages); E/kelp/tracking.py (KELP
output, restart if any; grep), E/kelp/core/particles.py; ~/data/golden/p0/parcels/PROVENANCE.json; bench/README.md
(fork fixed cost, memory) for B-row context only.
Files you may write: orchestra/contracts/{MERGE_SPEC.md,gates.yaml,tolerances.yaml}; src/**/interfaces.py (stubs only);
orchestra/DECISIONS.md (D-071 / D-072 pending, D-054 clarifications).
Tests that must pass: none run by you (no Bash); YAML must stay parseable (keep the existing style); stub modules must
import (pure Python, no new dependencies; the conductor checks).
Out of scope: implementation, tests, fixtures, GPU (Phase 4), streaming (Phase 5), biology (Phase 6).
Report: final message (the conductor saves it as orchestra/reports/P3-T1a-architect.md / P3-T1b-architect.md): rows
written with line numbers, OPEN items with options and recommendation, D-054 clarifications, what part B must do
(part A only), and the BUILD split (part B).
