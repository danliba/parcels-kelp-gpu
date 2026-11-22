# P2-T1a Contract v1 amendments from D-048 — architect (opus, high, maxTurns 120), main checkout
Part A of the Phase 2 contract step (D-049). Part B (P2-T1b, Phase 2 rows) follows and reads your output. Both drafts go
to the human together at checkpoint 1. Everything you write is DRAFT, "pending human (checkpoint 1, Phase 2)".

TURN DISCIPLINE: read only the files listed; edit one item at a time; keep the last 4 turns for the report.

Goal: write into the contract what the human decided at the Phase 1 gate (orchestra/DECISIONS.md D-048) and close the
Phase 1 audit items assigned to the contract. Items:
1. Production W default (D-048 item 2): MERGE_SPEC v1.5 W8 (MERGE_SPEC.md:390) and the OPEN-3 row (:289): production
   default w_source = continuity, w_surface = fixw; tests and every KELP/oracle comparison keep continuity + residual.
   State what "a run config without the keys" now does (the default applies) and where Phase 2 tests must set the
   parity combination explicitly. Check v1.8 enum docstrings in src/parcels/gpu/interfaces.py (WSource :66,
   WSurface :73, w_at_seam :235) and gates.yaml G1.3 note (:199) for text that still says "human decides".
2. G1.5 consequence (D-048 item 3): the Peru crop is a regular Mercator mesh (orchestra/reports/P1-G1.5-mercator.md,
   m2 = 9.2e-5 against 1e-4). Add a contract rule: any analytic-index cell search keeps the general search as fallback
   or check (where in MERGE_SPEC is your call: the horizontal-grid section v1.1 or v1.21).
3. Audit I2-1 (orchestra/reports/P1-AUDIT.md, "Issues"): new tolerances entry (P1-style, but in a new key so P1 stays
   as gated; propose the key, e.g. P2 or P2a) that w_at_seam(..., WSurface.FIXW) equals surface_fix(...) bitwise at
   every point (all interfaces, wet and dry), for both w_sources; abs = rel = 0, metric max. With D-048 item 2 this is
   the production path. Name the proposed test file (suite wfield, prefix per gates.yaml:42-44) and the gate it joins.
4. Audit I6-1: packed forcing (integer dtype, scale_factor / add_offset) must be refused, not read unscaled. MERGE_SPEC
   v1.7 L-rows: which functions refuse (decode_land, face_velocities / readers in src/parcels/kelp/interfaces.py :179,
   :193, :209), exception type, message content; tolerance/test entry (exactness not needed: a refusal test).
5. Audit I6-2: w_from_continuity and surface_fix accept float32 silently and compute partly in float32 (v1.17 M3).
   Decide refuse vs widen; recommend one, mark OPEN-21 if it is a real choice, and give the docstring text for
   src/parcels/gpu/interfaces.py (:129, :154). No signature change unless the choice needs it.
6. Audit I2-2: the north-edge NaN exception of v1.7 L3 (MERGE_SPEC.md:441) applies to V[:, ny-1, :] only; U last row,
   first row and last column keep the refusal. State it so a test can pin it.
7. Text items: I1-1 stale L3 sentence (MERGE_SPEC.md:441, "does not record it yet") and stale "CONTRACT ISSUE"
   docstring note it names (only if in a file you may write; else list it); I8-2 gates.yaml G1.4 note: G1.4 depends on
   G1.1's decode_land, so the W task does not run fully in parallel with conversion.
Rules: no change to any existing abs, rel, metric, subset, horizon, test path or gate membership of P0/P1 (the Phase 1
gate is closed). New entries only, plus text. Change-log line "P2-T1a, reason D-048 / audit <id>" in every file you
edit. Real choices you cannot settle from the sources: OPEN-21, OPEN-22, ... with a recommended option. Propose new
DECISIONS entries as text in your report (the conductor writes DECISIONS.md this time; do not edit it).
Files to read (only these): orchestra/DECISIONS.md D-028 (:309-324), D-046 (:490-502), D-048 (:513-527);
orchestra/reports/P1-AUDIT.md (sections 2, 6 and "Issues", lines 55-103, 180-207, 265-293);
orchestra/reports/PHASE-P1.md (G1.3 / G1.5 / audit judgement); orchestra/contracts/MERGE_SPEC.md :1-60 (change log),
:280-300 (OPEN table), :370-460 (v1.5-v1.7), :714-734 (v1.17); tolerances.yaml :1-60 (header, comparison rule),
:540-620 (P1.G1.4); gates.yaml :1-48 (header), :160-227 (P1); src/parcels/gpu/interfaces.py (all);
src/parcels/kelp/interfaces.py :170-230.
Files you may write: orchestra/contracts/{MERGE_SPEC.md,tolerances.yaml,gates.yaml}; src/parcels/{kelp,gpu}/interfaces.py
(docstrings and new stubs only; do not touch _CONTRACT_NAMES of bound Phase 1 names without saying why).
Contract sections: MERGE_SPEC v1.1, v1.5 (W7, W8), v1.7 (L1-L4), v1.8, v1.17; tolerances P1.G1.4; gates P1.
Tests that must pass: none (no Bash); YAML must stay valid (keep the existing style); stubs must stay importable.
Attempt budget: one session. Dependencies: gate-P1 (af559d92), D-048.
Out of scope: Phase 2 rows (gates P2, fixtures, kernel/SoA/status/bracket stubs, G2.3) — that is P2-T1b.
Report: final message -> orchestra/reports/P2-T1a-architect.md (section 8 task-report template): every changed text,
new entry/key/stub with file:line, OPEN items with recommendation, proposed DECISIONS text, and the inputs the
test-engineer needs (new test files, functions, expected exceptions).
