# P1-T1b Contract v1 part B (seam rows, plan items 3/4/6) — architect (opus, high), main checkout   [D-026]
Follows P1-T1a (part A: Phase 1 rows, gates/tolerances P1, stubs, fixtures). Read part A's output; do not redo it.

TURN PLAN (hard; you have 40 turns): turns 1-14 read ONLY the files below. By turn 16 add the skeleton (MERGE_SPEC
"Contract v1 (seam rows)" subsection headings marked draft; tolerances.yaml P2 G2.1 key). Then fill one subsection per
edit. Leave the last 3 turns for your report; if anything remains, stop at a consistent state and list it.

Goal: complete contract v1 with the remaining ORCHESTRA.md section 6 rows and plan items 3, 4, 6:
(a) MERGE_SPEC.md part "Contract v1 (seam rows)": 7 status codes (one table: Parcels StatusCode <-> KELP ParticleStatus
    {ALIVE 1, BEACHED 2, OUTSIDE 3, NOT_RELEASED 4} + FailureReason {NONE 0, INTERPOLATION_FAILED 1, OUT_OF_BOUNDS 2,
    SURFACE_HIT 3, BOTTOM_HIT 4 (3, 4 reserved)}; include the exact-grid-edge case of R-007 and the G2.2 edge cases
    out of box / land / bottom / surface); 8 particle storage (device SoA layout, slot states, dtypes); 9 particle
    identity (stable id independent of slot; Parcels particle_id cf_role trajectory_id); 10 RNG (KELP keyed SplitMix64
    unchanged, keyed on (seed, particle id, step, component), not slot); 11 time (clock owner; float seconds <-> record
    index + fraction; I6-1: KELP golden has no t = 0 record, 60 records 4..240 h vs Parcels 61, so G2.1 matches by time);
    12 GPU math mode (fastmath, FMA contraction — numba-cuda contracts by default —, transcendental functions, and whether
    G4.1/G4.2 expect bit-identical or tolerance agreement): decide or list options "to be decided before Phase 4 tests
    are frozen", explicitly; KELP CPU code has fastmath off everywhere; 13 package identity; 14 memory budget (2.0 M
    peak particles + margin, ring depth for G4.4).
(b) Plan items (ORCHESTRA.md section 6): 3 Phase 5 done-criterion (223-day season vs 30-day looped G5.4/G5.5);
    4 Ichthyop runs deferred to Phase 6; 6 G2.1 "to float rounding" -> concrete metrics in tolerances.yaml P2 G2.1:
    per-step agreement and day-10 metric (median, p95, max of horizontal and vertical separation; main set of D-020/
    D-021; edge_surface and edge_bottom sets gated or report-only, with reasons). Context numbers (KELP vs stock Parcels,
    a different W, not fork vs KELP): day 10 main 52 m / 0.54 km, edge_surface 73 m / 0.20 km, edge_bottom 2.1 km /
    12.6 km (median / p95). Plan item 1: "about 1 m after 10 days" (resolved in the plan) becomes the metric.
    Each item a DECISIONS.md entry (next free number after part A), "Approved by: pending (human)".
(b2) Hand-over from part A (report "Left for part B"): status codes must cover the dry ring (MERGE_SPEC v1.1 H5) and
    open raster edges (H6); storage holds z in metres, not s (OPEN-8, D-032 pending); the GPU math mode decides whether
    w_from_continuity (reverse cumsum, division) and surface_fix (FMA-contractible product) are bit-identical on CPU and
    GPU; tracer placement for Phase 2 (v1.2 note 1: nemo_to_sgrid leaves T, S, W on node dims): state it or make it OPEN.
    Part A used OPEN-1..OPEN-11 and D-027..D-032: continue at OPEN-12 and D-033.
(c) gates.yaml P2: only if needed for G2.1/G2.2 tolerances to be referenced; otherwise leave P2 gates for the Phase 2
    contract step and say so.
OPEN-n items with a recommended option for anything not settled by the sources; never decide silently. Change-log line
in every edited file.

Files to read (only these):
1. orchestra/briefs/_common.md (E = KELP site-packages path); ORCHESTRA.md lines 160-268 (sections 6, 7 Phases 1-5)
2. orchestra/contracts/MERGE_SPEC.md (contract v1 part A and section 8); tolerances.yaml P1 part; gates.yaml header
3. part A report: orchestra/reports/P1-T1a-architect.md
4. E/kelp/core/particles.py lines 18-60 and 153-200; E/kelp/numerics/nemo_cgrid.py lines 401-495 (step, OUTSIDE,
   FailureReason); E/kelp/numerics/diffusion.py lines 150-260 (RNG); E/kelp/tracking.py lines 2661-2720 (time bracket)
5. src/parcels/_core/statuscodes.py (all); src/parcels/_core/particle.py lines 123-200; src/parcels/_core/particleset.py
   lines 120-230
6. orchestra/DECISIONS.md D-018..D-022; orchestra/RISKS.md R-006, R-007; orchestra/reports/PHASE-P0.md "Numbers"
Files you may write: orchestra/contracts/{MERGE_SPEC.md,tolerances.yaml,gates.yaml}; orchestra/DECISIONS.md (new
entries). No interfaces.py changes (Phase 2+ stubs come with the Phase 2 contract step) unless part A left a gap.
Tests that must pass: none (no Bash); keep YAML valid. Attempt budget: one session. Dependencies: P1-T1a saved.
Out of scope: Phase 1 rows (part A); writing tests, golden or code; Phase 0 gates/tolerances.
Report path: final message -> orchestra/reports/P1-T1b-architect.md (conductor saves): OPEN items first (with
recommendations), then files/sections changed, proposed decisions, and anything left.
