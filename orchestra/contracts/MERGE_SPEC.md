# MERGE_SPEC — the contract between the Parcels fork and KELP

Status: contract v1, approved 2026-11-21 (D-042). Contract v0 (Phase 0) was written by the architect (P0-T0) under
D-001; contract v1 (Phase 1, parts A and B below) adds the full table of ORCHESTRA.md section 6. Every change is
marked with date and reason. Amendments of 2026-11-22 (P2-T1a, reason D-048 / Phase 1 audit) are contract v1,
approved 2026-11-22 (D-052); each is marked "P2-T1a" where it stands. The part "Contract v1 (Phase 2 rows)"
(v1.23-v1.31, P2-T1b, reason D-049) is contract v1, approved 2026-11-22 (D-052), with the human's two additions
folded in by P2-T1c; each change outside it is marked "P2-T1b" or "P2-T1c" where it stands. OPEN-29 (v1.23,
raised 2026-11-22 by P2-T1c, the mesh path of the unset-`PARCELS_KELP_CONFIG` case of v1.25 C1) is resolved by the
human (D-053); the amendment P2-T1d (reason D-053; pure clarifications under D-054 marked "clarification (D-054)")
writes it in, with the empty-variable rule, the R-007 edge point and the payload index semantics; each change is
marked "P2-T1d" where it stands. No item is open (status line changed 2026-11-22, P2-T1d, reason D-053).
The amendment P2-T1e (reason D-057, the human's F-E rules, and D-058, the natural S3 case; pure clarifications
under D-054 marked "clarification (D-054)") rewrites the v1.28 F-E design rules S5, the open-edge skip and the S3
candidate family; each change is marked "P2-T1e" where it stands (sentence added 2026-11-22, P2-T1e, reason D-057 /
D-058).
The part "Contract v1 (Phase 3 rows)" (part A v1.32-v1.37 by P3-T1a, D-071; part B v1.38-v1.44 by P3-T1b, D-072) is
contract v1, **approved 2026-11-22 (D-073)**: OPEN-32..OPEN-46 decided (a), D-073; the D-054 clarification of v1.26
F3 ratified, D-073; its pointers in earlier rows are marked "amended 2026-11-22, P3-T1a / P3-T1b, reason ...;
approved 2026-11-22 (D-073)" (status line changed 2026-11-22, P3-T1c, reason D-073).
The amendment P3-T1f (reason D-078: the human decided OPEN-47 as option (2) of the P3-T1e analysis in DECISIONS.md;
pure clarifications D-076 (2) and D-077, conductor, under D-054, marked "clarification (D-054)") writes that option
into v1.40 SC4, SC5 and v1.43 F-A, adds a dated note to v1.38 OPEN-44, and folds in the F-M self-checks (3), (4) and
the F-O pclass name. Each change is marked "2026-11-28, P3-T1f (reason D-078)" or "2026-11-28, P3-T1f, clarification
(D-054)" where it stands. Approved content: D-078 (human). No gated number, tolerance, metric, horizon, gate or SC4
expected outcome changed (sentence added 2026-11-28, P3-T1f, reason D-078).
The amendment P3-T1g (clarification (D-054), D-088; conductor approval under D-054, for the human's ratification)
restates v1.33 SL8 (3), marked "2026-11-28, P3-T1g, clarification (D-054)" where it stands (sentence added
2026-11-28, P3-T1g, reason D-088).
The amendment P3-T1h (clarification (D-054), D-090; conductor approval under D-054, for the human's ratification)
adds the T = 0 clause to v1.40 SC2 (1) and SC4 (1), marked "2026-11-28, P3-T1h, clarification (D-054)" where it
stands, and aligns the tolerances.yaml P3.G3.1 slot_stability quantity with SL8 (3) as restated (sentence added
2026-11-28, P3-T1h, reason D-090).
The amendment P3-T1i (contract version v1.45; reason D-091: the human decided OPEN-48 as options (c1) + (c2); an
approved contract change, D-048) replaces v1.41 AU1's "no `parallel=True`" by M5's rule with an allow-list of five
functions and adds a thread-count check (new section v1.45, tolerances.yaml P3a.G2.1a thread_count); each change is
marked "2026-11-28, P3-T1i (reason D-091)" where it stands (sentence added 2026-11-28, P3-T1i, reason D-091).

Change log
- 2026-11-20 contract v0 (Phase 0): section "Derived mesh for KELP (Phase 0)" created. Reason: D-001, D-002, D-003,
  D-004; decisions D-005..D-009.
- 2026-11-20 contract v0 (Phase 0) amendment (P0-T0 architect, re-run). Reason: the human approved OPEN-1..OPEN-9 as
  proposed and D-005..D-009, with D-005 amended for the east edge (option a). The conductor found 7 wet T cells in
  the last forcing column (0-based global x = 2604, ~70.08°W, ~21.2-21.6°S, Chilean coast), so rule 4 as first
  drafted would have refused. Changes: section 1 C8 and new C10; section 3 rule 4 and its test idea; section 4
  (mbathy carries the modification, new variable mbathy_raw, rule-4 attributes, raw zgr dtypes stated as float64);
  section 5 row 7 (dtype) and new row 9; section 6 PROVENANCE content; section 7 piece rule (derived mask);
  section 8 new subset rule4.
- 2026-11-20 contract v0 (Phase 0) amendment (P0-T0 architect, final pass). Reason: D-011 (east edge option a is
  permanent; the option (c) data request is dropped). Change: section 3 rule 4, last sentence only (the data-request
  wording replaced by the D-011 statement). The rule, R, the |R| == 7 test idea and all other text are unchanged.
- 2026-11-20 contract v0 (Phase 0) amendment (P0-T0 architect, r4). Reason: D-016 (deepest wet level mbathy = 49;
  approved 2026-11-20, human). Changes: section 4 new paragraph "Deepest wet level"; section 5 new row 10. The
  derivation of every variable and all other text are unchanged.
- 2026-11-21 contract v1 part A (Phase 1) DRAFT (P1-T1a architect). Reason: D-026; proposed D-027..D-032 (pending
  human). Changes: new part "Contract v1 (Phase 1 rows)" (v1.0-v1.10); section 4 "Deepest wet level": the count
  "1897" corrected to 1882 (audit I1-3, text only; no rule, value or test changed). The "Deferred to contract v1"
  table below is superseded for the rows covered by v1.1-v1.6.
- 2026-11-21 contract v1 part B (seam rows) DRAFT (P1-T1b architect). Reason: D-026; proposed D-033..D-041 (pending
  human). Changes: new part "Contract v1 (seam rows)" (v1.11-v1.21: OPEN-12..OPEN-20, status codes, storage,
  identity, RNG, time, GPU math mode, package identity, memory budget, plan items 1/3/4/6, tracer placement). Part A
  text unchanged. With part B the "Deferred to contract v1" table is superseded for every row except those v1.21
  leaves to the Phase 2 contract step.
- 2026-11-21 contract v1, approved 2026-11-21 (D-042) (P1-T1c architect). Reason: the human's approval at
  checkpoint 1 (D-042). Changes: every "DRAFT" / "draft, pending human (checkpoint 1)" / "proposed ... (pending
  human)" mark of parts A and B replaced by the approved status; OPEN tables v1.0 and v1.11 get a "Resolution"
  column (OPEN-16 resolved: the KELP golden stores lon, lat, z as float64); OPEN-4 (human): v1.5 W1, W5, W6 and the
  floor paragraph state that the fork's seam W is exactly 0 at the true floor H = zw[nlev−1] + e3b (partial bottom
  cell included) and that Fix_W as written is compared at wet points only, floor values reported; OPEN-14 (human):
  v1.17 is option (A) only, alternatives removed from the normative text (kept in the v1.11 table), revisit only in
  tuning (Phase 8); OPEN-10 (human): G1.3 uses the labelled salinity proxy (tolerances.yaml P1.G1.3); v1.20 items 1,
  3, 6 updated to match; in V3, K4, v1.12, v1.13 and v1.21 "recommended" became "approved" and the options not chosen
  are marked "not adopted"; v1.21 notes OPEN-16 resolved. No number, gate, suite or file prefix changed.
- 2026-11-21 contract v1 amendment (P1-T1d architect), reason D-045. The oracle-keeper (P1-T2, fixw/PROVENANCE.json)
  found that Fix_W cell 13 uses z = −depthw_ps (cell 7; cells 4-5: per column, per interface, cumsum of e3t_full on
  the raw mbathy, partial cell included), not the W file's 1-D depthw that v1.5 W6 expected. D-042 ("reproduce Fix_W
  as written") now names that z. Changes: v1.0 OPEN-4 resolution note; v1.3 V1 last-but-one sentence (the
  reproduction's z); v1.5 header, W6 (reproduction part and test idea) and the "Fix_W floor interface" paragraph (floor
  value exactly 0 by construction, NaN below the floor and on land, as written); v1.7 L4 (NaN in the golden); v1.8
  header and table (`fixw_reproduce` takes depthw_ps; new stub `fixw_depthw_ps`); v1.9 fixw listing and the
  paragraph after it (depthw_ps; NaN), new velocity-dtype note (w_vd f4 = KELP velocity_float32=True). The fork's
  seam W (W1, W5, W6 seam part) is unchanged. No number, gate, suite or file prefix changed.
- 2026-11-21 contract v1 amendment (P1-T1e architect), reason D-046 (P1-T3 "Contract issues"; item 1 pre-approved
  by the human 2026-11-21: "record the chosen module names in MERGE_SPEC"). Changes: v1.8 table gains the
  implementation module per interfaces file, new paragraph "Implementation modules and binding" (rule, __init__.py);
  v1.7 L1 and L3: the open north-edge faces V[:, ny−1, :] decode a raw NaN at k < face level to 0.0 and count it
  (no refusal there; every other L3 case unchanged), and the T/W wet-point refusal is exercised from Phase 2 (no
  Phase 1 interface has both the T/W values and the mesh); v1.1 H6 pointer to L3; v1.5 header and W2:
  w[:K] = (reverse cumsum over k of div) / area, one division after the sum; v1.6 header and new row P6: KELP's values of e3b,
  e3t, e3u, e3v and volume at land, frame and below-floor points. Interfaces docstrings and the binding block
  updated accordingly. No number, gate, suite, test path or file prefix changed.
- 2026-11-22 contract v1 amendment (P2-T1a architect; approved 2026-11-22, D-052), reason D-048 /
  audit I2-1, I2-2, I6-1, I6-2, I1-1, I8-2 (orchestra/reports/P1-AUDIT.md). Changes: v1.0 OPEN-3 resolution note
  (production default chosen, D-048 item 2); v1.5 header, W7, W8 (production default continuity + fixw; a run config
  without the keys gets the default; every KELP/oracle comparison sets continuity + residual explicitly), new rows W9
  (input dtypes of the seam-W functions: non-float64 refused, OPEN-21) and W11 (w_at_seam equals surface_fix / the
  input at every point, audit I2-1); v1.1 header and new row H8 (any analytic-index cell search keeps the general
  search as fallback or check, D-048 item 3, G1.5); v1.7 header, L3 (north-edge exception pinned to V[:, ny−1, :]
  only, audit I2-2; stale "does not record it yet" text replaced, audit I1-1) and new row L5 (packed or non-float
  forcing refused, audit I6-1); v1.8 header (docstrings amended, no signature changed); v1.17 M3 and M6 (dtype
  refusal; fixw on the production path); new section v1.22 (index of these amendments, OPEN-21, OPEN-22, the new
  tolerances key P2a and gates group P2a). No existing number, gate, suite, test path, subset, horizon or file prefix
  of P0/P1 changed; new entries only (tolerances.yaml P2a, gates.yaml P2a).
- 2026-11-22 contract v1 Phase 2 rows (P2-T1b architect; approved 2026-11-22, D-052), reason D-049
  (Phase 2 contract step, part B; everything v1.21 leaves to it). Changes: new part "Contract v1 (Phase 2 rows)"
  (v1.23 open items OPEN-23..OPEN-28; v1.24 KELP kernel name, plug-in, run-loop sequence and the CPU math mode of
  the step (K10: same cos implementation as KELP per call site); v1.25 run config and
  the W8 resolver; v1.26 forcing at the seam per record and the T/S/W reader of v1.7 L3 / L5; v1.27 Phase 2
  interfaces and binding (new packages parcels.kelp.run, parcels.gpu.step); v1.28 Phase 2 fixtures; v1.29 G2.3 diff
  test; v1.30 user kernels writing x, y, z (OPEN-13 (a) consequence); v1.31 tracer sampling deferred, R-006, gate
  map). v1.21 "Left for the Phase 2 contract step": pointer sentence added. v1.22: OPEN-22 settled as (a) in this
  draft. No existing P0/P1 number, gate, suite, test path, subset, horizon or file prefix changed; no existing P2 or
  P4 number changed (one P2 inconsistency raised as OPEN-27 instead).
- 2026-11-22 contract v1, approved 2026-11-22 (D-052) (P2-T1c architect), reason D-052 (the human approved D-050
  and D-051 at checkpoint 1 with the recommended answers, OPEN-21..OPEN-28 all (a), plus two additions). Changes:
  status line and every "DRAFT, pending human (checkpoint 1, Phase 2)" mark of P2-T1a / P2-T1b -> "contract v1,
  approved 2026-11-22 (D-052)"; "proposed" / "recommended" wording on OPEN-21..OPEN-28 -> approved (v1.5 W9, v1.21
  pointer, v1.22 note, v1.23 intro, v1.28 F-E S10, v1.31); OPEN tables v1.22 and v1.23 get a "Resolution (human,
  2026-11-22, D-052)" column. Addition (1), OPEN-24: v1.25 C1 states the three cases of `PARCELS_KELP_CONFIG`
  (unset -> documented defaults, no config file and no error; set to a missing / unreadable / invalid file ->
  ValueError naming the variable, the path and the case; set but empty -> ValueError), C3 lists the documented
  defaults in one table, C6 and K3 (1) name the unset case, v1.29 D4 notes that the G2.3 run keeps its scratch
  TOML. The mesh path has no default and no source when no file is read, so the unset case cannot run as worded
  without a new decision: raised as **OPEN-29** (v1.23), pending human; no signature changed. Addition (2),
  OPEN-26: v1.31 gets the tracer-room note TR1-TR5 (what the step and kernel interfaces and the Phase 4 GPU design
  must keep possible so T can be sampled at the particle without redesign; carried into the Phase 4 contract step,
  reviewed at the Phase 4 audit; not a gate), with pointers in v1.17 (M5), v1.24 (K4, K5) and v1.26 (F5). No
  number, metric, subset, horizon, test path, gate membership, suite, signature or `_CONTRACT_NAMES` list changed.
- 2026-11-22 contract v1 amendment (P2-T1d architect), reason D-053 (the human's answers: OPEN-29, empty
  variable, R-007 point, idx_vel) and D-054 (standing rule: pure clarifications, each marked "clarification
  (D-054)"). Changes: (1) OPEN-29 resolved: v1.23 OPEN-29 row "Resolution" column; v1.24 K3 (1)-(2); v1.25 header,
  C1, C3, C4, C6 (the mesh source of the unset case: (a) inferred from the `encoding["source"]` of the fieldset's
  node lon / lat, accepted only if K3's bitwise node check passes, else (b) the new environment variable
  `PARCELS_KELP_MESH` (unbound constant `MESH_ENV`), else (c) ValueError naming both variables; the mesh source is
  recorded in the C6 INFO line as `mesh_source=`); v1.27 header and "Not bound" list (constant only); v1.29 header,
  D3 (one clause), D4 (the G2.3 run now uses case (a): both variables unset); v1.23 intro and the Phase 2 rows
  status line. (2) The empty-string rule (C1 (iii)) approved, and the same rule for
  `PARCELS_KELP_MESH`. (3) R-007: v1.12 S9 and the new paragraph "R-007 edge point" after the v1.12 rules (x =
  glamf[:, 256] = −79.70833587646484, latitude by a stated rule, depth 300 m; the P0-T6 latitude and depth were
  never recorded); v1.28 F-S probes, F-E S9. (4) v1.16 new paragraph "Payload indices and the step velocity"
  (idx_vel = idx_a, idx_vel_next = idx_b forward / idx_a backward, as KELP's `_build_vel_payload`); v1.24 K5 (2),
  v1.26 header, F4, F5, v1.28 header, listing, F-P, F-E, F-B. (5) v1.28: fixture mesh setup `set_exact_nearest(mesh, True)` and
  `apply_grid_hash_cell_rule(mesh, "occupancy")` as the p0 golden run (clarification (D-054)). Clarifications
  (D-054) beyond the brief: the step's `vel` for an interpolated bracket is KELP's time blend of the records idx_a
  and idx_b (`LazyLerpField`), not the record idx_vel alone (v1.16 paragraph, K5 (2), F5). No number, tolerance,
  metric, subset, horizon, test path, gate membership, suite, signature or `_CONTRACT_NAMES` list changed.
- 2026-11-22 contract v1 amendment (P2-T1e architect), reason D-057 / D-058 (the human's F-E rules after the
  P2-T2 rerun found S5 infeasible as written, no N-edge outflow at 10 m and no S3 in the first candidates; the
  conductor's acceptance of the natural S3 case found by P2-T2c). Changes: (1) v1.28 header and F-E row, "KELP calls
  and rules" and "Self-checks" cells: (a) S5 (D-057 (1)): start depths 0.25, 0.5, 0.9 × |w[0]|·dt in the N = 5
  columns with the strongest upward w[0], excluding every column next to the rule-4 land (i ≥ nx − 2 and within one
  row of a rule-4 column of R; the test-crop artefact column (111, 371) is among them), labelled by KELP's outcome
  (S5 iff z == 0.0 after step 3); (b) S2 / S3 / S8 (D-057 (2)): an open edge with no outflow at a design depth is
  skipped at that depth, recorded in `info["skipped_edges"]`; (c) S3 (D-058): the open-edge distance sweep of
  P2-T2c (0.80-1.20 × dt·|normal velocity| in 0.01 steps, 5 along-edge positions per edge element, every wet level
  at mid-depth), labelled by KELP's outcome, a bounded kept subset, margins recorded; R-009 and the D-057 (3)
  fallback noted. (2) v1.12 header and the S5 and S8 test-idea cells (S5: "particle within one step of the surface
  with upward w"; S8: the skip). (3) Clarifications (D-054), from the P2-T2b oracle-keeper observations: v1.12
  "R-007 edge point" (the paragraph v1.28 F-S / F-E use) said "the float32 glamf"; the derived mesh stores glamf
  float64, the value is exact; v1.16 paragraph "Payload indices and the step velocity": on a backward start exactly
  on a snapshot the step velocity is record idx_b although idx_vel == idx_vel_next == idx_a, so the fork derives
  alpha and idx_b from its own bracket (T2). No number, tolerance, metric, horizon, test path, gate membership,
  suite, signature or `_CONTRACT_NAMES` list changed; the case-count rule ">= 1 per row" (and >= 1 S2 per open
  edge, >= 1 S3 overall) is unchanged.
- 2026-11-22 contract v1 Phase 3 rows, part A, approved 2026-11-22 (D-073) (P3-T1a architect),
  reason ORCHESTRA G3.1 / G3.3, D-066 (3)-(5), D-069; D-071 (approved, D-073). Changes: new part "Contract v1
  (Phase 3 rows)": v1.32 OPEN-32..OPEN-39 (release queue, capacity, lifetime, scope of G3.1, checkpoint API, checkpoint
  format, config on resume, Repeat / StopExecution); v1.33 slots and releases SL1-SL12 (G3.1); v1.34 checkpoint and
  restart CK1-CK13 (G3.3); v1.35 the decided rules R30 (OPEN-30: step grid at setup) and R31 (OPEN-31: non-finite
  starts -> that particle OUTSIDE / INTERPOLATION_FAILED, the step does not raise); v1.36 the new stub file
  src/parcels/kelp/io/interfaces.py (11 names, implementation module parcels.kelp.io._io) and the R31 docstring of
  `kelp_rk4_step`; v1.37 memory policy MP1-MP6 (heavy suites exclusive) and the check.py evidence task E1-E6 (A6-1,
  A6-3, A9-1); the marker "Part B: to do". Dated pointers (no rule of theirs removed): v1.12 S2, S12; v1.13 slot
  transitions; v1.14 after the table; v1.16 T4; v1.24 K3 (5a), K3 (8), K5 (0), K5 (3); v1.30 U4. gates.yaml: header
  change-log line, memory-policy and evidence-task note, new top-level key `suites` (heavy flags). No existing number,
  tolerance, metric, subset, horizon, gate, suite, test path, signature, `_CONTRACT_NAMES` list or expected test
  outcome changed; tolerances.yaml unchanged (the P3 proposals of v1.33 / v1.34 are written there by part B).
  Completed 2026-11-22 by the resumed P3-T1a session (reason: the first session stopped at a usage limit; gaps found
  by the conductor): each dated pointer now reads "amended 2026-11-22, P3-T1a, reason ..." and the section headers of
  v1.12, v1.13, v1.14, v1.16, v1.24 and v1.30 list it; the R31 docstring of `kelp_rk4_step` written in
  src/parcels/gpu/step/interfaces.py (docstring and change log only); DECISIONS D-071 (pending) written; the marker
  "Part B: to do" lists what part A deferred. No rule text of part A changed.
- 2026-11-22 contract v1 Phase 3 rows, part B, approved 2026-11-22 (D-073) (P3-T1b architect),
  reason ORCHESTRA G3.2a / G3.2b, PHASE-P2.md carried items 2 and 4 (audit A1-1, A2-1, A2-2, A2-4, A3-1, A4-1..A4-3,
  A5-1, A7-1), RISKS R-006, the part-A marker; D-072 (approved, D-073). Changes: the marker replaced by v1.38
  OPEN-40..OPEN-46 (output format Parquet vs zarr, how the KELP codes enter the file, rows of unreleased particles,
  the KELP reference of G3.2b, the analytic interior case, gate group of the audit tests, the record-build counter);
  v1.39 output O1-O14 (G3.2a; O14 amends v1.14 I4); v1.40 status counts SC1-SC7 (G3.2b; SC6 = NaN rule of A4-2, SC7
  = the R31 tests); v1.41 audit rows AU1-AU8 (one D-054 clarification of v1.26 F3, AU6); v1.42 four output names in
  src/parcels/kelp/io/interfaces.py (`_CONTRACT_NAMES` 11 -> 15) plus constants; v1.43 fixtures F-M, F-A, F-O; v1.44
  test map, gate map, suites runloop and output (heavy) and the BUILD split; the marker text kept as a record at the
  end of v1.44. Dated pointers (no rule of theirs removed): v1.12 dtypes bullet, v1.14 I4, v1.18 PK4, v1.24 K7, v1.25
  C6, v1.26 F3 (clarification, D-054) and F5. gates.yaml: groups P3 (incl. G3.2c, kind R, the reported numbers of
  G3.2b) and P3a, suites runloop / output (heavy true),
  change-log line. tolerances.yaml: groups P3 and P3a (part A's proposals transcribed unchanged, plus step_grid,
  nonfinite_start and the part-B entries), change-log line. No existing number, tolerance, metric, subset, horizon,
  gate, suite flag, test path, signature or expected test outcome changed; no part-A rule changed.
- 2026-11-22 contract v1 Phase 3 rows, approved 2026-11-22 (D-073) (P3-T1c architect), reason D-073: every Phase 3 "DRAFT ... pending human (checkpoint 1, Phase 3)" mark -> "approved 2026-11-22 (D-073)", OPEN-32..OPEN-46 status -> "decided (a), D-073", v1.26 F3 clarification "ratified, D-073", status line; no rule text, number, tolerance, gate, test path or signature changed.
- 2026-11-28 contract v1 amendment (P3-T1f architect), reason D-078 (the human approved OPEN-47 option (2) of the
  P3-T1e analysis: the F-A closed form vs KELP's metric) and D-076 (2), D-077 (conductor clarifications under D-054,
  text only). Changes: (1) v1.40 header (reason, sources); SC5: the closed form carries KELP's metric factor
  fac = (ra·DEG2RAD)/M with ra = 6371229.0 m, float64, in a fixed evaluation order, plus one sentence on its source
  (KELP divides the face flux u·e2u·e3u by its own edge length M·Δφ) and λ_M(t) (fac = 1) as stock Parcels' scheme;
  the z0 sentence for the K = 6 layout (z0 values unchanged); the self-check cell names fac. (2) SC4: the stock run
  uses pclass `parcels._core.particle.get_default_particle(np.float64)`; the reported items are stock (float64) vs
  λ_M, fork vs stock (KELP's metric factor, about 61 m max expected) and KELP vs SC5; gated parts (1) and (2) unchanged
  word for word. (3) v1.43 header, fixture tree (closed_form.npz adds lon_m and fac; stock_traj.parquet holds
  double x, y, z; kelp_multistep codes.npz NaN rule, D-077) and row F-A: K = 6, e3t_1d = 10 m, mbathy = 5, level 5 land
  everywhere (NEMO jpk layout), e3t_0 = (10, 10, 10, 10, 6, 10), "the fill value" at level 5 stated as the real
  files' land encoding (vozocrtx float32 NaN as v1.7 L1; vovecrtz float32 9.96921e36 = NC_FILL_FLOAT with that
  `_FillValue` attribute, as v1.7 L2; vomecrty, votemper, vosaline unchanged), depthw 0..50 m, deptht 5..55 m,
  float64 stock pclass; self-checks (1) with fac, (3) "level 5 is land", new (6) stock vs lon_m (h max ≤ 1e-5 m,
  v max ≤ 1e-6 m; test data, D-010). (4) Row F-M self-checks (3) and (4) as D-077 (clarification (D-054)); row F-O
  pclass name as D-076 (2) (clarification (D-054)). (5) v1.38 OPEN-44 "Resolution": dated note "SC5 / F-A amended by
  D-078 (OPEN-47 option (2))" with RISKS R-010, R-011. tolerances.yaml: P3.G3.2b analytic_interior quantity
  (reported items, closed_form.npz arrays, RISKS R-010) and reason (one fac sentence in h; the stock sentence
  replaced by the float32-storage explanation, P3-T1e F3); P3.G3.2c quantity and reason; header and change-log lines. gates.yaml: G3.2c note (reference text
  only) and change-log line. No number, threshold, abs, rel, metric, horizon, subset, gate, kind, suite, suite flag,
  gpu flag, report path, test path, signature, `_CONTRACT_NAMES` list or SC4 expected outcome changed.
- 2026-11-28 contract v1 clarification (P3-T1g architect), clarification (D-054), D-088 (P3-T4a Q1, D-086). Changes:
  v1.33 SL8 (3) restated: the old text ("a freed slot's next particle has an id larger than every id assigned before
  (SL6), so no slot ever holds an earlier id again") cannot hold under SL2's (release_step, particle_id) queue order
  in SL8's own scenario (the added ids 600-649, release day 4, are written before the day-5 ids 500-599); the new text
  states what follows from v1.14 I1, SL1, SL2, SL4 and SL6 (1): no id is held by two slots at once, and once an id's
  slot is freed no slot ever holds that id again. One dated sentence in the v1.33 header and the status lines. No
  number, tolerance, metric, horizon, gate, suite, test path, signature or expected test outcome changed.
- 2026-11-28 contract v1 clarification (P3-T1h architect), clarification (D-054), D-090 (P3-T4b contract issues 1-2,
  D-088 follow-up, D-089). Changes: (1) v1.40 SC2 (1): the pair at T = 0 is (NOT_RELEASED 4, NONE 0) for every case
  (SC1's T = 0 rule, v1.39 O3), F-E at index T / 1200 for T > 0; (2) its counts follow (1); SC4 (1): at T = 0 the
  fork's count of (NOT_RELEASED 4, NONE 0) == the stock row count == 60 and of (ALIVE 1, NONE 0) == 0, at T > 0 as
  before. Both earlier wordings could not hold at T = 0 together with O3 (the initial write precedes step 0's
  activation) and SC1; SC3 already said "T = 0 by SC1". One dated sentence in the v1.40 header and the status lines.
  tolerances.yaml: P3.G3.1 slot_stability quantity quotes SL8 (3) as restated by D-088 (it still quoted the old
  wording); P3.G3.2b edge_counts_execute and analytic_interior quantities get the same T = 0 clause; header and
  change-log lines. No number, threshold, abs, rel, metric, horizon, subset, gate, suite, test path, signature or
  attainable expected test outcome changed; v1.41 AU1 is not changed (OPEN-48, DECISIONS.md, for the human).
  (Pointer updated 2026-11-28, P3-T1i, reason D-091: OPEN-48 is decided, (c1) + (c2); AU1 is amended by the next
  entry, contract version v1.45.)
- 2026-11-28 contract v1 amendment, version v1.45 (P3-T1i architect), reason D-091 (the human decided OPEN-48 as
  options (c1) + (c2); an approved contract change, D-048). Changes: (1) v1.41 AU1 (all four cells; dated pointers in "Audit item", "Rule", "Code vs rule"): "no
  `parallel=True` (M5)" replaced by M5's rule with an allow-list (c1): `parallel=True` only on the five functions
  of v1.45 PA1 (_cgrid.py `_loop_interp_nemo_cgrid`; _search.py `_gh_sample_stats`, `_node_xyz_fill`,
  `_grid_hash_nearest_batch`, `_loop_find_containing_elements`); in each the scan reports (i) an accumulator across
  prange iterations, (ii) a NumPy reduction or scan call in the body, (iii) an atomic; any `parallel=True` outside
  the list is reported; self-test plants an accumulator in a scratch copy of a listed function and `parallel=True`
  on an unlisted function; new item (3), the thread-count check (c2): P2.G2.1 per_step on F-P start_h000 bitwise
  equal at NUMBA_NUM_THREADS = 1 and at the default thread count, in two separate processes. Test file unchanged:
  kelpstep/test_g21a_math_mode.py (already listed in gates.yaml P3a G2.1a, so gates.yaml is unchanged). (2) New
  section v1.45 (PA1-PA4 allow-list and scan, TC1-TC4 thread-count check). (3) v1.41 header, v1.37-v1.44 "GPU math
  mode" sentence, v1.44 gate map row P3a G2.1a: dated pointers. tolerances.yaml: P3a.G2.1a cpu_math_mode quantity
  text (abs 0, rel 0, metric exact, horizon static unchanged); new quantity P3a.G2.1a thread_count (abs 0, rel 0,
  metric exact, horizon one step); header and change-log lines. No other number, threshold, abs, rel, metric,
  horizon, subset, gate, kind, suite, suite flag, gpu flag, test path, signature or expected outcome changed; M1-M8
  unchanged (M5's text is what AU1 now tests).
- 2026-11-29 contract v1 amendment (P4-T0 architect; approved 2026-11-29, D-097), reason D-097 (the human's decision
  after P3-AUDIT A9-1: P3-V peaks data 1673 MB, conversion 3577 MB, wfield 4740 MB, above the 1500 MB non-heavy limit
  of v1.37 MP1-MP4). Changes: v1.37 MP1 "Heavy now" / "Not heavy" lists (data, conversion and wfield move to heavy;
  dated in the cell). gates.yaml: `suites` data, conversion and wfield `heavy: true` (were false), header and
  change-log lines; G2.1a note gains one sentence naming the v1.45 thread_count quantity (text only, reason D-092,
  P3-AUDIT A6-3). None of the three suites starts check.py from a test, so MP3 holds. No number, threshold (the
  1500 MB limit stays), tolerance, abs, rel, metric, horizon, subset, gate, kind, test prefix, gpu flag, report path,
  other suite flag, test path, signature or expected outcome changed.

## Deferred to contract v1 (stated so nobody assumes them)

contract v0 (Phase 0), 2026-11-20, reason: P0-T0 brief "out of scope: Phases 1+".

| Item (ORCHESTRA.md section 6) | Status in v0 | Why Phase 0 does not need it |
|---|---|---|
| Horizontal grid mapping, velocity location, vertical `s`, units, W, partial cells on the Parcels side, status codes, storage, identity, RNG, time owner, package identity, memory budget | v1 | Phase 0 runs stock Parcels and KELP unchanged on the derived data; no seam exists yet |
| GPU math mode (fastmath, FMA contraction, transcendental functions, bit-identical vs tolerance at G4.1/G4.2) | v1, must be decided before Phase 4 tests are frozen | No Phase 0 gate runs GPU numerics; G0.6 uses the GPU lock only |
| Plan inconsistencies 1-6 | v1 (each a DECISIONS entry) | Item 4: G0.2 holds no Ichthyop golden runs, consistent with ORCHESTRA's deferral to Phase 6. The others concern Phases 1-5 |

## Derived mesh for KELP (Phase 0)

contract v0 (Phase 0), 2026-11-20, reason: D-001, D-003 (adapter is tools/make_kelp_mesh.py, run by the data-clerk).

### 1. Conventions

| # | Convention | Statement (sign, units) | Cell-level test idea |
|---|---|---|---|
| C1 | Global ORCA indices | Global indices are 1-based (Fortran) in the files: the raw forcing `x`/`y` coordinate values (y = 1118..1554, x = 2126..2605) and every derived file's `x`/`y` coordinates and `orca_*_1based` attributes. In code, arrays are 0-based: g0 = g1 − 1. The raw forcing box starts at 0-based (y, x) = (1117, 2125). | For 5 random crop cells, raw hgr glamt at 0-based (ys + jc, xs + ic) equals the crop's glamt[jc, ic], and the crop's x[ic] == xs + ic + 1. |
| C2 | Crop is positional | KELP uses no coordinate values: mesh and forcing must have the same (ny, nx), and cell (jc, ic) is the same physical cell in every derived file. Crop-local (jc, ic) ↔ global 0-based (ys + jc, xs + ic) ↔ raw-forcing local (ys + jc − 1117, xs + ic − 2125). | x and y coordinate arrays are identical in mesh and all forcing crops; glamt of the mesh equals nav_lon of the grid_T crop at 4 corner cells within float32 rounding of nav_lon. |
| C3 | Staggering | NEMO and KELP use the same staggering: in each crop T(j,i) is the cell centre, U(j,i) its east face, V(j,i) its north face, F(j,i) its north-east corner. One identical slice is used for T, U, V and F. | glamu[j,i] lies strictly between glamt[j,i] and glamt[j,i+1]; gphiv[j,i] between gphit[j,i] and gphit[j+1,i]; F(j,i) is NE of T(j,i). |
| C4 | Elements and frame | KELP makes an element of T(j,i) only for j ≥ 1 and i ≥ 1 (corners F(j−1,i−1), F(j−1,i), F(j,i), F(j,i−1)). Crop row 0 and column 0 are a frame: their F points are the SW corners and their U/V values the west/south faces of the first element row/column. The frame is never a release region. | KELP `_nemo_cgrid_elem_ji` has no j = 0 or i = 0 entry. A wet element at (1, 1) has 4 finite corners and finite west/south face values where wet. |
| C5 | Vertical levels | k is 0-based (0 = surface, 49 = deepest of K = 50). `mbathy` = `bottom_level` = number of wet levels (1-based index of the bottom wet level; 0 = land). Wet ⇔ k < mbathy. The bottom wet cell is k = mbathy − 1. | For a column with mbathy = m: tmask[m−1] = 1, tmask[m] = 0 (if m < 50), e3t_0[m−1] == e3t_ps. |
| C6 | Depth sign and units | Depths, thicknesses and interfaces are in metres, positive down, relative to the rest surface (η = 0). zw = r_[0, cumsum(e3t_1d)] (KELP, reader.py:421), not gdepw_1d. Horizontal scale factors are in metres; glam/gphi are degrees east/north. | zw[0] == 0, zw increasing; the column depth of a known coastal column equals the sum of its e3t_0. |
| C7 | Velocity and tracer units and signs | The crops are copied unchanged: vozocrtx, vomecrty in m/s, positive towards increasing i / j (grid-relative; the grid is aligned with E/N in this region). vovecrtz in m/s, positive up (NEMO), not read by KELP (it computes its own W, positive down). votemper in °C, vosaline in PSU. float32, land = NaN. | The crop value equals the raw value at one cell per variable, including sign; NaN on a land face. |
| C8 | Land | Forcing land is NaN in the files. KELP turns NaN into 0 (_layout.py:211), zeroes u/v on faces the derived mask calls land (reader.py:202-206) and sets temp/salt to NaN at land T points (reader.py:767-772). The mesh mask comes from the derived mbathy only (raw mbathy with rule 4 of section 3 applied; amended 2026-11-20, D-005). Forcing NaN pattern = tmask / umask / vmask from the raw mbathy; it differs from the derived masks exactly on the rule-4 points (tolerances G0.5 mask_consistency). | A face between a wet and a land cell is NaN in grid_U, and umask = 0 there. |
| C9 | Time | Records are daily means stamped 12:00 UTC (time_counter copied unchanged). The run clock starts at record 0 = 2013-10-01T12:00:00. There is no extrapolation beyond the first or last record. | Crop time_counter[0] decodes to 2013-10-01T12:00, W10 time_counter[10] to 2013-10-11T12:00. |
| C10 | Crop-edge land (added 2026-11-20, D-005 amended) | Every T cell of the crop's last column (0-based global x = 2604, ~70.08°W) is land in the derived mesh at all levels (mbathy = 0), so the east raster edge, which KELP treats as open, is a closed wall. Raw wet cells there (7, ~21.2-21.6°S) keep their raw mbathy in `mbathy_raw`; the forcing keeps its raw finite values there. Units: mbathy and mbathy_raw are level counts (int16). | At one rule-4 cell: mesh mbathy == 0, mbathy_raw == raw zgr mbathy > 0, tmask[:, j, −1] == 0, raw grid_T votemper[0] finite, KELP temp NaN and KELP u on its west face 0.0. |

### 2. Time windows (D-002, amended; D-008 for M31)

| Window | Records | Times (12:00 stamps) | Run length | Used by |
|---|---|---|---|---|
| W10 | 0-10 (11 records) | 2013-10-01 12:00 .. 2013-10-11 12:00 | 10 days = 864000 s | golden runs (G0.2), tests, benchmark case 1 (G0.3), accuracy after 10 days |
| M31 | 0-30 (31 records) | 2013-10-01 12:00 .. 2013-10-31 12:00 | at most 30 days = 2592000 s (no record after 10-31 12:00) | benchmark case 2, Phase 5 |
| F1 | 0 only | 2013-10-01 12:00, held constant | any | only tests that need a frozen field on purpose. Taken from W10 record 0; there is no separate file. |
| PIECE | 0-2 (3 records) | 2013-10-01 12:00 .. 2013-10-03 12:00 | at most 2 days | G0.1 test piece only |

### 3. Peru box crop rule (D-005, amended 2026-11-20)

Target: T cells between 30°S and 0°, from 100°W east to the coast, inside the raw forcing box
(0-based global y 1117..1553, x 2125..2604). The crop is one rectangular slice in global 0-based indices,
rows ys..ye and columns xs..xe inclusive. The same slice is used for T, U, V and F and for the mesh and every forcing
file. The crop tool computes the slice from the raw hgr. This region is Mercator-regular, but the rule does not rely
on that: row and column tests use the min/max over the slice.

1. South: ys = 1117 (first forcing row) is the frame row. The first element row is 1118 (about 29.88°S). The
   forcing does not reach 30°S with a frame row, so the target's south edge is the second forcing row and there is no
   southern margin (approved 2026-11-20, human). The south edge is an open boundary: particles crossing it leave the
   domain.
2. North: j0 = the largest row with max over the slice's columns of gphit ≤ 0.0. Then ye = j0 + 12 (12-cell
   margin, about 1° at 1/12°; approved 2026-11-20, human). ye must be ≤ 1553. The north edge is an open boundary.
3. West: i0 = the smallest column with min over the slice's rows of glamt ≥ −100.0. The first element column is
   i0 − 12 (12-cell margin) and xs = i0 − 13 (frame column).
4. East (amended 2026-11-20, D-005 option a; reason: the last forcing column has 7 wet T cells at about
   21.2-21.6°S, Chilean coast, measured by the conductor, so the first rule "last column must be land, else refuse"
   would have refused): xe = 2604 (0-based global, 1-based 2605, ~70.08°W), the last forcing column. KELP treats the
   raster edge as open (_mesh.py:217-222: the last column's U face level is the cell's own level), so a wet cell
   there would get an open east face instead of a coast wall. Therefore the derived mesh makes every wet T cell of
   the crop's last column land at all levels: for every row j in ys..ye with raw mbathy[j, xe] > 0, the derived
   mbathy[j, xe] := 0. Call this set of columns R. The crop tool computes R from the raw zgr (it does not hard-code
   7 cells) and records it (section 4 and 6). Everything derived from mbathy (tmask, bottom_level, top_level, e3t_0,
   e3u_0, e3v_0) is computed from the modified mbathy. The forcing crops are not modified; they keep the raw finite
   values on R and its faces. The mask check (tolerances G0.5 mask_consistency) reports R and its faces as the
   only expected mismatch set; any other mismatch fails and goes to the human as a finding. Consequence: the coast
   at 21.2-21.6°S is a wall at 70.08°W, a few km west of the true coast. Option (a) is permanent (amended
   2026-11-20, reason D-011): the data end at the coast, and the 7 landed cells are a one-cell sliver south of the
   nursery zones (6-16°S); RISKS.md R-003 accepted.
5. Faces and corners: every element T(j,i) (crop-local 1 ≤ j ≤ ny−1, 1 ≤ i ≤ nx−1) has its west face U(j,i−1),
   east face U(j,i), south face V(j−1,i), north face V(j,i) and F corners F(j−1,i−1), F(j−1,i), F(j,i), F(j,i−1),
   all inside the slice. U of the last column (land wall by rule 4) and V of the last row (open boundary) are kept
   as read in the forcing.
6. Recorded values: ys, ye, xs, xe (0-based and 1-based), j0, i0, (ny, nx) and the R list go into PROVENANCE.json
   and the files' attributes. The slice is about 373 columns wide (x 1-based ≈ 2233..2605); this is informative,
   not tested.

Test ideas (test_g05_crop_rule.py): recompute the slice from raw hgr by rules 1-3 and compare with PROVENANCE;
rule 4: recompute R = {j : raw zgr mbathy[j, 2604] > 0, ys ≤ j ≤ ye} and compare with PROVENANCE "crop_rule4_landed"
(1-based j, i and raw mbathy) and with the mesh (mbathy == 0 and mbathy_raw == raw mbathy on R; mbathy ==
mbathy_raw elsewhere; tmask[:, :, −1] == 0 everywhere); assert |R| == 7 with all gphit in −21.7..−21.1 (the
conductor's measurement of 2026-11-20; a different R is a finding for the human, not an automatic update); KELP's
U face levels of the last column are all 0; KELP's elem_ji covers rows 1..ny−1 and columns 1..nx−1 only; the F
corners of the element at (ny−1, nx−1) are finite.

### 4. Adapter output schema (tools/make_kelp_mesh.py, D-006)

File: `~/data/derived/p0/mesh/PSY4V3R1_peru_mesh_mask.nc` (NETCDF4, uncompressed or zlib level ≤ 4, no
`_FillValue` on any variable, no scale/offset). Dims: `z` = 50, `y` = ny, `x` = nx (no `t` dim; KELP squeezes).

All raw zgr fields are float64 except mbathy (int16), measured by the conductor 2026-11-20 (amended 2026-11-20;
the v0 draft assumed float32 for hdept/hdepw). The data-clerk records the raw dtypes in PROVENANCE.json.

"Rule 4" below is section 3 rule 4 (D-005 amended); R is its set of landed columns.

| Variable | Dims | dtype | Source / derivation | Carries the rule-4 modification? |
|---|---|---|---|---|
| x | (x) | int32 | 1-based global ORCA i (xs+1 .. xe+1) | no |
| y | (y) | int32 | 1-based global ORCA j (ys+1 .. ye+1) | no |
| glamt, gphit, glamu, gphiu, glamv, gphiv, glamf, gphif | (y, x) | float64 | raw hgr, sliced, values unchanged | no |
| e1t, e2t, e1u, e2u, e1v, e2v, e1f, e2f | (y, x) | float64 | raw hgr, sliced, values unchanged (must be > 0) | no |
| mbathy | (y, x) | int16 | raw zgr, sliced, then rule 4: 0 on R | **yes** |
| mbathy_raw | (y, x) | int16 | raw zgr mbathy, sliced, unchanged (added 2026-11-20, so the original level count of R is kept). Not read by KELP. | no (holds the original) |
| e3t_ps, e3w_ps, hdept, hdepw | (y, x) | float64 (as in raw zgr) | raw zgr, sliced, values unchanged. Not read by KELP on the 3-D path (reader.py:467) | no: raw values kept on R, so raw-only checks (G0.5b brackets) still see the true bathymetry |
| e3t_1d, e3w_1d, gdept_1d, gdepw_1d | (z) | float64 | raw zgr 1-D `e3t_0`, `e3w_0`, `gdept_0`, `gdepw_0`, renamed (the name e3t_0 is now the 3-D field), values unchanged (already float64) | no |
| tmask | (z, y, x) | int8 | tmask[k] = 1 if k < mbathy else 0 (derived mbathy) | yes (0 at all levels on R) |
| bottom_level | (y, x) | int32 | = mbathy (0 on land) | yes (0 on R) |
| top_level | (y, x) | int32 | = 1 if mbathy > 0 else 0 (no cavities) | yes (0 on R) |
| e3t_0 | (z, y, x) | float64 | e3t_1d[k] everywhere, except e3t_0[mbathy−1] = e3t_ps where mbathy ≥ 1 | yes (R is land: e3t_1d at every level, no e3t_ps) |
| e3u_0 | (z, y, x) | float64 | min(e3t_0[k, j, i], e3t_0[k, j, i+1]) at every k (NEMO partial-step rule) | yes (computed from the modified e3t_0; faces touching R are land) |
| e3v_0 | (z, y, x) | float64 | min(e3t_0[k, j, i], e3t_0[k, j+1, i]) at every k | yes (as e3u_0) |

Neighbours i+1 and j+1 at the crop's last column and row come from the global zgr (the adapter derives on the
slice extended by one row north and one column east, then drops the extension). They are never extrapolated. Rule 4
applies to the crop's last column only, not to the extension column.

Global attributes (KELP reads the layout and vertical ones below; the draft said "the first five" for a list of six):
`VertCoord = "zps"` (KELP _refuse_unsupported_vertical: must be zco or zps; also the marker that the vertical grid
has partial steps), `ln_zps = 1` (int32), `IsfCav = 0` (int32), `Iperio = 0`, `Jperio = 0`, `NFold = 0` (int32;
a regional crop: no E-W periodicity, no fold; Jperio = 1 would be refused, Iperio = 1 would only add a note).
Do not write `NFtype`. Provenance: `contract = "MERGE_SPEC contract v0 (Phase 0)"`, `crop_rule = "D-005 (amended
2026-11-20, east edge option a)"`, `orca_j0_1based = ys+1`, `orca_i0_1based = xs+1`, `orca_global_shape = [3059,
4322]`, `source_hgr_sha256`, `source_zgr_sha256` (must match ~/data/raw/README.md), `tool = "tools/make_kelp_mesh.py"`,
`tool_git_commit`. Rule 4 (added 2026-11-20): `crop_rule4_n_landed` (int32, |R|), `crop_rule4_j_1based`,
`crop_rule4_i_1based`, `crop_rule4_mbathy_raw` (int32 arrays of length |R|, same order as PROVENANCE.json).

What KELP does with it (reader.py:400-506): tmask is present, so it is used (bottom_level/top_level/e3t_1d are the
fallback and must agree with it). zw = r_[0, cumsum(e3t_1d)]. e3t_0, e3u_0, e3v_0 present → zps path, e3b =
e3t_0[nlev−1]. _check_zps_rule must pass. e2u/e1v are present → model face widths. The layout is regional. KELP
sees R as land (nlev 0), so the last column's east faces have face level 0, a closed wall.

Deepest wet level (added 2026-11-20, reason D-016): the maximum mbathy in GLORYS is 49 (global, measured by the
conductor); NEMO level jpk = 50 (k = 49) is always land. In a column with mbathy = 49 the deepest wet cell k = 48 is
stretched to the true bathymetry: e3t_ps == hdepw − gdepw_1d[48] exactly (0 m at all 1882 such Peru columns; count corrected 2026-11-21, audit I1-3, text only), up to
~2 × e3t_1d[48] (measured max 2.02). The derivation does not change: e3t_0[48] = e3t_ps as for every bottom cell, and
e3u_0/e3v_0 take the min as everywhere. At mbathy < 49, e3t_ps ≤ e3t_1d[mbathy−1] (ratio ≤ 1.0 measured) and the
identity holds only to 0.082 m. KELP takes e3b = e3t_0[nlev−1] without a special case and accepted such cells in the
test-engineer's synthetic run. G0.5b (tolerances.yaml schema, hdept_hdepw_brackets) checks the identity exactly at
mbathy = 49 and keeps the approved bounds for mbathy < 49. Not test-data specific: the real forcing uses the same mesh.

### 5. Derivation vs KELP's _check_zps_rule vs Fix_W — conflicts stated, not silently chosen

| # | Point | KELP (_vertical.py:44, reader.py:430-444) | Fix_W.ipynb cells 4-6 | Contract (D-006) |
|---|---|---|---|---|
| 1 | Wet levels | wet ⇔ k < nlev (tmask), contiguous from the surface | wet ⇔ z+1 ≤ mbathy | same: k < mbathy. No conflict. |
| 2 | Bottom cell | e3b = e3t_0[nlev−1] | e3t_ps where z+1 = mbathy (also for mbathy = 1) | e3t_0[mbathy−1] = e3t_ps. No conflict. |
| 3 | Above the bottom | e3t_0 must equal e3t_1d within 1e-3 rel | e3t_0 (1-D) | exactly e3t_1d. No conflict. |
| 4 | Below the bottom and on land | value unused for T; NaN would become 0 | NaN | **Conflict in representation.** The contract follows NEMO's mesh_mask convention: e3t_1d (finite) below the bottom and on land. Reasons: KELP converts NaN to 0, and a 0 below the bottom would make `_partial_level` mark the first land level of every full-bottom face as partial with thickness 0. KELP is validated on NEMO-native files, which carry e3t_1d there. G0.5b compares wet cells only. |
| 5 | Faces | e3u = min(e3t(i), e3t(i+1)) at the face's bottom level; reference above. Checked on interior faces only. | does not compute faces | NEMO rule (min) at every level, which equals KELP's rule wherever KELP checks. The crop-edge faces, which KELP does not check, are computed from the global neighbour and checked in G0.5b faces. |
| 6 | Column depth | floor = zw[nlev−1] + e3b, zw from cumsum(e3t_1d) | H_bottom = Σ e3t_full | Same terms. Exact equality needs the same summation order, which is not guaranteed (tolerances G0.5b column_depth_fixw). |
| 7 | Bathymetry | not used when 3-D (depth2d skipped, reader.py:467) | not used | **Conflict with the brief.** The invariant is against hdepw (column depth), not hdept (bottom T depth). It is not exact, because NEMO's gdepw differs from cumsum(e3t_1d): measured max 1.06 m at k = 39 (~1810 m), max relative 1.1 % at shallow levels (conductor, 2026-11-20; D-007; tolerances approved 2026-11-20). hdept/hdepw are float64 in the raw file. |
| 8 | e3t_ps on land | not read | masked out | ignored. NEMO 3.x writes e3t_0(mbkt)·tmask, which is 0 on land. The data-clerk confirms. |
| 9 | Rule-4 cells R (added 2026-11-20, D-005 amended) | land (nlev 0), since it reads the derived tmask; faces to R have level 0 | wet (Fix_W uses the raw mbathy) | **Deliberate difference.** The derived mesh makes R land (section 3 rule 4). G0.5b excludes R from the adapter-vs-Fix_W value comparisons and checks the wet-set difference = E_T exactly; raw-only checks keep R using mbathy_raw. |
| 10 | Deepest wet level, mbathy = 49 (added 2026-11-20, D-016) | e3b = e3t_0[nlev−1], no special case; accepted cells with e3t_ps up to ~2 × e3t_1d[48] in the test-engineer's synthetic run | e3t_ps where z+1 = mbathy, no special case | No conflict in the derivation: e3t_0[48] = e3t_ps (row 2). mbathy max is 49 in GLORYS (level jpk = 50 always land); cell k = 48 is stretched to the bathymetry, e3t_ps == hdepw − gdepw_1d[48] exactly, up to ~2 × e3t_1d[48]. The G0.5b bounds e3t_ps ≤ e3t_1d[mbathy−1]·(1 + 1e-3) and hdepw ≤ gdepw_1d[m] + s hold only for mbathy < 49; at mbathy = 49 both are replaced by that identity (abs 0, rel 0). |

### 6. Derived file names and layout

```
~/data/derived/p0/
  MANIFEST.sha256                     sha256 of every file below (data-clerk; G0.5 verifies)
  PROVENANCE.json                     inputs (path, sha256 = ~/data/raw/README.md), tools + git commit, slices
                                      (Peru and piece, 0- and 1-based), raw dtypes of the zgr variables, env versions,
                                      created_utc, and "crop_rule4_landed": list of {j_1based, i_1based, j0, i0,
                                      mbathy_raw, glamt, gphit} for every cell of R (added 2026-11-20, D-005 amended)
  mesh/PSY4V3R1_peru_mesh_mask.nc
  forcing/m31/PSY4V3R1_peru_1d_20131001_20131031_grid_T.nc   votemper + vosaline (from T_ and S_2013-10.nc)
  forcing/m31/PSY4V3R1_peru_1d_20131001_20131031_grid_U.nc   vozocrtx
  forcing/m31/PSY4V3R1_peru_1d_20131001_20131031_grid_V.nc   vomecrty
  forcing/m31/PSY4V3R1_peru_1d_20131001_20131031_grid_W.nc   vovecrtz (Phase 1; KELP never reads grid_W)
  forcing/w10/PSY4V3R1_peru_1d_20131001_20131011_grid_{T,U,V,W}.nc   records 0-10, bit-equal subset of m31
  piece/PSY4V3R1_piece_mesh_mask.nc                          sub-slice of the Peru mesh file (adapter not re-run)
  piece/PSY4V3R1_piece_1d_20131001_20131003_grid_{T,U,V,W}.nc       records 0-2, sub-slice of w10
```

KELP finds grid_U and grid_V by swapping the `grid_T` token in the basename (reader.py:244), so each basename holds
`grid_T` exactly once. The forcing crops keep raw variable names, dtypes, attributes, `time_counter`, the depth
coordinates (deptht/depthu/depthv/depthw), `nav_lon`/`nav_lat`, and `x`/`y` (1-based global). They are not modified
by rule 4. Each file carries the same provenance attributes as the mesh. Dataset selector for the suites:
`ORCHESTRA_P0_DATASET=peru|piece` (default peru; the gates use peru). Golden outputs (D-009, approved 2026-11-20):
`~/data/golden/p0/{parcels,kelp,analytic}/`, each with a PROVENANCE.json.

### 7. G0.1 test piece (D-008)

A sub-slice of the Peru crop, 32 × 32 T cells (row 0 and column 0 are its frame), records 0-2 (window PIECE);
approved 2026-11-20 (human):
- rows: jc = the Peru-crop row whose median gphit is closest to −12.0. Piece rows jc−15 .. jc+16.
- columns: ie = the smallest Peru-crop column with tmask[0, rows, ie] == 0 for all piece rows (all land), where
  tmask is the derived mask of the Peru mesh file, i.e. with rule 4 applied (amended 2026-11-20). Piece columns
  ie−31 .. ie. Near 12°S the coast lies near 77°W, far west of 70.08°W, so the piece contains no cell of R; the
  test asserts this (piece mbathy == piece mbathy_raw).
- It contains open west/north/south edges, coast, shelf partial bottom cells and slope/trench columns down to the
  deep levels near 12°S off Callao.
- mesh: the Peru mesh file sliced, including mbathy_raw (e3u_0/e3v_0 at the piece's last column/row stay as
  derived from the true neighbour). Forcing: the W10 crop sliced, records 0-2.
- Size: about 32·32·50·3·4 B ≈ 0.6 MB per 3-D variable, so the suites' I/O is negligible against the 60 s limit.
Test idea: the piece equals the Peru crop at the recorded offset, bit for bit; KELP loads the piece mesh in zps mode.

### 8. Sampled subsets (used by tolerances.yaml)

All masks here are the derived masks (rule 4 applied) unless a subset says otherwise.
- edges: frame row/col, first and last element row/col, the column i0 (100°W) and the row j0 (0°).
- coast: wet surface T cells with at least one land T cell in their 8-neighbourhood (surface).
- partial_bottom: wet columns with e3t_ps < e3t_1d[mbathy−1]·(1 − 1e-4), sampled at k = mbathy−1, and at the
  first land level k = mbathy where < 50.
- interior: wet element cells that are not coast and not on an edge line.
- rule4 (added 2026-11-20, D-005 amended): every point of E_T, E_U, E_V (tolerances.yaml header): the T points of
  R at k < mbathy_raw and the U/V faces that are wet in the raw mask and land in the derived mask. Sampled
  completely, no RNG.
- RNG: numpy.random.default_rng(20131001). The drawn indices are stored in the results JSON for replay.

## Contract v1 (Phase 1 rows)

contract v1 part A (Phase 1), 2026-11-21, P1-T1a architect. Reason: D-026 (contract v1 in two sessions; this part
covers the ORCHESTRA.md section 6 rows horizontal grid, velocity location, vertical, velocity units, W, partial cells,
plus land decoding I1-1 and plan item 5). Status of every subsection: **contract v1, approved 2026-11-21 (D-042)**
(amended 2026-11-21, P1-T1c, reason D-042: was "draft, pending human approval at checkpoint 1"). Decisions
D-027..D-032 (DECISIONS.md, approved 2026-11-21, D-042). Nothing here changes a Phase 0 gate or tolerance. Part B
(P1-T1b) adds the remaining rows.

### v1.0 Open items (part A)

Written 2026-11-21 (P1-T1a); resolved 2026-11-21 by the human at checkpoint 1 (D-042), column "Resolution" added
2026-11-21 (P1-T1c, reason D-042). The columns "Options" and "Recommended" are kept as the record of the question;
the normative text of v1.1-v1.9 and the P1 tolerances/gates follows the "Resolution" column.

| OPEN | Question | Options | Recommended | Resolution (human, 2026-11-21, D-042) |
|---|---|---|---|---|
| OPEN-1 | Halo/padding scope of the conversion (G1.1 "incl. halo") | (a) regional layout only (no halo, no padding row/column: pad_cols = pad_row = False, c0 = 0, ni = 0); periodic/folded layouts refused and the refusal tested; (b) implement KELP's canonical halo/fold copies now | (a): the Peru crop has no halo; (b) has no Phase 1 data to test against | (a), as recommended |
| OPEN-2 | Is continuity W exactness a P gate? ORCHESTRA's G1.1 names fluxes and volumes only, G1.4 the surface fix | (a) P entry in G1.4 (wfield, test_g14_continuity_w.py, abs 0 vs fixture w_cont); (b) report only in G1.3 | (a): every later W check depends on it | (a), as recommended |
| OPEN-3 | w_source / w_surface: which W may get the fix, production default | (a) continuity + residual (KELP); (b) file + fixw (the human's W_YYYY-MMfc.nc practice); (c) continuity + fixw; (d) file + residual (stock Parcels) | Keep all four in the contract (one function, two enums); tests and golden parity use (a); the human picks the production default after G1.3 | As recommended: all four kept; tests and golden parity use continuity + residual; the production default is the human's choice after G1.3 (still open until then, v1.5 W8). Note 2026-11-22 (P2-T1a, reason D-048 item 2; contract v1, approved 2026-11-22, D-052): the human chose the **production default w_source = continuity, w_surface = fixw** (W = 0 at the surface as in the Fix_W practice, without reading the W file); tests and every KELP / oracle comparison keep continuity + residual, set explicitly (v1.5 W8). All four combinations stay in the contract |
| OPEN-4 | Fix_W's z and its floor value | d = the W file's depthw (gdepw_1d) or zw = cumsum(e3t_1d); floor interface compared or not | Reproduction uses depthw (the oracle-keeper confirms cell 13 and records it); compare at wet W points k < mbathy_raw only; report the floor values (they are not 0 in Fix_W unless masked) | Reproduce Fix_W **as written** (the notebook's own z and H_bottom, recorded by the oracle-keeper; depthw expected); compare at wet W points k < mbathy_raw only; report the floor values without gating them. The intended behaviour, and the fork's, is **W = 0 at the true floor including partial cells**: the fork's `surface_fix` / `w_at_seam` use the true column depth H = zw[nlev−1] + e3b (partial bottom cell from the derived mesh), so W = 0 exactly at d = H (v1.5 W1, W5, W6). G1.4 surface_and_floor_zero gates the fork's output; G1.4 fixw_reproduction_day gates the Fix_W-as-written reproduction at wet points. Note 2026-11-21 (P1-T1d, reason D-045): the notebook's z is **z = −depthw_ps** (cells 4-5 and 7, per column, partial cell included; found by P1-T2, fixw/PROVENANCE.json), not the expected depthw; floor value 0 by construction, still reported, not gated (v1.5 W6 and floor paragraph) |
| OPEN-5 | Fill decoding before the Fix_W golden | (a) decode 9.96921e36 → NaN first (v1.7 L2), then cells 10-19; (b) run on the file as is | (a): cell 12's fillna(0) presumes NaN land; (b) puts 1e37 into land columns | (a), as recommended |
| OPEN-6 | G1.2 (mesh adapter passes KELP's zps checks) | (a) gate = re-run of tests/contract/data/test_g05_mesh_kelp.py at the Phase 1 commit; (b) mark G1.2 "n/a, gated in G0" with no test | (a): no new code, regression evidence at the P1 commit; the fork adds no adapter (v1.6 P1) | (a), as recommended |
| OPEN-7 | Units seen by user kernels | (a) Parcels' degrees/s on spherical meshes; (b) m/s everywhere on the KELP path | (a): user-facing API unchanged; the KELP path is SI internally (v1.4) | (a), as recommended |
| OPEN-8 | Owner and lifetime of s | (a) kernel-local per step, state carries z in metres (KELP); (b) s persisted in the particle state | (a): bit-compatible with the oracle; (b) changes depth semantics at partial cells | (a), as recommended |
| OPEN-9 | G1.5 "yes" thresholds | values in tolerances.yaml P1.G1.5 | as written (1e-6° for separability, 1e-4 relative for spacing and scale factors) | As written, as recommended |
| OPEN-10 | G1.3 "river mouths" | (a) a list of mouths (lat, lon) from the human; (b) a proxy: coastal surface cells with vosaline < 34.0 PSU at record 0 | (a) if the human gives a list before the G1.3 run, else (b) labelled as a proxy | (b): the labelled salinity proxy (coastal surface cells, vosaline < 34.0 PSU, W10 record 0); no list of mouths (test data). tolerances.yaml P1.G1.3 |
| OPEN-11 | Plan item 5 timing (D-027) | one day now (G1.4), the month in a new gate G1.4b in group P4b (after the Phase 4 gate, before Phase 5 tests are frozen) | as proposed | As proposed (D-027) |

### v1.1 Horizontal grid (row 1)

Written 2026-11-21 (P1-T1a), reason D-026; D-029. Contract v1, approved 2026-11-21 (D-042). Sources: KELP _layout.py:31-89,
_mesh.py:16-140 and 204-224; Parcels convert.py:328-416, _sgrid/core.py:36-62. Indices crop-local 0-based (C2).
Row H8 added 2026-11-22 (P2-T1a, reason D-048 item 3: G1.5 found the Peru crop a regular Mercator mesh with a thin
margin, m2 = 9.2e-5 against 1e-4, orchestra/reports/P1-G1.5-mercator.md); contract v1, approved 2026-11-22 (D-052;
mark changed by P2-T1c, reason D-052).

| # | Convention | Statement (sign, units) | Cell-level test idea |
|---|---|---|---|
| H1 | Layout (regional) | The Peru crop has the KELP layout `NemoCgridLayout(raw_shape=(ny, nx))`: halo_cols = halo_row = periodic = False, fold = None, so pad_cols = False, pad_row = False, shape = raw_shape (no padding row or column added), c0 = 0, ni = 0 (not periodic), J = ny − 1. The canonical raster is the raw raster; KELP's `nemo_cgrid_to_canonical` only turns NaN/inf into 0 (no copies). Halo: none. A periodic or folded (global ORCA) layout is refused by the fork in Phase 1 (OPEN-1). | `detect_layout(mesh)` returns these values; KELP's layout label from the fixture equals "no fold; unjoined raster edges (open where wet): S, N, E, W"; a synthetic mesh with Iperio = 1 or NFold = 1 is refused with a message naming the attribute. |
| H2 | Nodes | SGRID nodes of `nemo_to_sgrid` are (glamf, gphif) on dims (y, x), renamed lon/lat, degrees east/north. Node (y = j, x = i) is F(j, i) of the crop: identity mapping, no offset, float64 values copied. KELP's nodes are the same F points (only those used by a kept element). | For 200 sampled wet elements, fork lon[j, i] == mesh glamf[j, i] == KELP NE corner lon of element (j, i) (fixture F2_lon), bit for bit; same for lat. |
| H3 | Elements | KELP element (j, i) = wet T cell, 1 ≤ j ≤ ny − 1, 1 ≤ i ≤ nx − 1, corners SW = F(j−1, i−1), SE = F(j−1, i), NE = F(j, i), NW = F(j, i−1). Parcels node-cell (yi, xi) has corners (yi, xi), (yi, xi+1), (yi+1, xi+1), (yi+1, xi) in that order (CGrid_Velocity px/py, _xinterpolators.py:228). Mapping: **j = yi + 1, i = xi + 1**. The sets coincide: 0 ≤ yi ≤ ny − 2, 0 ≤ xi ≤ nx − 2. | For the sampled elements, the 4 Parcels corners at (yi, xi) = (j−1, i−1) equal KELP's F0..F3 (SW, SE, NE, NW) lon/lat in that order; `kelp_elem_to_sgrid_cell` and its inverse round-trip on all elements. |
| H4 | SGRID padding | face_dimensions `x_center:x (padding: low)`, `y_center:y (padding: low)`: n_faces = n_nodes (get_n_faces). Face index x_center = i is T column i, which lies between node columns i − 1 and i; x_center = 0 (and y_center = 0) is the LOW padding face = the frame column (row) of C4, which has no node to its west (south) and no element. vertical `depth_center:depth (padding: high)`: T level k lies between W interfaces k and k + 1. | sizes: x_center == x == nx, y_center == y == ny; glamt[j, i] lies between glamf[j, i−1] and glamf[j, i] for 5 sampled cells with i ≥ 1. |
| H5 | Frame and dry ring | Row 0 and column 0 are the frame (C4): no element; U(j, 0) and V(0, i) are the west / south faces of the first element column / row and are read. KELP adds ONE ring of dry zero-velocity elements (8-neighbourhood of the wet region) after the wet ones; the conversion layer delivers the wet elements only (`elem_ji` = KELP elem_ji[:n_wet]); the ring and what happens beyond it belong to the kernel and the status-code table (part B). | `ConvertedMesh.elem_ji` equals the fixture's wet elem_ji (same order, np.nonzero order of the wet mask); no element has j = 0 or i = 0. |
| H6 | Open raster edges | S, N, W edges are open where wet (KELP: "unjoined raster edges (open where wet)"); the E edge is closed by rule 4 (land). Face levels: fu[:, :-1] = min(lev(i), lev(i+1)), the last column takes its own level; fv likewise for the last row (_mesh.py:220-223). So the north faces of the last row V(ny−1, i) carry the read flux (open), the east faces of the last column U(j, nx−1) have face level 0 (wall). GLORYS masks V(ny−1, i) by the outer neighbour outside the crop, so the raw file can hold NaN there at k < face level; v1.7 L3 decodes it to 0.0 and counts it (added 2026-11-21, P1-T1e, reason D-046). | face_levels_u[:, −1] == 0 everywhere; face_levels_v[−1, :] == nlev[−1, :]; fork face levels equal the fixture's at every cell. |
| H7 | dtypes | Index arrays int64 (elem_ji), level counts int32; coordinates and metrics float64 as in the derived mesh. | dtype assertions in test_g11_index_mapping. |
| H8 | Cell search: analytic index only with the general search behind it (added 2026-11-22, P2-T1a, reason D-048 item 3; contract v1, approved 2026-11-22, D-052) | The **general search** (the curvilinear point-in-cell search on the SGRID nodes of H2/H3, with the containment test, tie rule on shared edges and corners, and starting hint it uses) is the reference: it alone defines which cell (yi, xi) = KELP element (j − 1, i − 1) and which local coordinates a position (lon, lat in degrees east / north, float64) gets. An **analytic-index search** (i, j computed from lon and lat by the regular Mercator formulas, which G1.5 found valid on the Peru crop to m2 = 9.2e-5 < 1e-4) may be added in any phase only as a fast path under all of these conditions: (1) it is enabled only on a mesh that passes the G1.5 regularity metrics (tolerances P1.G1.5: m1 ≤ 1e-6°, m2, m3, m4 ≤ 1e-4 relative) computed **at load from the mesh in use**, not taken from the Peru report; otherwise only the general search runs; (2) its index is used only as the starting hint of the general search, or as a candidate that the general search's own containment test (same arithmetic, same tolerance) accepts; a candidate that fails the test, lies outside 0 ≤ yi ≤ ny − 2, 0 ≤ xi ≤ nx − 2, or lies on a shared edge or corner where the tie rule decides, goes to the general search, whose answer is used; (3) local coordinates are always computed by the general routine from the final cell index, never from the analytic formula; (4) the fallback cannot be switched off in a build that is gated. Consequence: for every position the cell index, local coordinates and status code are **bit-identical** with and without the analytic path. Until a phase adds such a search, the fork uses the general search only and this row needs no test. | Gated in the phase that adds the fast path (its contract step adds the entry): for 10^5 positions (uniform in the crop, plus every edge and corner of 200 sampled cells, plus points 1e-12° on either side of them, plus positions outside the open edges and on the frame) the analytic path and the general search return the same (yi, xi), bitwise equal local coordinates and the same status; a synthetic mesh with one dlam spacing changed by 2e-4 relative disables the fast path at load (fallback counter = all positions); on the Peru crop the number of fallbacks is reported. |

### v1.2 Velocity location (row 2)

Written 2026-11-21 (P1-T1a), reason D-026; D-029. Contract v1, approved 2026-11-21 (D-042). Sources: _mesh.py:24-27, 241-245;
nemo_cgrid.py:183-186; convert.py:358-367, 395-408.

Mapping table (record t, level k, crop-local (j, i); "elem" = KELP element):

| Quantity | KELP raster | SGRID variable and dims after `nemo_to_sgrid` | SGRID index | Physical position | Role for elem (j, i) |
|---|---|---|---|---|---|
| u (vozocrtx, m/s, +i) | u[k, j, i] | U (time, depth_center, y_center, x) | U[t, k, y_center = j, x = i] | east face of T(j, i): lon of F column i, lat of T row j | east face of elem (j, i); west face of elem (j, i+1) |
| v (vomecrty, m/s, +j) | v[k, j, i] | V (time, depth_center, y, x_center) | V[t, k, y = j, x_center = i] | north face of T(j, i) | north face of elem (j, i); south face of elem (j+1, i) |
| F corner | glamf/gphif[j, i] | lon/lat (y, x) | (y = j, x = i) | NE corner of T(j, i) | NE corner of elem (j, i) |
| W (vovecrtz, file) | w[k, j, i], k = 0..K | W (time, depth, y, x) (dims not renamed by nemo_to_sgrid) | W[t, k, y = j, x = i] | top interface of T(k, j, i), horizontal position of T(j, i) | top of level k of elem (j, i) |

Fluxes of elem (j, i), positive towards +i / +j (nemo_cgrid.py:183-186): west U0 = u[j, i−1]·e2u[j, i−1], east
U1 = u[j, i]·e2u[j, i], south V0 = v[j−1, i]·e1v[j−1, i], north V1 = v[j, i]·e1v[j, i] (times e3u / e3v in 3-D, v1.6).
No index shift and no averaging anywhere: the SGRID index equals the raster index for U, V and W. Velocities are
grid-relative (+i, +j), which is E/N in the Peru box (C7); no rotation is applied.

Notes. (1) `nemo_to_sgrid` renames only U's y and V's x; T, S and W keep (y, x), so stock Parcels places them on node
dims. The fork's KELP path does not use that placement: T/S are T-cell values of elem (j, i) (KELP
sample_field_nemo_cgrid) and W is on the raster of the table. Tracer sampling is Phase 2 (part B or later; not a
G1 gate). (2) Stock Parcels' `CGrid_Velocity` offsets are not part of this contract; the test-engineer pins which U
indices it reads for node-cell (yi, xi) (expected U[yi+1, xi] and U[yi+1, xi+1] under LOW padding, i.e. the west and
east faces of elem (yi+1, xi+1)); a different result is a finding for the architect, not an automatic update.

Cell-level test idea (test_g11_index_mapping): a synthetic grid_U/grid_V with u[k, j, i] = 1e4·k + 100·j + i + 0.25
(unique, exact in float32 for the piece) goes through `nemo_to_sgrid` and `face_velocities_from_sgrid`; the result
equals `face_velocities` from the files bit for bit and, for 50 sampled elements, the west/east/south/north values
are the codes of (j, i−1), (j, i), (j−1, i), (j, i). Then the real W10 record 0 at the sampled cells equals the
fixture's u, v.

### v1.3 Vertical (row 3)

Written 2026-11-21 (P1-T1a), reason D-026; D-032. Contract v1, approved 2026-11-21 (D-042). Sources: nemo_cgrid.py:11-32;
_vertical.py:91-115; reader.py:720-745; convert.py:321-325, 406.

| # | Convention | Statement (sign, units) | Cell-level test idea |
|---|---|---|---|
| V1 | Interfaces | Level k is 0-based, K = 50 (C5). The seam's interfaces are KELP's zw (K+1,) = r_[0, cumsum(e3t_1d)], metres, positive down, float64 (C6). The W file's depthw coordinate (= gdepw_1d) and the SGRID `depth` node coordinate built from it are NOT used for s or metres on the KELP path (they differ from zw by up to 1.06 m, D-007). The Fix_W reproduction uses neither depthw nor zw: it uses Fix_W's own per-column interface depth depthw_ps (v1.5 W6; amended 2026-11-21, P1-T1d, reason D-045: was "uses depthw, because Fix_W does"). Parcels' SGRID has 50 W nodes (interfaces 0..49) and no node for interface 50; interface 50 is the floor of level 49, which is always land (D-016), so nothing is lost. | ConvertedMesh.zw == fixture zw bit for bit; zw[0] == 0; len(zw) == 51; the report lists max abs(zw[:50] − depthw). |
| V2 | s coordinate | s = k + zeta, dimensionless; k = the level containing the particle, zeta ∈ [0, 1] the fraction of that cell's own thickness e3t[k, j, i] (partial bottom cell included), measured from its top interface. s grows downward (with depth). Inside a cell dzeta/dt = Wflux/Vol with W positive down. | For a wet cell (k, j, i): z = zw[k] → s = k; z = zw[k] + 0.5·e3t[k, j, i] → s = k + 0.5 (Phase 2 kernel test). |
| V3 | Who owns s | The kernel owns s (parcels.gpu, KELP numerics). s is local to one step: z → s with the start cell at step start, s → z with the end cell at step end, as KELP (nemo_cgrid.py:17-18). Every interface outside the kernel (particle state, output, user kernels, the conversion layer) carries depth z in metres positive down, which is Parcels' convention after `_flip_w_to_positive_down` (convert.py:321). OPEN-8 (a), approved 2026-11-21 (D-042); s is not persisted in the particle state. | Phase 2: one step of a particle at rest in a zero field returns the same z bit for bit; a side-face crossing into a thinner bottom cell keeps s and changes z (KELP behaviour). |
| V4 | Metres from s | z = zw[k] + zeta·e3t[k, j, i] with e3t the "shrunk" partial-cell thickness (KELP `nemo_partial_cells: shrunk`, the mode used by every oracle run, kelp_dump.py:25). Depth in metres therefore jumps at a side face between cells of different bottom thickness (bottom level only). "porous" is not supported in v1. | z at s = nlev (floor) equals column depth H = zw[nlev−1] + e3b. |
| V5 | Clamps | s is clamped at the surface only (s ≥ 0); never at the bottom (a level at or below a column's floor is land, zero velocity). This holds for every `w_surface` option (v1.5). | Phase 2: a particle at s = 0 with an upward residual W stays at s = 0. |

### v1.4 Velocity units at the kernel boundary (row 4)

Written 2026-11-21 (P1-T1a), reason D-026; D-032. Contract v1, approved 2026-11-21 (D-042). Sources: nemo_cgrid.py:51, 183-214;
reader.py:738.

| # | Convention | Statement (sign, units) | Cell-level test idea |
|---|---|---|---|
| K1 | Conversion → kernel | Only SI quantities cross: u, v, w in m/s (u +i, v +j, w positive down), face fluxes in m³/s, volumes in m³, areas m², lengths and depths m. No degrees/s quantity crosses the boundary; Parcels' spherical-mesh conversion (degrees/s via deg2m·cos(lat)) is not applied on the KELP path. | The conversion outputs have the units attribute listed in the interfaces docstrings; a synthetic 1 m/s east face gives flux = e2u·e3u m³/s. |
| K2 | Velocity precision | Face velocities are the stored float32 values widened exactly to float64 (KELP casts to the velocity dtype and back, reader.py:738); every product after that is float64. | fixture u == float64(float32 raw) at the sampled faces (abs 0). |
| K3 | Kernel → state | The kernel converts m to degrees itself (KELP: "m/s, converted in the integrator") and updates lon/lat in degrees east/north and z in m positive down. On the KELP path it uses KELP's constants (kelp.core.geometry METERS_PER_DEG_LAT, DEG2RAD; r_earth from the mesh config, None in all oracle runs), copied as literals into the fork (the fork never imports kelp), not Parcels' deg2m = 1852·60. The oracle-keeper records the constant values in the fixture (v1.9). | fork constants == fixture constants (exact). |
| K4 | User kernels | Parcels-API sampling in user kernels (`fieldset.UV[...]`) keeps Parcels' convention (degrees/s on a spherical mesh). OPEN-7 (a), approved 2026-11-21 (D-042). | Phase 2: sampling UV at a T-cell centre returns m/s ÷ (deg2m·cos lat) of the KELP-path value. |

### v1.5 W (row 5)

Written 2026-11-21 (P1-T1a), reason D-026; D-028. Contract v1, approved 2026-11-21 (D-042); W1, W5, W6 and the floor
paragraph amended 2026-11-21 (P1-T1c, reason D-042 OPEN-4: the fork's W is 0 at the true floor including partial
cells); W6 (reproduction part) and the floor paragraph amended again 2026-11-21 (P1-T1d, reason D-045: Fix_W's z is
−depthw_ps); W2 operation order stated as sum first, then one division (2026-11-21, P1-T1e, reason D-046). Sources: _vertical.py:118-151; reader.py:720-750; convert.py:321-325, 393; Fix_W.ipynb cells 10-14 and
18-19 as summarised in the P1-T1a brief (notebook not opened by the architect); cells 4-7, 10, 12-14, 16, 18-19 as
quoted verbatim in ~/data/golden/p1/fixw/PROVENANCE.json (P1-T2, D-045). The G1.3 choice of w_source / w_surface is the human's after
the report; made 2026-11-22 (D-048 item 2): production default continuity + fixw (W8). Amended 2026-11-22 (P2-T1a,
reason D-048 / audit I2-1, I6-2; contract v1, approved 2026-11-22, D-052): W7 and W8 state the production
default and where the parity combination must be set; new rows W9 (input dtypes, OPEN-21) and W11 (`w_at_seam`
equals `surface_fix` / its input at every point; the id W10 is not used, to avoid confusion with the time window
W10). W1-W6 unchanged. W8: one sentence on the run without a config file added 2026-11-22 (P2-T1c, reason D-052
addition (1)); no rule changed.

| # | Convention | Statement (sign, units) | Cell-level test idea |
|---|---|---|---|
| W1 | Seam W | w (K+1, ny, nx) float64, m/s, **positive down**, on the interfaces of v1.3 V1: w[k] is the top interface of level k, w[K] the bottom of level K−1. Interface nlev of a wet column is the **true floor**: it lies at the column depth H = zw[nlev−1] + e3b (v1.3 V4; e3b = e3t_0[nlev−1], the partial bottom cell of the derived mesh), which differs from zw[nlev] at a partial bottom cell: shallower where e3t_ps < e3t_1d[nlev−1], deeper where the deepest wet cell k = 48 is stretched (mbathy = 49, section 4, D-016) (amended 2026-11-21, D-042 OPEN-4). w = 0 **exactly** at the true floor and at every interface below it (k ≥ nlev), on land columns and on the frame row/column (KELP's nlev raster is 0 there), in every `w_source` / `w_surface` option (W2-W5). | For a wet column: w[nlev] == 0.0 and w[nlev+1:] == 0.0 exactly, for each of the four options; at every wet column interface_depth[nlev] == column_depth == zw[nlev−1] + e3b, and at the columns of the partial_bottom subset (section 8) this is < zw[nlev] (G1.4 surface_and_floor_zero; at mbathy = 49 columns it may be > zw[49]). |
| W2 | `w_source: continuity` | KELP's rule (_vertical.py:143-151) on the v1.6 fluxes, in this operation order: div = flux_u + flux_v; div[:, :, 1:] −= flux_u[:, :, :−1]; div[:, 1:, :] −= flux_v[:, :−1, :]; div := 0 at k ≥ nlev (KELP multiplies div by the boolean mask k < nlev; for finite fluxes this equals assigning 0.0 up to the sign of zero, and every comparison treats −0.0 == 0.0); **w[:K] = (reverse cumsum over k of div) / area**: first the sequential float64 accumulation c[K−1] = div[K−1], c[k] = c[k+1] + div[k] for k = K−2 down to 0 (= np.cumsum(div[::-1], axis=0)[::-1]; the levels below the floor add zeros), then **one** division c[k] / area[j, i] per point; never the cumsum of div / area (a different rounding; amended 2026-11-21, P1-T1e, reason D-046: P1-T3 found sum-then-divide bit-exact with the fixture); w[K] = 0. Every cell is exactly non-divergent; the surface value w[0] is the residual (≈ −dη/dt plus the model's own non-closure; not forced to 0). | Fork `w_from_continuity(fixture fluxes)` == fixture w_cont, abs 0 (OPEN-2, G1.4 continuity_w). |
| W3 | `w_source: file` | GLORYS vovecrtz (m/s, **positive up**, 50 interfaces = depthw) decoded by v1.7 (fill → NaN → 0), then **negated** at the seam (as stock Parcels, convert.py:321, `_flip_w_to_positive_down`), on interfaces 0..49 at the same (k, j, i) (v1.2 table); w[50] = 0; w := 0 at k ≥ nlev (derived mesh: so R and the frame are 0). Not divergence-free on the fork's mesh. | At 5 sampled wet interfaces: seam w == −float64(raw vovecrtz); at a rule-4 point seam w == 0 while the raw value is finite. |
| W4 | `w_surface: residual` | Leave w[0] as computed (KELP behaviour); the kernel clamps s ≥ 0 (v1.3 V5). | w_at_seam(..., RESIDUAL)[0] == w[0]. |
| W5 | `w_surface: fixw` | Fix_W.ipynb surface fix written for positive-down W and depth d (m, positive down): correction(d) = ((H − d) / H)·w(0), w_fixed = w − correction, for 0 ≤ d ≤ H. This is cells 13-14 (W_eta = ((z + H)/H)·deta_dt with z = −d, deta_dt = W at depthw = 0, W_fixed = W_merc − W_eta) with both W and z negated, an identical formula. w_fixed(0) = 0 exactly (H/H = 1). On the seam d and H are those of W6, so at the true floor (interface nlev) d = H exactly, the correction is ((H − H)/H)·w(0) = 0 exactly and w_fixed(true floor) = w(true floor) = 0 exactly (W1), also at partial bottom cells (amended 2026-11-21, D-042 OPEN-4). The correction is linear in d. It is not divergence-free: it adds w(0)/H per unit depth, the uniform column stretching that Fix_W attributes to dη/dt. | Surface: w_fixed[0] == 0.0; floor: w_fixed[nlev] == 0.0; linearity: tolerances P1.G1.4 correction_linear. |
| W6 | d and H in `fixw` | **On the seam (the fork's `surface_fix`, `w_at_seam`)**: H = the true column depth zw[nlev−1] + e3b (KELP floor, v1.3 V4; `column_depth`), with e3b the partial bottom cell thickness from the derived mesh; d = zw[k] for k < nlev and d = H at k = nlev (`interface_depth`), never zw[nlev] or depthw[nlev] at the floor; `surface_fix` refuses (ValueError) inputs with d[nlev] ≠ H at a wet column. So W = 0 exactly at the true floor including partial cells (W1, W5; amended 2026-11-21, D-042 OPEN-4). **In the Fix_W reproduction** (`fixw_reproduce`, G1.4, G1.4b; an oracle reproduction, never the seam W) Fix_W is reproduced as written (OPEN-4, D-042): d = **depthw_ps**, the notebook's own z of cell 13 with the sign removed (cell 7: z = −depthw_ps, H = H_bottom; found by P1-T2, fixw/PROVENANCE.json), **not** the W file's 1-D depthw (amended 2026-11-21, P1-T1d, reason D-045: was "the W file's depthw expected"). depthw_ps (50, ny, nx) float64, m positive down, is Fix_W cells 4-5 on the raw mbathy m = mbathy_raw (`fixw_depthw_ps`): e3t_full[k] = e3t_1d[k] for k + 1 ≤ m − 1, e3t_ps for k + 1 = m, NaN for k + 1 > m (cell 4); c = cumsum over k of e3t_full (sequential left to right, float64), NaN where k + 1 > m; shifted down one level, fillna(0.0), NaN where k > m (cell 5). So depthw_ps[0] = 0, depthw_ps[k] = c[k−1] for 1 ≤ k ≤ m (partial bottom cell e3t_ps included at k = m), NaN for k > m; on land columns (m = 0) 0 at k = 0 and NaN below. H = H_bottom = Σ e3t_full on the raw mbathy (cell 6, `fixw_h_bottom`; NaN skipped, sequential left to right in k, as found by P1-T2), so the rule-4 cells R are wet there. Both sums add the same values in the same order, so **depthw_ps[m] == H_bottom bitwise** at every wet column (P1-T2: all 121,997), and Fix_W's floor value is exactly 0 by construction on record 0 (floor paragraph below); it is still reported, not gated (D-042). | fixw_reproduce on record 0 matches the golden at wet points k < mbathy_raw (tolerances P1.G1.4 fixw_reproduction_day); fixw_depthw_ps[mbathy_raw] == fixw_h_bottom bitwise at every wet column and the floor values of a and b are reported (results JSON, not gated); surface_fix with d, H from interface_depth / column_depth gives w_fixed[nlev] == 0.0 at every wet column (P1.G1.4 surface_and_floor_zero). |
| W7 | Which W gets `fixw` | Fix_W applies it to the GLORYS file W. Applying it to continuity W is a real alternative (it removes the continuity residual w[0] the same way), so the combinations are: (continuity, residual) = KELP; (file, fixw) = the human's W_YYYY-MMfc.nc practice; (file, residual) = stock Parcels; (continuity, fixw) = new. OPEN-3. All four stay selectable. **(continuity, fixw) is the production default** (human, 2026-11-22, D-048 item 2; W8); (continuity, residual) stays the test and parity combination (sentence added 2026-11-22, P2-T1a; contract v1, approved 2026-11-22, D-052). | — |
| W8 | Defaults | Test and golden-parity configuration: **continuity + residual** (the only combination KELP reproduces; required for every oracle comparison in G2). **Production default (human, 2026-11-22, D-048 item 2; OPEN-3 closed): `w_source = continuity`, `w_surface = fixw`** (w[0] = 0 at the surface as in the Fix_W practice, without streaming the W file; seam W = `surface_fix(w_from_continuity(...))[0]`, W5, W6, W11). The config keys are `w_source ∈ {continuity, file}` and `w_surface ∈ {residual, fixw}` (MERGE_SPEC v1.8 enums WSource, WSurface). A run config **without the keys** is no longer refused: the default applies, per key (a config without `w_source` gets continuity, one without `w_surface` gets fixw; a config naming one key keeps it and gets the default for the other). A value outside the enums is refused (ValueError naming the key and the allowed values). The resolved pair is recorded in the run's provenance/output metadata. **Where the parity combination must be set explicitly (both keys, never by default)**: every Phase 2 test and fixture run that compares with KELP or an oracle fixture: tolerances P2.G2.1 per_step, trajectory_main, trajectory_edge, P2.G2.2 status_mapping, the KELP per-step / edge-case / bracket fixture runs (v1.21), any later G2.x KELP comparison named by the Phase 2 contract step, the G1.3 re-run on real forcing (it compares W sources with w_surface = residual), and P4 / P4b gates that compare with the CPU reference on fixture inputs. Relying on the default there would run continuity + fixw against a KELP continuity + residual reference. The production combination is gated at the W-field level (P2a.G1.4a, W11; P1.G1.4 surface_and_floor_zero, correction_linear), not by a KELP trajectory comparison (KELP has no fixw). (Amended 2026-11-22, P2-T1a, reason D-048; was "Production default: OPEN-3, decided by the human after G1.3"; contract v1, approved 2026-11-22, D-052.) A run with **no config file** (`PARCELS_KELP_CONFIG` unset) gets these defaults for every W key, without error (D-052 addition (1); v1.25 C1, C3; sentence added 2026-11-22, P2-T1c, reason D-052). | The run-config resolver (a Phase 2 interface; its name and stub come from the Phase 2 contract step, P2-T1b): {} → (CONTINUITY, FIXW); {w_surface: residual} → (CONTINUITY, RESIDUAL); {w_source: file} → (FILE, FIXW); {w_source: continuity, w_surface: residual} → (CONTINUITY, RESIDUAL); {w_surface: "zero"} raises ValueError naming `w_surface`; the resolved pair appears in the run metadata. Static check (Phase 2 suite): every G2 test that loads a KELP or oracle fixture passes both keys explicitly with (continuity, residual) (e.g. through one shared helper that asserts it). |
| W9 | Input dtypes of the seam-W functions (added 2026-11-22, P2-T1a, reason audit I6-2; OPEN-21 (a), approved 2026-11-22, D-052) | `w_from_continuity` (flux_u, flux_v, area), `surface_fix` (w, d, H), `column_depth` and `interface_depth` (zw, e3b) and `w_at_seam` (w_cont, d, H) take **float64 only**: these are derived quantities, float64 by contract (v1.4, v1.6, kelp interfaces "float64 for every metric and derived quantity"); a float32 (or float16, or integer) array there means float32 arithmetic already happened upstream, against v1.17 M3. Each of these functions **refuses** such an input before any arithmetic: ValueError whose message names the argument and its dtype and contains "float64". `nlev` must have an integer dtype (int32 as stored; any integer width accepted, a floating nlev refused the same way). Allowed exception: `w_at_seam`'s `w_file_up` is a forcing value (float32 as in the file, or float64) and is widened exactly once (W3). The `fixw_*` functions (oracle reproduction, never the seam W) are not covered by this row. No signature changes. (Option (b), not adopted (D-052): widen every floating input with an exact astype(float64) at entry and compute in float64; it satisfies M3 inside the function but hides an upstream float32 computation.) | For each function and each listed argument: the same call with that one argument cast to float32 (and once to int64 for a float argument) raises ValueError matching the argument name and "float64"; nlev as float64 raises; the float64 call is unchanged (P1.G1.4 entries stay green); w_at_seam(None, float64(w_file_up), FILE, …) is accepted and equals the float32 call bitwise (tolerances P2a.G1.4a seam_w_input_dtypes). |
| W11 | `w_at_seam` is the composition, at every point (id W10 skipped: W10 is the time window; added 2026-11-22, P2-T1a, reason audit I2-1 and D-048 item 2: with continuity + fixw as production default the FIXW branch is on the production path; contract v1, approved 2026-11-22, D-052) | For both sources, with w_src = the input W of the source (CONTINUITY: `w_cont` itself; FILE: −float64(`w_file_up`) on interfaces 0..49 with NaN → 0.0, w[50] = 0, then 0.0 at k ≥ nlev, W3) and d, H = `interface_depth` / `column_depth` of the derived mesh: `w_at_seam(…, FIXW)` equals `surface_fix(w_src, d, H, nlev)[0]` and `w_at_seam(…, RESIDUAL)` equals w_src, **bit for bit at every point** (k = 0..K, wet and dry columns, land, frame and R included). So the interior interfaces 1..nlev − 1 of the FIXW branch carry the full linear correction of W5, not only w[0] = 0. `w_at_seam` does not modify its inputs. m/s positive down, float64. | tolerances P2a.G1.4a seam_fixw_equals_surface_fix: on fixture records 0 and 10 (CONTINUITY) and raw W of the same records decoded by `decode_land` (FILE), max |a − b| == 0 over the whole (K+1, ny, nx) array for the four combinations; the inputs are unchanged after the call. Mutants that only zero w[0] (P1 audit M1) or add any offset at interior interfaces (M21) fail. |

Fix_W floor interface (OPEN-4, resolved by the human 2026-11-21, D-042; paragraph amended 2026-11-21, P1-T1c, and
2026-11-21, P1-T1d, reason D-045): Fix_W's z is −depthw_ps (W6), not the W file's depthw (P1-T2 finding). The notebook
does not mask the floor, but at the floor interface k = mbathy_raw of a wet column depthw_ps == H_bottom bitwise
(the cumsum of cell 5 and the sum of cell 6 add the same e3t_full values left to right in float64), so
W_eta(floor) = ((−H + H)/H)·deta_dt = 0 exactly (signed zero possible, irrelevant to every comparison) and
W_fixed(floor) = float32(W_merc(floor)), the raw W there. On record 0 that raw W is 0 at every floor, so all 121,997
floor values of the golden are 0 (P1-T2). Below the floor (k > mbathy_raw) depthw_ps is NaN, and on land columns
(mbathy_raw = 0) H_bottom = 0 and deta_dt is NaN, so W_eta and W_fixed are **NaN** there (NaN operands or 0/0), as
written; the golden keeps them NaN (1,662,548 points in W_fixed and in W_eta on record 0; deta_dt NaN at 23,473 land
columns), and every comparison with it is made at wet points only. The P1-T1c statement that the floor value is
−((H − depthw[mbathy]) / H)·deta_dt ≠ 0 described a z the notebook does not use and is withdrawn (D-045). Two
different objects, two different gates:
- Fix_W as written (`fixw_reproduce`, oracle reproduction): compared with the golden only at wet W points
  k < mbathy_raw (including k = 0); the floor values k = mbathy_raw are reported (results JSON: count of non-zero
  floor values, median / max |value|), **not gated** (D-042; 0 non-zero on record 0 as found; tolerances P1.G1.4
  fixw_reproduction_day, P4b.G1.4b); the NaN points (k > mbathy_raw, land columns) are outside the compared set.
- The fork (`surface_fix`, `w_at_seam`): the intended behaviour is W = 0 at the true floor including partial cells.
  The fork uses the true column depth H = zw[nlev−1] + e3b (partial bottom cell from the derived mesh) and d = H at
  interface nlev (W6), so its seam W is exactly 0 at the true floor and below in every option (W1, W5); gated by
  tolerances P1.G1.4 surface_and_floor_zero (abs 0) and consistent with P1.G1.4 correction_linear (the line is 0 at
  d = H).

### v1.6 Partial cells (row 6)

Written 2026-11-21 (P1-T1a), reason D-026, D-003; D-031. Contract v1, approved 2026-11-21 (D-042); row P6 added
2026-11-21 (P1-T1e, reason D-046: the fixture holds KELP's values at land, frame and below-floor points and G1.1 gates
every point, so the rule must be in the contract). Sources: _vertical.py:74-115; _mesh.py:57-69, 162-168, 212-238;
reader.py:419-444, 739-745.

| # | Convention | Statement (sign, units) | Cell-level test idea |
|---|---|---|---|
| P1 | Source (no fork-side adapter) | The fork reads the derived mesh file `~/data/derived/p0/mesh/PSY4V3R1_peru_mesh_mask.nc` (section 4; made by tools/make_kelp_mesh.py, run by the data-clerk, D-003). There is **no mesh adapter in src/** in Phase 1: the conversion layer reads e3t_0, e3u_0, e3v_0, e3t_1d, mbathy, tmask, e1t, e2t, e2u, e1v, glamf, gphif from that file and never the raw GLORYS mbathy / e3t_ps. Common mode (RISKS.md R-001): the oracle (KELP) and the fork read the same adapter output, so an adapter error is invisible to G1.1; G0.5b (independent formulas) stays the only independent check and must keep passing. | test_g11_cell_volumes opens only the derived mesh (asserts the raw zgr path is never opened, by monkeypatching the opener). |
| P2 | Compact partial levels | The fork reproduces KELP's compact form, not the raw 3-D e3*_0: per face one partial level kb = the first k with abs(e3 − Δzw[k]) > 1e-4·Δzw[k] (−1 if none) and its thickness (`_partial_level`), and per cell kb = nlev − 1 with thickness e3b = e3t_0[nlev−1]; the 3-D thicknesses are then the reference layers Δzw with level kb replaced (`nemo_cgrid_thickness`). Where the zps rule holds (checked by KELP and G0.5b), this equals e3u_0 / e3v_0 / e3t_0 at wet levels. Units m, float64. | fork e3u, e3v, e3t == fixture at every point of the partial_bottom and rule4 subsets (abs 0). |
| P3 | Fluxes | flux_u = (u·e2u)·e3u, flux_v = (v·e1v)·e3v, float64, m³/s, in this order, positive towards +i / +j; e2u / e1v are the model face widths (both present in the derived mesh, so KELP uses the model's own continuity, _mesh.py:48-52). | G1.1 face_fluxes. |
| P4 | Volumes | volume = area·e3t, area = e1t·e2t (one float64 product each), m³; the partial bottom cell has its own thickness ("shrunk", v1.3 V4). | G1.1 cell_volumes; at a partial-bottom cell volume < area·Δzw[nlev−1]. |
| P5 | Levels | nlev (KELP's nlev raster) = derived mbathy at wet element cells, 0 on land, on R and on the frame row/column. Face levels use the full derived mbathy (frame included), v1.1 H6. | fork nlev == fixture nlev; fork face levels == fixture face levels. |
| P6 | Values at every point, incl. land, frame and below the floor (added 2026-11-21, P1-T1e, reason D-046) | Notation: mb = the derived mbathy of the mesh file (= tmask.sum over k, KELP reader's `nlev`, reader.py:423; full raster, frame included, 0 on land and on R); nlev = P5's raster (0 on the frame although mb may be > 0 there); Δzw[k] = zw[k+1] − zw[k] (np.diff of v1.3 V1's zw, float64; equals e3t_1d[k] only to rounding). All m, float64, (ny, nx) or (K, ny, nx). **e3b** (reader.py:433-435, _mesh.py:164-166): e3b[j, i] = e3t_0[mb−1, j, i] wherever mb ≥ 1, **including the frame row/column** (where nlev = 0; e.g. P1-T3's e3b = 249.65 at (0, 0)); e3b = 0.0 where mb = 0 (land, R). **e3t** (`nemo_cgrid_thickness(zw, where(nlev > 0, nlev − 1, −1), e3b)`, _vertical.py:91-115): e3t[k, j, i] = Δzw[k] at every point, except e3t[nlev−1, j, i] = e3b[j, i] at cells with nlev ≥ 1 (no tolerance test: the cell's kb is always nlev − 1, so a full bottom cell carries e3t_0[nlev−1] bit for bit, not Δzw); so land, R, the frame (despite its e3b) and every level k ≥ nlev hold Δzw[k]. **volume** = area·e3t at every point (area = e1t·e2t everywhere, so land / below-floor volumes are area·Δzw[k] > 0). **e3u** (`_partial_level`, _vertical.py:74-88, then `nemo_cgrid_thickness`): per face (j, i), every face incl. land faces, the frame and the last column, independent of the face level: kbu = the first k in 0..K−1 with abs(e3u_0[k, j, i] − Δzw[k]) > 1e-4·Δzw[k] (float64, as written), −1 if none; e3u[k, j, i] = Δzw[k] for k ≠ kbu and e3u_0[kbu, j, i] at k = kbu (kbu ≥ 0). Consequences: a land face (face level 0) next to a wet partial cell carries that cell's partial thickness at kbu (the min rule of section 4 picks it); a face whose e3u_0 is within 1e-4 of Δzw at every level (land columns, where e3t_0 = e3t_1d, section 5 row 4; full bottom cells) is Δzw[k] at every level. **e3v**: the same with e3v_0 and kbv. | fork e3b, e3t, e3u, e3v, volume == fixture at every point (G1.1 cell_volumes, abs 0, the wet / land-or-below-floor split reported); at (0, 0): e3b == e3t_0[mb−1, 0, 0] ≠ 0 while nlev == 0 and e3t[:, 0, 0] == Δzw; at an R cell: e3b == 0.0, e3t == Δzw; at a land U face west of a partial wet cell: e3u[kbu] == e3u_0[kbu] < Δzw[kbu]. |

### v1.7 Land decoding (audit I1-1)

Written 2026-11-21 (P1-T1a), reason audit I1-1, D-026; D-031. Contract v1, approved 2026-11-21 (D-042); L1 and L3
amended 2026-11-21 (P1-T1e, reason D-046: open north-edge faces; T/W wet-point refusal from Phase 2). L3 amended and
row L5 added 2026-11-22 (P2-T1a, reason D-048 item 5 / audit I2-2: the north-edge exception is V-only, stated per face
class; audit I1-1: stale sentence on the count; audit I6-1: packed forcing refused); contract v1, approved 2026-11-22
(D-052; mark changed by P2-T1c). Sources:
_layout.py:209-211; _mesh.py:217-224; reader.py:187-207; tests/contract/p0lib.py:360-367 (decode_fill); tolerances
P0.G0.5 forcing_kelp nan_rule. Corrects C7/C8 and _common.md ("land already NaN"), which hold for U and V only.

| # | Convention | Statement (sign, units) | Cell-level test idea |
|---|---|---|---|
| L1 | U, V | vozocrtx / vomecrty mark land as NaN (no fill value). Decoding: NaN → land → 0.0 (as KELP, _layout.py:211), then 0.0 on every face at k ≥ its face level (derived mask; this also zeroes the finite raw values on E_U / E_V). A value equal to 9.96921e36 in U or V is an error. A NaN at a derived wet face (k < face level) is refused by L3, except on the open north edge V[:, ny−1, :], where it becomes 0.0 and is counted (L3; amended 2026-11-21, P1-T1e, reason D-046). | Raw grid_U record 0 holds no 9.96921e36; at a raw-NaN face fork u == 0.0; at an E_U point fork u == 0.0 while raw is finite. |
| L2 | T, S, W | votemper, vosaline and vovecrtz mark land with the NetCDF float32 default fill 9.96921e36 (NC_FILL_FLOAT = 9.969209968386869e36), not NaN. Whether xarray masks it depends on the _FillValue attribute, which the human's fix_fill_attrs.py edited; the conversion therefore never relies on xarray masking: it opens with mask_and_scale=False and decodes value == float32(_FillValue) if the attribute exists, else value == float32(NC_FILL_FLOAT), and NaN, as land (same rule as p0lib.decode_fill, plus the default fill). T, S: NaN at derived land T points (incl. R and the frame), as KELP (reader.py:767-772). W: land → 0.0, then 0.0 at k ≥ nlev (v1.5 W1, W3). | Synthetic [fill, NaN, 1.0] → [NaN, NaN, 1.0] for kind T and W; the number of fill values in raw T record 0 on the crop equals the raw-land T count (k ≥ mbathy_raw). |
| L3 | Refusal | Any ±inf, any non-fill value with abs > 1e30, or a land marker at a derived wet point (T: k < nlev at an element cell; U/V: k < face level; W: k < nlev), raises ValueError naming variable, record and (k, j, i). Finite raw values at derived land points (the rule-4 sets E_T, E_U, E_V) are allowed and masked. **Open north edge (amended 2026-11-21, P1-T1e, reason D-046)**: the faces V[k, ny−1, i] (north faces of the last row; their outer neighbour T(ny, i) lies outside the crop) have face level mb[ny−1, i] (mb = derived mbathy, v1.6 P6), the cell's own level (H6), but GLORYS's vmask also uses the outer neighbour, so the raw file holds NaN there at min(mb[ny−1, i], mb_outer) ≤ k < mb[ny−1, i] wherever the outer cell is shallower. There, and only there, a raw **NaN** at k < face_levels_v[ny−1, i] is decoded to 0.0 as KELP does (_layout.py:211; _read_raster keeps the 0.0) and counted, not raised, in `face_velocities` and `face_velocities_from_sgrid` alike; the fill value, a non-fill |value| > 1e30 and ±inf at these faces are refused as everywhere. P1-T3 found 42 such points in 33 columns on W10 records 0 and 10. The count per record goes to the results "extra" (key `north_edge_nan_to_zero`, informative, not gated); it is a property of the raw record and face_levels_v, so the conversion suite computes it itself and `face_velocities` keeps its signature (recorded by tests/contract/conversion/test_g11_land_decoding.py::test_north_edge_nan_to_zero_count_recorded, added in P1-T3b; text updated 2026-11-22, P2-T1a, reason audit I1-1; was "the Phase 1 suite is frozen and does not record it yet; it is added at the next authorized change of the conversion suite"). **Scope of the exception, per face class (stated 2026-11-22, P2-T1a, reason D-048 item 5 / audit I2-2; contract v1, approved 2026-11-22, D-052)**: it applies to the array **V (vomecrty) at row j = ny − 1 only**, at every column 0 ≤ i ≤ nx − 1 with k < face_levels_v[ny − 1, i], and to a raw NaN only. It does **not** apply to: U[:, ny − 1, :] (the last row of U: both neighbour cells are in the crop), V[:, 0, :] (the first row = frame faces), U[:, :, 0] (the frame column), V[:, j, :] and U[:, j, :] for every j < ny − 1 (interior), U[:, :, nx − 1] and V[:, :, nx − 1] (the last column, face level 0 by rule 4, so no wet face exists there and no case can be planted). At every wet face of these classes (k < face level) a raw NaN raises ValueError naming variable, record and (k, j, i), in `face_velocities` and `face_velocities_from_sgrid` alike. Other edge face classes under H6: the east faces of the last column U[:, :, nx−1] also have their outer neighbour outside the crop (and outside the forcing box), but rule 4 makes the last column land, so face_levels_u[:, nx−1] = 0 and no point k < face level exists: no exception there. The frame faces U[:, :, 0], V[:, 0, :] and every interior face have both neighbour cells in the crop, and their face level min(mb, mb) is GLORYS's own mask (the derived mbathy differs from the raw one only on R, whose faces have level 0), so L3 applies unchanged; V[:, ny−1, nx−1] has level 0. Every other L3 case is unchanged. **T/S/W wet points (added 2026-11-21, P1-T1e, reason D-046)**: no Phase 1 interface holds both the T/S/W values and the mesh (`decode_land` takes no mesh; `fixw_reproduce` and `w_at_seam` take W already decoded), so the T/S (k < nlev at an element cell) and W (k < nlev) parts of the refusal are exercised from Phase 2, where the reader of T/S/W with the mesh is in scope (the Phase 2 contract step names the function and its test). No Phase 1 test plants a marker at a wet T or W point; Phase 1 tests the U/V part and the value checks of `decode_land`. | A planted 1e31 or a NaN at a wet interior face in a scratch copy raises; E_T values pass; the unedited W10 V records 0 and 10 do not raise, and the fork v at their north-edge NaN points is 0.0 == fixture; a planted 1e31 at V[k, ny−1, i] with k < face level still raises; the count `north_edge_nan_to_zero` per record is recorded (test_g11_land_decoding.py, P1-T3b; amended 2026-11-22, P2-T1a, audit I1-1). From Phase 2: a NaN or the fill at a wet T or W point raises. V-only (added 2026-11-22, P2-T1a, audit I2-2; tolerances P2a.G1.1a north_edge_exception_v_only): a planted NaN at a wet face (k < face level) of U[:, ny−1, i], V[:, 0, i] and U[:, j, 0] raises, for `face_velocities` and `face_velocities_from_sgrid`, while a planted NaN at V[k, ny−1, i], k < face level, gives v == 0.0 and raises the count by one; face_levels_u[:, nx−1] == 0 and face_levels_v[:, nx−1] == 0 (precondition for the last column). |
| L4 | Fix_W input | Fix_W cell 12 (`vovecrtz.fillna(0)`) assumes land is NaN. The Fix_W golden is computed on W decoded by L2 first (OPEN-5); without decoding the fill would enter deta_dt and W_eta on land columns. With decoding, the golden's W_fixed and W_eta are NaN below the floor (k > mbathy_raw) and on land columns, and deta_dt is NaN on land columns, as the notebook computes them (z = −depthw_ps NaN, or H_bottom = 0 giving 0/0; kept, not zeroed); W_merc has no NaN (cell 12). Comparisons with the golden are made at wet points k < mbathy_raw only (amended 2026-11-21, P1-T1d, reason D-045: states the golden's NaN, which a "no NaN in any fixture array" check would wrongly reject). | The golden PROVENANCE states the decoding; the golden has no value > 1e30 and no inf; its NaN in W_fixed / W_eta lie exactly at k > mbathy_raw or mbathy_raw = 0 (P1-T2 self-check). |
| L5 | Packed or non-float forcing (added 2026-11-22, P2-T1a, reason audit I6-1 / D-048 item 5; contract v1, approved 2026-11-22, D-052) | The fork reads raw forcing with masking and scaling off (L2: mask_and_scale=False / set_auto_maskandscale(False)), so a **packed** variable (integer dtype with scale_factor / add_offset, CF packing) would be read as raw integers. It is **refused, never read unscaled and never unpacked by the fork**. Rule, for every raw forcing variable (vozocrtx, vomecrty, votemper, vosaline, vovecrtz): (a) the stored dtype must be float32 or float64; any other dtype (int8/16/32/64, uint*, float16) is refused; (b) an attribute `scale_factor` with a value other than 1.0, or `add_offset` with a value other than 0.0, is refused, whatever the dtype (identity values change nothing and are accepted; the values are then bit-identical to the file without them). The check is made on the variable's attributes and, for an xarray object, also on its `.encoding` (a dataset opened with decoding on moves them there and has already unpacked the values; that source is refused too, so the file path and the SGRID path refuse the same inputs). Which functions refuse: `decode_land` (it sees values and dtype only): (a) on its `values` argument, for every kind; `face_velocities`: (a) and (b) on vozocrtx / vomecrty of both files, before any value is used; `face_velocities_from_sgrid`: (a) and (b) on the dataset's U and V (attrs and encoding); from Phase 2 the reader of T/S/W with the mesh (named by the Phase 2 contract step) applies (a) and (b) to votemper, vosaline, vovecrtz. Exception: ValueError, message containing the word "packed", the variable name (`decode_land`: the kind) and the offending dtype or attribute name with its value; no partial result. Units unchanged (m/s, °C, PSU). | tolerances P2a.G1.1a packed_forcing_refusal: decode_land on int16, uint16, int32 and float16 arrays raises for each kind T, S, U, V, W (float32 and float64 accepted, dtype kept); on scratch copies of a W10 grid_U / grid_V record: CF int16 packing, float32 with scale_factor = 2.0, float32 with add_offset = 1.0, int16 without attributes → `face_velocities` raises ValueError naming the variable; scale_factor = 1.0 with add_offset = 0.0 is accepted and equals the unedited result bitwise; the packed copy through nemo_to_sgrid, opened with decoding on and off → `face_velocities_from_sgrid` raises. |

### v1.8 Phase 1 interfaces

Written 2026-11-21 (P1-T1a), reason D-026. Contract v1, approved 2026-11-21 (D-042); the docstrings of
`column_depth`, `interface_depth`, `surface_fix`, `fixw_reproduce` and `w_at_seam` amended 2026-11-21 (P1-T1c, reason
D-042 OPEN-4: true floor; no signature changed); `fixw_reproduce` signature changed (depthw (50,) replaced by
depthw_ps (50, ny, nx)), new stub `fixw_depthw_ps`, docstring of `fixw_h_bottom` amended 2026-11-21 (P1-T1d, reason
D-045: Fix_W's z is −depthw_ps; sum order sequential as found). Implementation module per file and the binding rule
added 2026-11-21 (P1-T1e, reason D-046; human 2026-11-21: "record the chosen module names in MERGE_SPEC"); docstrings
of `w_from_continuity`, `face_velocities`, `face_velocities_from_sgrid`, `decode_land`, `cell_volumes` and
`ConvertedMesh` amended in the same change (v1.5 W2, v1.6 P6, v1.7 L3; no signature changed). Docstrings of
`WSource`, `WSurface`, `w_from_continuity`, `column_depth`, `interface_depth`, `surface_fix`, `w_at_seam`, the
gpu module docstring, `decode_land`, `face_velocities` and `face_velocities_from_sgrid` amended 2026-11-22 (P2-T1a,
reason D-048 / audit I2-1, I2-2, I6-1, I6-2, I8-2: production default, W9 dtype refusal, W11, L3 V-only, L5 packed
refusal, decode_land dependency of the W tests; contract v1, approved 2026-11-22, D-052); no signature, no
`_CONTRACT_NAMES` entry and no new stub. Status marks of those docstrings changed 2026-11-22 (P2-T1c, reason D-052;
`WSource` / `WSurface` also name the unset-config case of v1.25 C1); no signature changed. Stubs only
(signatures, shapes, dtypes, units, `raise NotImplementedError`) plus the binding block at the end of each file; no
`__init__.py` yet (the guard allows the architect interfaces.py only; the directories import as namespace
subpackages; engineers add `__init__.py` in BUILD, rule below).

| File | Owner | Implementation module (added P1-T1e, D-046) | Contents | Gate |
|---|---|---|---|---|
| src/parcels/kelp/interfaces.py | integration-engineer | src/parcels/kelp/_conversion.py (`parcels.kelp._conversion`), integration-engineer | `KelpLayout`, `ConvertedMesh`, `detect_layout`, `convert_mesh` (derived mesh → KELP-layout statics), `kelp_elem_to_sgrid_cell` / `sgrid_cell_to_kelp_elem` (v1.1 H3), `decode_land` (v1.7), `face_velocities` (files → u, v), `face_velocities_from_sgrid` (nemo_to_sgrid dataset → u, v, v1.2), `face_fluxes`, `cell_volumes` (v1.6) | G1.1 |
| src/parcels/gpu/interfaces.py | numerics-engineer | src/parcels/gpu/_wfield.py (`parcels.gpu._wfield`), numerics-engineer | `WSource`, `WSurface` (v1.5 W8), `KelpReaderFixture` + `load_kelp_reader_fixture` (v1.9 format), `w_from_continuity` (W2), `column_depth`, `interface_depth` (W6), `surface_fix` (W5), `fixw_h_bottom` (Fix_W cells 4-6 on mbathy_raw), `fixw_depthw_ps` (Fix_W cells 4-5 on mbathy_raw, W6; added P1-T1d, D-045), `fixw_reproduce` (Fix_W cells 7, 10, 12-14, 18, W6; was "cells 10-19"; takes depthw_ps since P1-T1d, D-045), `w_at_seam` (W3, W4) | G1.4, G1.4b; G1.3 input |

Implementation modules and binding (added 2026-11-21, P1-T1e, reason D-046). The frozen Phase 1 tests import the
interfaces modules and call the contract names on them (`pytest.importorskip("parcels.kelp.interfaces")`,
`ki.face_fluxes(...)`), and engineers may not edit interfaces.py. So each interfaces.py ends with a binding block
(written by the architect, part of the contract):
1. The contract names of a file are the explicit tuple `_CONTRACT_NAMES` in it: exactly the classes and functions of
   the "Contents" column (kelp: 11 names; gpu: 12 names). Module constants and type aliases (`NC_FILL_FLOAT32`,
   `F64`, `F32`, `I32`, `I64`) are not bound; they keep the interfaces file's values.
2. If the implementation module does not exist (`importlib.util.find_spec` returns None), nothing happens: the stubs
   stay and the tests fail with NotImplementedError.
3. If it exists, it is imported **unguarded**: any error raised while importing it propagates (never masked, never
   turned into the stubs).
4. Every contract name must be defined by the implementation module, else ImportError naming the missing names. A
   bound object must not be the stub itself (the implementation must not import its interfaces module, which would
   make the import order-dependent; it defines the classes and functions itself, sharing helpers through other
   private modules if needed). Each implementation object must match its stub, else ImportError: a function has the
   same parameter names, kinds and defaults (a Numba dispatcher is checked through `py_func`); a dataclass is a
   dataclass with the same field names in the same order, the same defaults and the same `frozen` flag, and carries every public
   attribute of the stub (e.g. `KelpLayout.pad_cols`, `shape`, `c0`, `ni`); an enum has the same members (name and
   value) in the same order.
5. Then every contract name in interfaces is rebound to the implementation object. Names the implementation defines
   beyond the list are not reachable through interfaces, so no contract name is added or removed silently; adding or
   removing a contract name is a contract amendment (architect) that edits `_CONTRACT_NAMES` and the stubs together.
`__init__.py`: the engineers add src/parcels/kelp/__init__.py and src/parcels/gpu/__init__.py in BUILD (integration-
engineer and numerics-engineer respectively); until then the namespace subpackages work. Each `__init__.py` is empty
or imports only `.interfaces`; it never imports the implementation module directly and never imports `kelp` (v1.18
PK3). The implementation modules are CPU NumPy references in Phase 1 (all G1 gates gpu: false). A module-level skip
caused by an ImportError of the binding (`pytest.importorskip` catches ImportError) leaves the suite's expected ids
uncollected, which check.py reports as "missing", so the gate fails; it is never a pass.

Path reason: `parcels.kelp` is the data side of the seam (Parcels/SGRID → KELP raster); `parcels.gpu` is the
numerics side, which later holds the kernels. Neither imports the `kelp` package (KELP is reached through fixtures
only). Phase 1 implements CPU NumPy references; all G1 gates have gpu: false.

### v1.9 Phase 1 fixtures (oracle-keeper)

Written 2026-11-21 (P1-T1a), reason D-026 (the W task starts from oracle arrays, ORCHESTRA.md Phase 1). Contract v1,
approved 2026-11-21 (D-042); fixtures approved by the conductor's sanity check (D-043). Produced in
the oracle env via `orchestra/bin/run-oracle`, listed in the golden manifest, each directory with a PROVENANCE.json
(inputs with sha256 from ~/data/derived/p0/MANIFEST.sha256 and ~/data/raw/README.md, KELP version, script path and
git commit, env versions, created_utc). Dataset: the Peru crop; window W10. npz files are written with `np.savez`
(uncompressed, fast load within the 60 s suite limit). Estimated size about 1 GB in total (about 60 MB per
(K, ny, nx) float64 array).

```
~/data/golden/p1/
  kelp_reader/PROVENANCE.json
  kelp_reader/static.npz    e2u, e1v, area (ny, nx) f8; nlev (ny, nx) i4 (KELP _nemo_cgrid_nlev_raster);
                            face_levels_U, face_levels_V (ny, nx) i4; zw (K+1,) f8; e3b (ny, nx) f8;
                            kbu, kbv (ny*nx,) i4 and e3u_c, e3v_c (ny*nx,) f8 (KELP compact partial levels);
                            e3u, e3v, e3t (K, ny, nx) f8 (nemo_cgrid_thickness; e3t with kb = nlev-1, e3 = e3b);
                            volume (K, ny, nx) f8 = area * e3t; elem_ji (n_wet, 2) i8 (wet part); n_wet () i8;
                            F0..F3_lon/_lat (n_wet,) f8 (SW, SE, NE, NW corners); shape (2,) i8;
                            info (JSON str: layout_label, KELP version, constants METERS_PER_DEG_LAT, DEG2RAD)
  kelp_reader/rec000.npz    record () i8; u, v (K, ny, nx) f8 (KELP _read_raster with face_levels, cast to the
  kelp_reader/rec010.npz    velocity dtype and back, reader.py:733-738); flux_u, flux_v (K, ny, nx) f8 = u*e2u*e3u,
                            v*e1v*e3v (KELP's expression); w_cont (K+1, ny, nx) f8 (nemo_cgrid_w_from_continuity);
                            w_vd (K+1, ny, nx) f4 (the VelocityField w); info (JSON str)
  fixw/PROVENANCE.json      states: Fix_W cells used, the z coordinate used in cell 13 (OPEN-4; found: z = -depthw_ps,
                            D-045), fill decoding (OPEN-5)
  fixw/fixw_20131001_peru.nc   NETCDF4, dims (depthw = 50, y, x) on the Peru crop slice, raw W record 0
                            (2013-10-01 12:00): W_fixed f4 (cells 14, 18-19, positive up, the notebook's output
                            variable name recorded in attrs), W_merc f4, W_eta f8, deta_dt f4 (y, x),
                            H_bottom f8 (y, x), depthw f8 (depthw), mbathy_raw i2 (y, x), x/y 1-based global.
                            depthw is the W file's 1-D coordinate, NOT the z of cell 13; depthw_ps is not stored
                            (the fork computes it with fixw_depthw_ps). W_fixed, W_eta NaN at k > mbathy_raw and
                            on land columns, deta_dt NaN on land columns, as written (v1.7 L4). (P1-T1d, D-045)
  fixw/W_2013-10fc_peru.nc  the same for all 31 M31 records (G1.4b; due after the Phase 4 gate, D-027)
```

Velocity dtype (note added 2026-11-21, P1-T1d, reason D-045, P1-T2 observation): "the velocity dtype" of w_vd (f4)
is that of KELP's reader with `velocity_float32=True`, which is not KELP's default; u, v (and so flux_u, flux_v) and
w_cont are identical to those of the default (float64) reader used by the p0 golden, because u, v are float32 file
values either way and w_cont is the float64 intermediate (P1-T2: u, v, w_cont equal bit for bit). No test or
tolerance changes with this note.

How the KELP arrays are made: the script loads the mesh with `NemoReader.load_mesh` (cgrid, shrunk, as
kelp_dump.py), opens the W10 crop with `open_dataset` (Fdrift3D), and reproduces `_read_nemo_cgrid_3d`'s steps with
KELP's own functions (`_read_raster`, `nemo_cgrid_thickness`, `nemo_cgrid_w_from_continuity`) to keep the float64
intermediates; it asserts that its w cast to the velocity dtype equals `read_velocities(...).w` bit for bit, and u, v
likewise (else it stops: the fixture would not be KELP's). Fix_W arrays: the formulas of cells 7, 10, 12-14 and
18-19 run by the oracle-keeper (alongside oracle/fixw_mesh.py, cells 3-6, for depthw_ps and H_bottom on the raw
mbathy; amended 2026-11-21, P1-T1d, reason D-045: was "for H_bottom" only) on the raw W_2013-10.nc box, decoded per
v1.7 L2, then sliced to the Peru crop (the fix is per column, so slicing before or after is identical). GLORYS W for G1.3 is
the existing derived crop forcing/w10/..._grid_W.nc (no new fixture).

### v1.10 Left to part B

Written 2026-11-21 (P1-T1a), reason D-026; contract v1, approved 2026-11-21 (D-042). All items below are decided in
part B (v1.12-v1.21) except those v1.21 leaves to the Phase 2 contract step. Not decided here: status codes (incl. R-007; the dry ring of v1.1 H5 and
the open edges of H6 need rows there), particle storage (must carry z in metres, v1.3 V3, unless OPEN-8 goes the
other way), identity, RNG, time (incl. I6-1), package identity, memory budget, **GPU math mode** (fastmath, FMA
contraction, transcendental functions; it decides whether the GPU W of `w_from_continuity` and `surface_fix` can be
bit-identical to the CPU reference: the reverse cumsum and the (H − d)/H·w(0) product are FMA-contractible), plan
items 3, 4, 6, and the G2.1 metrics. Tracer placement for Phase 2 (v1.2 note 1) is also left open.

## Contract v1 (seam rows)

contract v1 part B, 2026-11-21, P1-T1b architect. Reason: D-026 (contract v1 in two sessions; this part covers the
ORCHESTRA.md section 6 rows status codes, particle storage, particle identity, RNG, time, GPU math mode, package
identity, memory budget, and plan items 1 (as a metric), 3, 4, 6). Status of every subsection: **contract v1,
approved 2026-11-21 (D-042)** (amended 2026-11-21, P1-T1c, reason D-042: was "draft, pending human (checkpoint 1)").
Decisions D-033..D-041 (DECISIONS.md, approved 2026-11-21, D-042). Builds on part A (v1.0-v1.10), which it does not
change. Nothing here changes a Phase 0 or Phase 1 gate or tolerance.

### v1.11 Open items (part B)

Written 2026-11-21 (P1-T1b); resolved 2026-11-21 by the human at checkpoint 1 (D-042), column "Resolution" added
2026-11-21 (P1-T1c, reason D-042). Numbering continues part A's v1.0. The columns "Options" and "Recommended" are
kept as the record of the question (for OPEN-14 they are the only place the rejected alternatives are kept); the
normative text of v1.12-v1.21 and the P2/P4 tolerances follows the "Resolution" column.

| OPEN | Question | Options | Recommended | Resolution (human, 2026-11-21, D-042) |
|---|---|---|---|---|
| OPEN-12 | After S2/S3 (OUTSIDE), v1.12 | (a) KELP semantics: no exception, frozen in its slot, written with its codes; `state` 51/60 visible to a following user recovery kernel for that step; (b) stock Parcels: unhandled 51/60 raises | (a): G3.2b requires KELP's status counts; (b) would abort runs KELP completes | (a), as recommended |
| OPEN-13 | Spatial dtype with Parcels' float32 default `Particle`, v1.13 | (a) KELP path SoA always float64; pclass dtype only for Parcels-visible arrays and output; (b) refuse float32 pclass | (a): keeps G2.3 (only the kernel name differs) and G2.1 precision | (a), as recommended |
| OPEN-14 | GPU math mode, v1.17 | (A) fastmath off, FMA contraction off (proved by probe and PTX scan), IEEE div/sqrt, libdevice transcendentals; G4.1 tolerance, W field and RNG hash/uniforms exact, G4.2 reruns exact; (B) as (A) plus fork-owned cos/log/sin on both fork builds: G4.1 exact, G2.1 per-step loses exactness vs KELP; (C) fastmath on | (A): keeps the fork CPU bit-compatible with KELP (the oracle) and still gates every transcendental-free part exactly. Must be decided before Phase 4 tests are frozen | **(A)** is the contract: fastmath off; FMA contraction off on the GPU, proven by the probe kernel and a PTX scan for fma/mad; IEEE div/sqrt; standard libdevice transcendentals. (B) and (C) are not part of the contract. Revisit only in tuning (Phase 8), by a new DECISIONS entry |
| OPEN-15 | G2.1 edge sets (edge_surface, edge_bottom). D-020/D-021 (human) made them report-only for the golden context | (a) gate per-step separation and codes on the edge sets (fork vs KELP must agree there too), report their day-10 metrics; (b) report-only entirely; (c) gate day 10 as the main set | (a): surface clamp and partial bottom cells are where seam errors (s ownership, e3t) show; day-10 report-only respects D-020/D-021. Amends their "report-only" for per-step only: needs the human | (a), as recommended: amends D-020 / D-021 for per-step separation and codes on the edge sets only (stated in tolerances.yaml P2.G2.1) |
| OPEN-16 | Precision of the KELP golden positions used by G2.1 | (a) if ~/data/golden/p0/kelp stores lon/lat/z in float64, use it; if float32 (ulp ≈ 0.85 m in lon), the oracle-keeper re-produces a float64 G2.1 golden with the same config; (b) keep a float32 golden and add abs = 1 float32 ulp to the day-10 thresholds | (a): the thresholds of v1.20 item 6 are below float32 resolution | **Resolved** (conductor check): ~/data/golden/p0/kelp/w10_10k/kelp_traj.nc stores lon, lat, z as float64, so (a) applies with the existing golden; no new golden |
| OPEN-17 | Plan item 3, Phase 5 done-criterion | (a) Phase 5 gate = G5.1-G5.4; G5.5 deferred to Phase 8; G5.5-proxy R report (223 days on M31 cycled, reloaded from disk) in Phase 5; (b) G5.5 in Phase 5 with the real season (human supplies ~24 GB) | (a), unless the human can supply the data before Phase 5 tests are frozen | (a), as recommended (D-039) |
| OPEN-18 | Tracer placement (T, S, W on node dims after nemo_to_sgrid), v1.21 | (a) KELP path samples KELP's T-cell values; Parcels-API sampling unchanged (shift documented); (b) fork re-registers T, S, W on centre dims | (a); exact sampling rule in the Phase 2 contract step | (a), as recommended; exact rule in the Phase 2 contract step |
| OPEN-19 | Memory budget numbers, v1.19 | capacity margin 25 % (2.5 M slots), ring depth 4 (min 3), peak VRAM cap 4.5 GB of 6 GB | as proposed | As proposed (D-041) |
| OPEN-20 | Integer-second dt and step-aligned release times on the KELP path, v1.16 T3, T5 | (a) refuse otherwise in v1; (b) allow any float dt (clock exactness lost; accumulated vs multiplied clocks may differ) | (a): every oracle run uses dt = 1200 s and daily releases | (a), as recommended |

### v1.12 Status codes (row 7)

Written 2026-11-21 (P1-T1b); contract v1, approved 2026-11-21 (D-042); reason D-026, RISKS R-007; D-033. S9 and the
paragraph "R-007 edge point" amended / added 2026-11-22 (P2-T1d, reason D-053 item (3)). S5 and S8 test ideas
amended 2026-11-22 (P2-T1e, reason D-057 (1), (2)); "R-007 edge point" glamf dtype wording, clarification (D-054)
(P2-T1e). Rule "Sticky `failure_reason` and the ALIVE invariant" added 2026-11-22 (P2-T1f, clarification
(D-054)). S2 and S12: pointers to v1.35 R31 and v1.33 SL4 / SL12 added 2026-11-22 (P3-T1a, reason D-066 (4) and
ORCHESTRA G3.1; approved 2026-11-22 (D-073)). Sources: E/kelp/core/particles.py:18-60 (ParticleStatus, FailureReason);
E/kelp/numerics/nemo_cgrid.py:442-491 (3-D C-grid step); src/parcels/_core/statuscodes.py (StatusCode, AllParcelsErrorCodes); DECISIONS D-022.

Two stored codes per particle on the KELP path (v1.13): `kelp_status` (KELP ParticleStatus) and `failure_reason`
(KELP FailureReason, sticky). Parcels' `state` (int32, transient, not written) keeps its kernel-loop role and is
**derived** from the stored pair after each KELP step by this table; it is never the source of truth on the KELP path.

| # | Event (KELP 3-D C-grid step) | KELP ParticleStatus | KELP FailureReason | Parcels StatusCode on the KELP path | Position after the step | Cell-level test idea (G2.2 unless noted) |
|---|---|---|---|---|---|---|
| S1 | Normal step, start, all 4 RK4 stage points and end point inside a (wet or dry-ring) element | ALIVE 1 | NONE 0 | Success 0 (EndofLoop 1 internally, as stock Parcels) | new lon, lat, z | interior particle: (1, 0, 0) and position within tolerances P2.G2.1 per_step |
| S2 | A stage point 2..4 (or the start point) is in no element, so interpolation fails (`ok_n` false; nemo_cgrid.py:460-475) | OUTSIDE 3 | INTERPOLATION_FAILED 1 | ErrorInterpolation 51 | reverted to the step's start (lon, lat, z unchanged bit for bit) | particle 0.3 cell inside the open north edge moving north fast enough that stage 2 leaves: (3, 1, 51), position == start. A start position with a non-finite lon, lat or z is an S2 case of this row, without a search and without raising: v1.35 R31 (OPEN-31, D-066 (4); amended 2026-11-22, P3-T1a, reason D-066 (4) (OPEN-31 decided by the human): sentence added, nothing removed; approved 2026-11-22 (D-073)) |
| S3 | All stages inside, end point in no element (`domain_failed`) | OUTSIDE 3 | OUT_OF_BOUNDS 2 | ErrorOutOfBounds 60 | reverted to the step's start | particle whose stage points stay inside but whose end point crosses the open edge: (3, 2, 60) |
| S4 | Already OUTSIDE (sticky) | OUTSIDE 3 | unchanged | the code of S2/S3 is set once, in the step of the transition; later steps skip the particle (KELP `alive_mask`), its `state` stays Success | frozen | step 2 after S3: position, status and reason unchanged, kernel not evaluated for it |
| S5 | Surface: s0 + d < 0 | ALIVE 1 | NONE 0 (SURFACE_HIT 3 is reserved, never set) | Success 0; **ErrorThroughSurface 61 is never produced on the KELP path** | s clamped to 0 (z = 0), v1.3 V5 | particle within one step of the surface with upward w: z == 0.0 exactly, (1, 0, 0) (design rule v1.28 F-E S5; amended 2026-11-22, P2-T1e, reason D-057 (1), was "particle at 10 m with upward w": on W10 abs(w[0])·dt ≤ 0.57 m, P2-T2b) |
| S6 | Bottom: w = 0 at the floor (v1.5 W1), no clamp (v1.3 V5) | as the oracle (ALIVE expected) | NONE 0 (BOTTOM_HIT 4 reserved, never set) | Success 0 | as KELP | particle 1 m above the floor of a partial cell with downward w above it: codes and z equal the KELP fixture; z <= column depth H |
| S7 | Land, coast and dry ring (v1.1 H5): KELP's mesh has the wet elements plus ONE ring of dry zero-velocity elements; a point in a ring element is in the domain, its velocity is 0 | ALIVE 1 | NONE 0 | Success 0 | unchanged (zero velocity) | particle released in a ring element: position unchanged bit for bit after 3 steps, (1, 0, 0); a particle released deeper inland (no element) follows S2 at its first step (fixture decides) |
| S8 | Open raster edges (v1.1 H6): S, N, W edges open where wet, E edge a wall (rule 4) | exit through an open edge is S2 or S3; the E wall has zero normal flux, so no exit there | — | 51 or 60 | reverted | one designed particle per open edge (S, N, W) and one moving east at the rule-4 wall (stays ALIVE); an open edge with no outflow at a design depth is skipped at that depth and the skip recorded in the fixture (`info["skipped_edges"]`, v1.28 F-E), >= 1 S2 case per open edge still required (added 2026-11-22, P2-T1e, reason D-057 (2)) |
| S9 | Exact grid edge (R-007): lon or lat equal bit for bit to a node (glamf, gphif) value or on the segment between two nodes, incl. the R-007 edge point (x = glamf[:, 256] = −79.70833587646484, the column of P0-T6 run 2; latitude and depth by the rule "R-007 edge point" below the rules; amended 2026-11-22, P2-T1d, reason D-053, was "x = −79.708336 of P0-T6 run 2") | ALIVE 1 | NONE 0 | Success 0; **ErrorGridSearching 52 is never produced on the KELP path** | as KELP | particles on an element edge, on a node (4 elements meet) and at the R-007 edge point: same element chosen as KELP (`find_containing_elements`, tie-break pinned by the fixture), same codes and position after 3 steps |
| S10 | Not yet released (delayed release, v1.13 slot state PENDING) | NOT_RELEASED 4 | NONE 0 | not executed (no code set; Parcels' state stays Success) | frozen at its release position | particle with release at step 3: unchanged for steps 0-2, ALIVE from step 3 |
| S11 | BEACHED (reversible on other KELP paths) | BEACHED 2 | NONE 0 | Success 0 | — | not produced by `nemo_cgrid3d_step`; the fork never sets it in v1; a static test asserts no code path writes 2 |
| S12 | User kernel: `particle.state = StatusCode.Delete` (30), StopExecution 40/41, Repeat 20 | unchanged | unchanged | Parcels semantics unchanged (Delete frees the slot after the particle's final output, v1.13) | — | Phase 3 (G3.1): v1.33 SL4 (Delete, lazy free sweep) and SL12 (Repeat stock per user kernel, StopExecution refused, StopAllExecution ends the call; OPEN-39; amended 2026-11-22, P3-T1a, reason ORCHESTRA G3.1 (this cell said "Phase 3 (G3.1)"): pointer added, nothing removed; approved 2026-11-22 (D-073)) |
| S13 | Time outside the field interval (ErrorOutsideTimeInterval 70) | — | — | the KELP path checks the run window at setup and raises ValueError (as KELP `run_tracking` in stop mode, tracking.py:2676-2678); 70 remains for user-kernel sampling | — | a run whose end time lies after the last record is refused before the first step |

Rules.
- One to one: the pairs (ALIVE, NONE), (OUTSIDE, INTERPOLATION_FAILED), (OUTSIDE, OUT_OF_BOUNDS), (NOT_RELEASED, NONE),
  (BEACHED, NONE) are the only pairs the KELP path writes; each maps to exactly one Parcels state (Success, 51, 60,
  not executed, Success). Parcels codes 52 and 61 never occur on the KELP path; Parcels' own error exceptions
  (`AllParcelsErrorCodes`) are not raised by the KELP kernel.
- What happens after S2/S3 is OPEN-12 (a), approved 2026-11-21 (D-042): KELP semantics: no exception, the particle
  stays in its slot, frozen, written with its codes until the end of the run, so status counts equal KELP's (G3.2b);
  a user recovery kernel placed after the KELP kernel sees `state` 51/60 for that one step and may delete it. (Not
  adopted: (b) stock Parcels semantics, an unhandled 51/60 raises at the end of the step.)
- Reverse direction (G3.2b on the interior analytic case, and stock Parcels context reports): stock 60 ↔ (OUTSIDE,
  OUT_OF_BOUNDS); stock 51 ↔ (OUTSIDE, INTERPOLATION_FAILED); stock 61 and 52 have no KELP counterpart (stock 52 is
  R-007, not physics; stock 61 is the clamp S5).
- Sticky `failure_reason` and the ALIVE invariant (clarified 2026-11-22, P2-T1f, D-054; P2-B1 observation: the
  merged step writes the reason of a failing ALIVE particle unconditionally, as KELP, while the stub said "set only
  where it is NONE"). On the KELP path an ALIVE slot has `failure_reason` NONE at the start of every step:
  `release_into_soa` writes (NOT_RELEASED, NONE); `activate_pending` changes only the status (NOT_RELEASED → ALIVE);
  `kelp_rk4_step` writes a non-zero reason only together with ALIVE → OUTSIDE (S2, S3); nothing turns an OUTSIDE slot
  back into ALIVE; user kernels neither see nor write the KELP codes (v1.30 U1, U4); the reset of an unhandled 51 / 60
  to Success (v1.24 K5 (8)) changes Parcels' `state` only, never `kelp_status` or `failure_reason`; a RETIRED slot
  keeps its codes (v1.30 U6). "Sticky" therefore means: the reason is written once, in the step of the transition,
  and never changed afterwards, because the step does not evaluate a non-ALIVE slot (S4). Inside the step the reason
  of a particle that fails in that step is written unconditionally, as KELP (`_update_failure_reason`,
  E/kelp/numerics/integrators.py:143-167: a copy of the previous array overwritten under the step's failure masks);
  under the invariant this equals "set only where it is NONE" for every state the KELP path produces. A direct caller
  that passes an ALIVE slot with a non-zero reason (outside the invariant) gets KELP's behaviour: overwritten if the
  particle fails in that step, unchanged otherwise. No test or gate uses such a state.
- dtypes: `kelp_status` int8 (codes 1-4), `failure_reason` int8 (0-4, KELP "fits in int8"), Parcels `state` int32
  (unchanged). Output (Phase 3): both KELP codes are written (int8); Parcels' `state` is not (to_write=False, as stock).
  (Columns `kelp_status`, `failure_reason`, v1.39 O2, O9; amended 2026-11-22, P3-T1b, reason OPEN-41; approved
  2026-11-22 (D-073).)

R-007 edge point (added 2026-11-22, P2-T1d, reason D-053 item (3); used by S9, v1.28 F-S and F-E S9, tolerances
P2.G2.1 step_mesh and P2.G2.2 status_mapping). The latitude and depth of the P0-T6 run-2 particle (GridSearchingError
at 7.3 h) were **never recorded** (P2-T2 oracle-keeper report: no artifact stores them; the old 30-point release set
is superseded, D-020 / D-021); only its printed longitude −79.708336 is known. That value is
glamf[:, 256] = −79.70833587646484 of the derived mesh ~/data/derived/p0/mesh/PSY4V3R1_peru_mesh_mask.nc (0-based
F-node column 256, the same value in every row): the particle sat on a vertical element edge. The derived mesh
stores glamf (and gphif) as float64 (section 4, raw hgr values unchanged); the value is exact, −79.708336 is only
its shorter print (clarification (D-054), 2026-11-22, P2-T1e, P2-T2b observation; was "That value is the float32
glamf[:, 256]"). The point used instead
is designed by this reproducible rule, on that edge and on no node (all indices 0-based, ny = 390, nx = 373; T(j, i)
is the centre of KELP element (j, i), whose corners are F(j−1, i−1), F(j−1, i), F(j, i), F(j, i−1), v1.1):
- x = float64(glamf[0, 256]) = −79.70833587646484 degrees east. Self-check: glamf[j, 256] equals it bitwise for
  every row j (else the oracle-keeper stops and reports).
- Wet at 300 m: a T point (j, i) qualifies iff mbathy[j, i] ≥ 1 and its column depth H = zw[mbathy − 1] +
  e3t_0[mbathy − 1, j, i] (v1.5 W6, true floor; zw = [0, cumsum(e3t_1d)], float64) is > 300.0 m.
- Row: j* = the j with 3 ≤ j ≤ ny − 2 such that the four T points (j − 1, 256), (j − 1, 257), (j, 256), (j, 257)
  all qualify (so both elements sharing the edge segment F(j−1, 256)–F(j, 256), elements (j, 256) and (j, 257), and
  the four elements around its lower node F(j−1, 256) are wet at 300 m), and among those rows the one whose y(j)
  below is nearest to −10.0 degrees (smallest |y(j) + 10.0| in float64; a tie goes to the smaller j).
- y = y(j*) = (float64(gphif[j* − 1, 256]) + float64(gphif[j*, 256])) / 2.0 in float64: the midpoint of the edge
  segment. Exact (the sum of two float32 values of this size is exact in float64, the halving is exact) and strictly
  between the two node latitudes, so the point lies on the edge shared by elements (j*, 256) and (j*, 257), on no
  node and on no other edge; KELP's tie-break picks one of the two (pinned by the fixture's elem0 / probe_elem).
- z = 300.0 m (positive down).
- Node case: wanted, **without a new case** (the case counts of F-S and F-E are unchanged): one of the >= 3 S9
  node cases of F-E is the lower node of that edge, (x, float64(gphif[j* − 1, 256]), 300 m), where four wet
  elements meet; in F-S one of the >= 500 F-node probes is the same (lon, lat).
The oracle-keeper records j*, x, y (and the node latitude) in the fixtures' info. The rule exercises the same
exact-grid-line behaviour as the lost P0-T6 point (stock Parcels' search failed on an exact F column); the R-007
point in F-S is the pair (x, y), in F-E the triple (x, y, 300 m).

### v1.13 Particle storage (row 8)

Written 2026-11-21 (P1-T1b); contract v1, approved 2026-11-21 (D-042); reason D-026, D-032 (z in metres, OPEN-8);
D-034. Slot-transition bullet "Phase 3" added 2026-11-22 (P3-T1a, reason ORCHESTRA G3.1 / G3.3; approved
2026-11-22 (D-073)). Sources: E/kelp/core/particles.py:153-200 (ParticleState); src/parcels/_core/particle.py:123-175
(default Particle); src/parcels/_core/particleset.py:128-140, 193-229 (create, add). The layout is the same on the CPU
build (NumPy arrays, Phase 2) and the GPU build (device arrays, Phase 4), so one test checks both.

Device SoA: one contiguous 1-D array per field, length `capacity` (v1.19), indexed by slot `p`. No array of structs,
no per-particle Python objects in the hot path.

| # | Field | dtype | Units, sign | Meaning | Cell-level test idea |
|---|---|---|---|---|---|
| ST1 | `particle_id` | int64 | — | stable identity (v1.14); −1 in a FREE slot | after a release into slots {7, 3, 9}, ids are {n, n+1, n+2} in release order whatever the slots |
| ST2 | `lon`, `lat` | float64 | degrees east / north | position (Parcels `x`, `y`) | a KELP state loaded into the SoA and back is bit-identical |
| ST3 | `z` | float64 | m, positive down, 0 = rest surface | depth (Parcels `z`, attrs positive "down"); **not s** (v1.3 V3, OPEN-8) | after one step at rest in a zero field z is bit-identical |
| ST4 | `t_release` | float64 | s since the clock origin (v1.16) | release time; `release_step` = t_release / dt (exact integer, v1.16 T5) | a particle with t_release = 3·dt becomes ACTIVE at step 3 |
| ST5 | `kelp_status`, `failure_reason` | int8, int8 | codes of v1.12 | KELP pair (KELP stores status as int32; values identical, compared by value) | values ⊂ {1, 2, 3, 4} × {0, 1, 2} |
| ST6 | `slot_state` | uint8 | — | FREE 0, PENDING 1, ACTIVE 2, RETIRED 3 (below) | transition test below |
| ST7 | `elem` | int32 | — | containing-element hint (KELP `elem`, −1 unknown); a hint only: results must not depend on it | a run with every `elem` reset to −1 before each step equals the run with hints, bit for bit |
| ST8 | `state` | int32 | Parcels StatusCode | Parcels kernel-loop state, derived (v1.12) | — |
| ST9 | user variables | as declared | as declared | Parcels `Variable`s of the user's particle class, one array each | a user float32 variable keeps float32 |

Not stored on the device by default: u, v, w diagnostics (KELP's optional `u, v, w`, float64 m/s; written only if
the user asks), Parcels `dx, dy, dz` (unused on the KELP path), `nearest_node` (KELP recomputes it every step,
nemo_cgrid.py:449, so a carried value changes nothing).

Slot states and transitions (G3.1 "no particle moves in memory during a run"):
- FREE → PENDING: a release writes a new particle into a FREE slot (lowest free slot first; the choice of slot must
  not change any result, v1.14). PENDING → ACTIVE: at step `release_step` (KELP NOT_RELEASED → ALIVE).
- ACTIVE → RETIRED: the user deletes it (Delete 30), or its lifetime ends (Phase 3). An OUTSIDE particle stays ACTIVE
  under OPEN-12 (a) (written every output step, as KELP).
- RETIRED → FREE: after its final output record is written (Phase 3/5, asynchronous output). Only then may a release
  reuse the slot; `particle_id` is never reused.
- Particle data never moves between slots during a run. Compaction and sorting (Phase 4) build index lists over
  slots; they never permute the SoA.
- Phase 3 (amended 2026-11-22, P3-T1a, reason ORCHESTRA G3.1 / G3.3 (the bullets above defer the lifetime and
  RETIRED → FREE to Phase 3): pointer added, no rule above removed; approved 2026-11-22 (D-073)): the release write with its
  queue and one-day lookahead, the slot choice, the lazy RETIRED → FREE sweep, the capacity, `ParticleSet.add` on a
  KELP-path set, the lifetime (a user Delete kernel, no built-in lifetime) and the checkable form of "never moves" are
  v1.33 SL1-SL12 (OPEN-32..OPEN-35, OPEN-39); the slot layout across a restart is v1.34 CK2.

dtype rule (OPEN-13). Parcels' default `Particle` has float32 x, y, z (particle.py:178); KELP and the contract need
float64. (a, approved 2026-11-21, D-042) the KELP path stores lon, lat, z as float64 in its SoA whatever the user's
particle class; the class's spatial dtype applies only to the Parcels-visible arrays and to the output (float32 by
default, as stock Parcels), so a stock script runs unchanged (G2.3); G2.1 compares the float64 state, not the written
output. (Not adopted: (b) the KELP kernel refuses a float32 particle class; G2.3 would then need
`get_default_particle(np.float64)` in the script, which breaks "only the kernel name differs".) Precision note: float32 longitude in this box has an ulp of 2^-17 deg
≈ 0.85 m at the equator, coarser than every G2.1/G4.1 threshold.

### v1.14 Particle identity (row 9)

Written 2026-11-21 (P1-T1b); contract v1, approved 2026-11-21 (D-042); reason D-026; D-035. Paragraph "Pointer"
after the table added 2026-11-22 (P3-T1a, reason ORCHESTRA G3.1 / G3.3; approved 2026-11-22 (D-073)).
Sources: src/parcels/_core/particle.py:164-171 (particle_id int64, cf_role trajectory_id); particleset.py:221-226
(add offsets ids by max + 1); E/kelp/numerics/diffusion.py:203-215 (RNG key uses the particle index).

| # | Convention | Statement | Cell-level test idea |
|---|---|---|---|
| I1 | Identity | Each particle has one `particle_id` (int64, ≥ 0), Parcels' variable with attrs long_name "Unique identifier for each particle" and **cf_role "trajectory_id"**. It is assigned once at creation and never changes, never depends on the slot, and is never reused in a run (including after the slot is freed). | permute the slot assignment of a 10k set (seeded shuffle): every per-id result after 10 steps is bit-identical (G4.2 on the GPU, a CPU twin in Phase 3) |
| I2 | Assignment | Ids are 0, 1, 2, ... in creation order: within one release in the order of the release arrays, across releases cumulative (as `ParticleSet.add`: offset = max id + 1). A restart keeps ids (checkpoint, G3.3). | two daily releases of 3 particles give ids 0-2 and 3-5; after a restart the next release starts at 6 |
| I3 | KELP correspondence | KELP has no id: its particle index i (position in the ParticleState arrays) plays that role, and the KELP RNG keys on it. For every oracle comparison the fork's particle_id k is KELP's index k: the fork creates the golden release set in the golden's array order. | load the G2.1 release set: fork particle_id == arange(10000) and (lon, lat, z) at id k equal KELP's release_lon/lat/z[k] bit for bit |
| I4 | Output | The trajectory dimension of the output is indexed by particle_id (stock Parcels zarr layout, G3.2a); the output never exposes slots. (Amended 2026-11-22, P3-T1b, reason OPEN-40: stock 4.0.4.dev7 writes Parquet; read as v1.39 O14; approved 2026-11-22 (D-073).) | written trajectory ids == sorted ids of particles ever released |
| I5 | Keys | Every per-particle key (RNG, v1.15; sort keys, Phase 4) uses particle_id, never the slot index. Ids < 2^63, so the cast to uint64 for the RNG is exact. | static check: no RNG call site passes a slot index (grep plus a test that a slot-shuffled set draws identical numbers per id) |

Pointer (amended 2026-11-22, P3-T1a, reason ORCHESTRA G3.1 / G3.3 (I1 "never reused", I2 "a restart keeps ids"):
paragraph added, no row changed; approved 2026-11-22 (D-073)): after a set's first KELP-path
execute, `ParticleSet.add` offsets the added ids by the set's high-water mark (1 + the largest id ever assigned),
not by the current max + 1, so I1 "never reused" holds also after the highest-id particle was deleted (v1.33 SL6);
I2's "offset = max id + 1" is the stock rule and holds before the first KELP-path execute. The checkpoint keeps ids
and the high-water mark (I2 "a restart keeps ids"): v1.34 CK5.

### v1.15 RNG (row 10)

Written 2026-11-21 (P1-T1b); contract v1, approved 2026-11-21 (D-042); reason D-026 (ORCHESTRA row: "KELP's scheme,
unchanged"); D-035. Source: E/kelp/numerics/diffusion.py:153-257.

| # | Convention | Statement (types, units) | Cell-level test idea |
|---|---|---|---|
| G1 | Scheme | KELP's keyed SplitMix64 chain unchanged (`_splitmix64`, `_philox_uint64`): h = k0; h = sm(h ^ k1); h = sm(h ^ k2); h = sm(h ^ k3); h = sm(h ^ k4), with Vigna's constants 0x9E3779B97F4A7C15, 0xBF58476D1CE4E5B9, 0x94D049BB133111EB and shifts 30, 27, 31, all in uint64 with wrap-around. Counter-based: no generator state is stored, so nothing is checkpointed and slot order cannot matter. | fork hash == KELP hash (fixture of 10^6 key tuples incl. keys ≥ 2^63 and 0) bit for bit, CPU and GPU |
| G2 | Key tuple | (k0, k1, k2, k3, k4) = (seed, realization_id, particle_id, step_i, component_id), each cast to uint64 before any operation. seed: the run's integer seed; realization_id: 0 for a single run (KELP's ensemble index otherwise); particle_id: v1.14 (never the slot); step_i: the global step index of v1.16 T4 (counted from the run start, continued across restarts); component_id: COMP_HORIZONTAL 0 (zonal + meridional pair), COMP_VERTICAL 1. ORCHESTRA's "(seed, particle, step, component)" is this tuple with realization_id = 0. | swapping any two keys changes the output (KELP docstring); a restart at step 360 draws the same numbers at step 361 as the unbroken run |
| G3 | Uniforms | u1 = float64(h >> 32 & 0xFFFFFFFF)·2^-32 + 2^-33, u2 = float64(h & 0xFFFFFFFF)·2^-32 + 2^-33. Exact in float64 (33 significant bits), so bit-identical on every device under any rounding mode. | u1, u2 of the fixture tuples bit-identical CPU and GPU |
| G4 | Normals | Box-Muller: r = sqrt(−2·log(u1)), g1 = r·cos(2π·u2), g2 = r·sin(2π·u2), 2π = 2.0·math.pi in float64. g1 is the zonal kick, g2 the meridional; `_standard_normal` discards g2. These use log, sqrt, cos, sin: their CPU/GPU agreement is set by the math mode (v1.17 M4). | fixture normals vs fork: CPU abs 0; GPU per tolerances P4.G4.2 rng_normals |
| G5 | Integer pitfalls | No signed/unsigned mixing in the hash: in Numba, int64 op uint64 promotes to float64, which would silently break the chain; every key and constant is uint64 before XOR, shift or multiply. | a key tuple with k2 = 2^63 + 1 hashes to the fixture value (a float64 promotion cannot) |
| G6 | Where it is used | KELP's 3-D C-grid step refuses diffusion (nemo_cgrid.py:438-441), so the G2.1 and G4.1 trajectories draw no random numbers. The RNG is contracted now for later diffusion and for the direct generator checks of G4.2 ("RNG draws identical on CPU and GPU"). | — |

### v1.16 Time (row 11)

Written 2026-11-21 (P1-T1b); contract v1, approved 2026-11-21 (D-042); reason D-026, audit I6-1, D-018, D-021;
D-036. Sources: E/kelp/tracking.py:2661-2720 (`_index_to_sim_time`, `_resolve_time_bracket`);
nemo_cgrid.py:446-447 (`_make_stage_vels`); src/parcels/_core/particle.py:130-136 (t float64 seconds); section 1 C9.
Paragraph "Payload indices and the step velocity" after the table added 2026-11-22 (P2-T1d, reason D-053 item (4);
the vel blend is a clarification (D-054)); sources E/kelp/tracking.py:2834-2904 (`_build_vel_payload`),
E/kelp/core/io.py:53-90, 386-531 (`_blend`, `LazyLerpField`), E/kelp/numerics/integrators.py:1187-1237
(`_make_stage_vels`). Its bullet "Backward start exactly on a snapshot" added 2026-11-22 (P2-T1e, clarification
(D-054), P2-T2b observation). The last sentence of its bullet "Collapsed bracket" (dt_to_next ignored without
vel_next) added 2026-11-22 (P2-T1f, clarification (D-054), P2-B1 observation). T4: pointer to the checkpoint
content v1.34 CK4 added 2026-11-22 (P3-T1a, reason ORCHESTRA G3.3; approved 2026-11-22 (D-073)).

| # | Convention | Statement (sign, units) | Cell-level test idea |
|---|---|---|---|
| T1 | Clock owner | The fork's run loop (Parcels `ParticleSet.execute`) owns the clock. Time t is float64 seconds since the clock origin = the time of forcing record 0 (C9: 2013-10-01T12:00:00 for W10/M31), increasing forward. The KELP kernel never keeps its own clock; it receives (t, dt, direction, record bracket) per step. | t = 0 ↔ time_counter[0] decodes to 2013-10-01T12:00; t = 864000 ↔ 2013-10-11T12:00 |
| T2 | Seconds → record index + fraction | The fork computes the bracket (idx_a, idx_b, t_a, t_b) and the weight exactly as KELP's `_resolve_time_bracket` (tracking.py:2696): file_times = record times in s from the origin; on a snapshot a forward step uses [t_k, t_k+1], a backward step [t_k−1, t_k]; "stop" mode returns no bracket outside the records (the run is refused at setup, v1.12 S13); "cycle" mode wraps with period = t_last − t_first + (t_last − t_last−1), a single record with period dt (`_index_to_sim_time`, 2679-2690). Stage velocities inside a step use KELP's `_make_stage_vels(vel, vel_next, dt_to_next, dt, a)` weights, in the same float64 expression order. | fork bracket and weights == a KELP fixture (oracle-keeper) for 1000 times incl. every snapshot, both directions, the last record in stop mode and a wrap in cycle mode, bit for bit |
| T3 | Step size | On the KELP path dt is a positive integer number of seconds (all oracle runs: 1200 s, D-018) and record spacing is an integer number of seconds (86400). Then every clock value t_start + n·dt is an integer < 2^53 and exact in float64, so an accumulated clock (t += dt) and a multiplied one (t_start + n·dt) agree bit for bit. Non-integer dt is refused in v1 (OPEN-20). | 720 steps of 1200 s by accumulation == 720·1200.0 exactly; dt = 1200.5 is refused with a message |
| T4 | Step index | step_i = (t − t_run_start) / dt as an exact integer (T3), the global step counter of KELP (`global_step_i`); it keys the RNG (v1.15 G2) and the delayed release (KELP release_step); it is checkpointed (G3.3) and continues across restarts (checkpoint content: v1.34 CK4, the stored step_next = the index of the next step; amended 2026-11-22, P3-T1a, reason ORCHESTRA G3.3: pointer added, nothing removed; approved 2026-11-22 (D-073)). | after a restart at t = 360·dt, step_i == 360 |
| T5 | Release times | A release time must fall on a step boundary: release_step = (t_release − t_run_start)/dt is an exact integer, else refused (OPEN-20). The particle is PENDING / NOT_RELEASED until step_i ≥ release_step (KELP semantics). | release at 3·dt is ACTIVE from step 3; release at 3.5·dt is refused |
| T6 | Output times and I6-1 | Output every 14400 s (D-021). Stock Parcels writes t = 0 and then every 4 h (61 records, 0..240 h); the KELP golden has **no t = 0 record** (60 records, 4..240 h). Comparisons with KELP output (G2.1, G3.2b) therefore **match by time value, never by record index**: fork time t ↔ the KELP record whose time equals t exactly; fork t = 0 ↔ KELP release_lon/lat/z. The fork's own output follows stock Parcels (t = 0 included, G3.2a). | the matcher pairs 60 KELP records with fork records 1..60 and t = 0 with the release positions; an unmatched time is a failure, not a skip |
| T7 | Calendar | Datetime ↔ seconds uses the forcing's time_counter units and calendar (CF), as stock Parcels; the KELP path adds no calendar logic. | the fork's output time attrs equal stock Parcels' for the same run |

Payload indices and the step velocity (added 2026-11-22, P2-T1d, reason D-053 item (4); the step velocity `vel` of
an interpolated bracket is a clarification (D-054), following KELP). For a step starting at t with the bracket
(idx_a, idx_b, t_a, t_b, t_wrapped) of T2, KELP's `_build_vel_payload` returns (vel, vel_next, dt_to_next, file_idx);
the fork's `VelocityPayload` (v1.24 K5 (2)) holds its record indices and dt_to_next, all s / 0-based record
indices:
- Collapsed bracket (idx_a == idx_b, e.g. the last record in stop mode): idx_vel = idx_a, idx_vel_next = −1 (KELP
  passes no vel_next: steady), dt_to_next = 0.0 (KELP: None); vel = record idx_a. `kelp_rk4_step` ignores
  dt_to_next whenever vel_next is None (any value, not checked): the float 0.0 stands for KELP's None, and the step
  is steady, every stage uses vel, as KELP's `_make_stage_vels` with vel_next None (clarified 2026-11-22, P2-T1f,
  D-054; P2-B1 observation; `dt_to_next: float` in the signature cannot carry None).
- Interpolated bracket (idx_a != idx_b): **idx_vel = idx_a** (KELP's `file_idx`, which is idx_a in every case);
  forward (direction +1): **idx_vel_next = idx_b**, dt_to_next = t_b − t_wrapped; backward (direction −1):
  **idx_vel_next = idx_a**, dt_to_next = t_wrapped − t_a (KELP: if that is ≤ 1e-6 s it degrades to steady,
  idx_vel_next = −1, dt_to_next = 0.0; unreachable from the run loop, which resolves the bracket with the same
  direction). The record named by idx_vel_next is the raw record (KELP's vel_next is the record object itself).
- The step velocity `vel` of an interpolated bracket is **not** the record idx_vel alone: it is KELP's time blend
  of the two bracket records, alpha = (t_wrapped − t_a) / (t_b − t_a) (0.0 if t_b − t_a ≤ 0), float64; if
  |alpha| < 1e-12 it is record idx_a itself, if |alpha − 1.0| < 1e-12 record idx_b itself, otherwise for each of u,
  v, w elementwise (1.0 − alpha)·a + alpha·b (KELP `_blend` / `LazyLerpField`: beta = 1.0 − alpha first, two
  multiplications and one addition in this order, no contraction, v1.17 M2), a = record idx_a, b = record idx_b.
  The stage velocities then follow `_make_stage_vels(vel, vel_next, dt_to_next, dt, a)` (T2): stage c uses
  alpha_c = c·dt / dt_to_next, vel if alpha_c < 1e-12, vel_next if alpha_c > 1 − 1e-12, else the same blend of vel
  and vel_next. So a step needs both bracket records (idx_a and idx_b) also when backward (v1.26 F5). On a
  snapshot start (every F-P state, t = 24·n h) alpha = 0 and vel is record idx_a; the F-E steps at t = 1200 and
  2400 s and every run step between snapshots use the blend.
- Backward start exactly on a snapshot t_k (clarification (D-054), added 2026-11-22, P2-T1e; P2-T2b observation,
  22 such queries in F-B): KELP's bracket is [t_k−1, t_k] (T2), so idx_a = k − 1, idx_b = k, t_wrapped = t_b and
  alpha = 1; vel is record idx_b itself (the |alpha − 1.0| < 1e-12 snap), vel_next is record idx_a, dt_to_next =
  t_wrapped − t_a (> 0). The stored pair is then idx_vel = idx_vel_next = idx_a, which names idx_a twice and does not
  identify the step velocity. The fork therefore derives alpha and idx_b from its own bracket (T2), never from the
  two stored indices; the stored indices are compared with KELP's as they are (P2.G2.1 time_bracket). Forward starts
  (F-P, F-E) are not affected.
Cell-level test idea: P2.G2.1 time_bracket compares idx_vel, idx_vel_next, dt_to_next with the KELP bracket fixture
for every query (forward interpolated → (idx_a, idx_b), backward interpolated → (idx_a, idx_a), collapsed → (idx_a,
−1)); P2.G2.2 status_mapping (F-E steps at t = 1200, 2400 s) and P2.G2.1 trajectory fail by far more than 1e-6 m if
vel is record idx_a instead of the blend (alpha = 1/72 at t = 1200 s).

### v1.17 GPU math mode (row 12)

Written 2026-11-21 (P1-T1b); contract v1, approved 2026-11-21 (D-042); reason D-026, ORCHESTRA row 12 (must be
decided before Phase 4 tests are frozen, MERGE_SPEC "Deferred to contract v1"); D-037, OPEN-14 resolved by the human:
option (A). Amended 2026-11-21 (P1-T1c, reason D-042): M4, M7, M8 state option (A) only; the alternatives (B) and (C)
are kept in the v1.11 OPEN table as history and are not part of the contract. M3 and M6 amended 2026-11-22 (P2-T1a,
reason D-048 / audit I6-2, I2-1; text only; contract v1, approved 2026-11-22, D-052): input dtype refusal and fixw
on the production path; fastmath (M1), contraction (M2), division/sqrt/denormals (M3) and transcendental functions
(M4) unchanged. M5: one pointer sentence to the tracer-room note v1.31 TR1-TR5 added 2026-11-22 (P2-T1c, reason
D-052 addition (2)); no math-mode rule changed. Fact from the sources: KELP's CPU code uses Numba `@njit` with fastmath off everywhere and NumPy; the CPU references
(KELP oracle, fork CPU build) therefore evaluate every operation IEEE round-to-nearest, without contraction, in the
written order. "Parity path" below = every device or CPU function whose result is compared in G2.1, G4.1, G4.2 or a
W-field gate.

| # | Item | Contract (OPEN-14 (A), approved 2026-11-21, D-042) | Cell-level test idea |
|---|---|---|---|
| M1 | fastmath | **Off** on the parity path, CPU and GPU (`fastmath=False`, no subset of fast-math flags). fastmath permits reassociation, reciprocal division, no-NaN/no-inf assumptions (which would break v1.7 land checks) and contraction. | static check (G4.3 suite): every `cuda.jit` / `njit` decorator on the parity path passes fastmath False or nothing; a planted fastmath=True fails it |
| M2 | FMA contraction | **Off** on the parity path on the GPU. numba-cuda lets NVVM contract a·b + c into one fused multiply-add by default, even with fastmath off; the build must prevent it (mechanism is the numerics-engineer's choice, e.g. an NVVM option or the round-to-nearest intrinsics dmul_rn / dadd_rn, which CUDA never contracts) and prove it. CPU: Numba CPU without fastmath and NumPy do not contract; the same probe proves it. Allow-list of contracted operations in v1: empty. | (1) probe kernel returning a·b + c for a = 1 + 2^-30, b = 1 − 2^-30, c = −1: must return 0.0 (contracted: −2^-60), on CPU and GPU; (2) the PTX of every parity-path kernel has no `fma.rn.f64`, `fma.rn.f32` or `mad` instruction (G4.3 static check) |
| M3 | Division, sqrt, denormals | IEEE round-to-nearest division and sqrt in float64 (CUDA's default for double); float32 prec_div and prec_sqrt on, flush-to-zero off. No float32 arithmetic on the parity path: float32 forcing values are only widened exactly to float64 (v1.4 K2). The seam-W functions refuse non-float64 derived inputs (v1.5 W9, OPEN-21 (a); added 2026-11-22, P2-T1a, reason audit I6-2; contract v1, approved 2026-11-22, D-052), so float32 arithmetic cannot enter the W field through a caller; the GPU ports keep the same refusal on the host side before launch. | probe: 1.0/3.0 and sqrt(2.0) on the GPU equal the CPU bit for bit; a float32 denormal widened on the GPU is not 0 |
| M4 | Transcendental functions | Used on the parity path: **cos** (metres per degree of longitude in every RK stage, KELP `I._z0(lat)`, nemo_cgrid.py:466; the oracle-keeper lists any other libm call of the step, e.g. in wrap_lon / clamp_lat); **log, sqrt, cos, sin** in the RNG normals (v1.15 G4; not in G2.1/G4.1 trajectories, v1.15 G6). No exp. The GPU uses CUDA's standard (full-precision, float64) libdevice functions (`__nv_cos`, `__nv_log`, `__nv_sin`, which numba-cuda uses for `math.cos` etc. with fastmath off; sqrt is IEEE, M3); no fast intrinsics (`__cosf`, `__logf`, `__sinf`, `--use_fast_math`). The CPU builds (KELP oracle, fork CPU) use the platform libm / NumPy, so the fork CPU calls the same functions as KELP. libdevice functions are accurate to a few ulp but not correctly rounded, so GPU results may differ from the CPU in the last bits; this is accepted and covered by tolerances P4.G4.1 and P4.G4.2 rng_normals (M7). | probe: cos(x) for 10^6 x in the box's latitudes, GPU vs CPU: count of differing results and max ulp reported (informative, not gated); static check (G4.3): the PTX of every parity-path kernel calls no fast-math intrinsic (no `cos.approx`, `sin.approx`, `lg2.approx`, `ex2.approx`) |
| M5 | Order and reductions | Operation order is the KELP order written in the contract (v1.5 W2 for continuity W: elementwise sums, sequential reverse cumulative sum over k from the floor up, one division; v1.6 P3 for fluxes; RK4 combination d = b1·k1 + b2·k2 + b3·k3 + b4·k4 left to right, nemo_cgrid.py:467). No parallel reduction or scan over floating-point values on the parity path: one thread per column for the cumsum, one thread per particle for a step. Atomics only on integers (compaction counters, slot lists), never to accumulate floats. The Phase 4 GPU step kernel (one thread per particle) must keep the room for tracer sampling of v1.31 TR1-TR5 (end element and local coordinates obtainable after the step, extra SoA columns as extra allocations, an extra per-record field in the record ring); the Phase 4 contract step carries it into the GPU design and the Phase 4 audit reviews it (sentence added 2026-11-22, P2-T1c, reason D-052 addition (2); not a gate). | GPU `w_from_continuity` == CPU bit for bit (tolerances P4.G4.1 w_field); a shuffled launch order gives bit-identical results (G4.2) |
| M6 | Consequence for the W field | With M1-M3 and M5, `w_from_continuity` (additions and one division) and `surface_fix` ((H − d)/H·w(0), then w − c: a contraction candidate) are **bit-identical** CPU vs GPU. With FMA contraction on, `surface_fix` (and inline flux sums u·e2u·e3u + v·e1v·e3v) would differ by an ulp. With the production default continuity + fixw (D-048, v1.5 W8) `surface_fix` runs at every W update of a production run, so M2 matters on the production path as well as on the parity path; the CPU identity `w_at_seam(…, FIXW) == surface_fix(…)[0]` is exact (v1.5 W11, P2a.G1.4a), and the GPU `w_at_seam` with (continuity, fixw) is to be added to P4.G4.1 w_field (abs 0) by the Phase 4 contract step (sentence added 2026-11-22, P2-T1a, reason D-048 / audit I2-1; contract v1, approved 2026-11-22, D-052; P4 entries not changed here). | tolerances P4.G4.1 w_field (abs 0) |
| M7 | Consequence for G4.1 / G4.2 | **G4.1 is a tolerance agreement**, because cos differs in the last bits from the first stage on and differences grow along trajectories; per-step tight, day-10 metric = plan item 1 (tolerances P4.G4.1). The transcendental-free parts are gated exactly: W field (M6), RNG hash and uniforms (v1.15 G1, G3). **G4.2 GPU-vs-GPU reruns are bit-identical per particle id** (math mode does not matter there; M5 and v1.14 make results independent of slot and launch order); "RNG draws identical on CPU and GPU": hash and uniforms abs 0, normals within tolerances P4.G4.2 rng_normals. The fork CPU build stays bit-compatible with KELP (same libm, same order), so G2.1 per-step is expected exact. | tolerances P4 entries |
| M8 | Decision and revisit | Decided at checkpoint 1 (human, 2026-11-21, D-042): M1-M7 as written are the contract for Phase 4 and later; the P4 entries of tolerances.yaml are final for this math mode. Revisit only in tuning (Phase 8): any change of M1-M4 needs a new DECISIONS entry, a contract amendment and new P4 tolerances before the changed build is gated (amended 2026-11-21, P1-T1c; was "Deadline"). | — |

### v1.18 Package identity (row 13)

Written 2026-11-21 (P1-T1b); contract v1, approved 2026-11-21 (D-042); reason D-026, ORCHESTRA row 13, G0.7 (import
isolation, passed in P0); D-041. Sources: _common.md (envs, orchestra/bin/run, run-oracle);
v1.8 path reason.

| # | Convention | Statement | Cell-level test idea |
|---|---|---|---|
| PK1 | Fork | The fork is the `parcels` package imported only from the checkout's (or worktree's) `src/`, run via `orchestra/bin/run`. Its KELP-derived code lives in `parcels.kelp` (data side) and `parcels.gpu` (numerics side). | in the fork env, `parcels.__file__` is under `<checkout>/src/parcels/` (G0.7 mechanism, re-run per phase) |
| PK2 | References | Stock Parcels and KELP are imported only in the `oracle` environment (E), via `orchestra/bin/run-oracle`. | in the oracle env, `parcels.__file__` is under E, never under `src/` |
| PK3 | No import of kelp | No fork module imports the top-level `kelp` package (not even optionally); KELP behaviour reaches the fork only as fixtures and as code copied with its constants (v1.4 K3). Absolute imports inside `parcels.kelp` that say `import kelp` resolve to the top-level package and must fail in the fork env. | in the fork env `import kelp` raises ModuleNotFoundError; a static scan of src/parcels finds no `import kelp` / `from kelp` (relative `.kelp` imports are fine) |
| PK4 | Provenance | Every fixture and golden records the KELP and stock Parcels versions (PROVENANCE.json, v1.9). Fork output carries the fork's git commit in one extra global attribute (`parcels_fork_commit`, Phase 3), which stock Parcels tooling ignores (G3.2a). Phase 3: a schema-metadata key of KELP-path Parquet output, defined by v1.39 O7, O8 (amended 2026-11-22, P3-T1b, reason OPEN-40 / OPEN-41; approved 2026-11-22 (D-073)). | the attribute exists and stock Parcels opens the file |

### v1.19 Memory budget (row 14)

Written 2026-11-21 (P1-T1b); contract v1, approved 2026-11-21 (D-042); reason D-026, ORCHESTRA row 14 and plan item 2
(2.0 M peak, 20,000 per day, resolved 2026-11-20); D-041, OPEN-19 (as proposed). Numbers for the Peru crop
(ny = 390, nx = 373, K = 50; PHASE-P0 "Numbers"); 1 MB = 10^6 B.

| # | Item | Contract | Cell-level test idea |
|---|---|---|---|
| B1 | Particle capacity | capacity = 2.5 M slots = 2.0 M peak particles + 25 % margin (OPEN-19). The margin covers the RETIRED slots waiting for their final output write (v1.13) and one day of releases (20,000) in PENDING. Exceeding capacity at a release is an error naming the counts, never a silent drop. | a release into a full SoA raises; G4.4 run at capacity |
| B2 | Bytes per slot | SoA of v1.13: 8 (id) + 3×8 (lon, lat, z) + 8 (t_release) + 4 (elem) + 4 (state) + 3×1 (codes, slot_state) = 51 B, budget 56 B; output staging (double buffer of written fields) ≤ 68 B; index lists ≤ 16 B; total ≤ 140 B per slot → **≤ 350 MB** at 2.5 M slots. No per-particle float scratch in global memory (one thread holds one RK4 step in registers, v1.17 M5). | auto-sizing report lists bytes per slot by field; measured == formula ± 5 % |
| B3 | Record size | One forcing record on the device: u, v (K, ny, nx) and w (K+1, ny, nx), float32 (the stored values; widened in the kernel, v1.4 K2) = 29.1 + 29.1 + 29.7 ≈ **88 MB**; with T and S for sampling (float32) ≈ 146 MB. | report states the record bytes; equals 4·(2·K + K + 1)·ny·nx |
| B4 | Ring depth (G4.4, G5.1) | **4 records**: 2 in use (the bracket idx_a, idx_b of v1.16 T2), 1 loading, 1 spare against I/O jitter (G5.2 "GPU never waits on disk"); minimum allowed 3. Peru: 4 × 88 = 352 MB (584 MB with T, S). | G5.1 ring test at depth 4 and 3 |
| B5 | Statics | Mesh and geometry on the device (compact partial levels of v1.6 P2, face levels, areas, element search data) ≤ 500 MB; full 3-D e3t/e3u/e3v in float64 would be 3 × 58 MB and fit as well. | report lists each static array |
| B6 | Budget | **Peak VRAM ≤ 4.5 GB** on the 6 GB card (75 %; the rest for the CUDA context, the Numba JIT and the desktop under WSL). Expected about 1.5 GB plus context for the Peru crop. Auto-sizing picks the largest capacity ≤ the B1 target and the ring depth 4 (else 3) that fit, and reports its choice, the per-part bytes and the measured peak; it fails if 2.5 M slots and depth 3 do not fit within 4.5 GB. | G4.4: measured peak (CUDA memory info / Numba memory manager) ≤ 4.5 GB at capacity 2.5 M, depth 4 |

### v1.20 Plan items 1, 3, 4, 6

Written 2026-11-21 (P1-T1b); contract v1, approved 2026-11-21 (D-042); reason ORCHESTRA.md section 6 "Plan
inconsistencies"; D-037 (item 1 metric), D-038 (item 6), D-039 (item 3), D-040 (item 4). Item 2 is resolved in the
plan and used in v1.19; item 5 is part A (D-027).

| Item | Resolution (approved 2026-11-21, D-042) | Where it becomes a number or a gate |
|---|---|---|
| 1 GPU vs CPU target ("about 1 m after 10 days", resolved in the plan) | A metric on G4.1, main set, day 10 (t = 864000 s), horizontal separation in m: median ≤ 0.1, p95 ≤ 1.0 (the plan's number), max ≤ 10; vertical: median ≤ 0.01, p95 ≤ 0.1, max ≤ 1; per-particle codes identical; plus a per-step entry. Math mode: v1.17 (OPEN-14 (A), approved; M7). | tolerances P4.G4.1 per_step, day10 |
| 6 G2.1 "to float rounding" | Two numbers per metric and horizon. **Per step** (one RK4 step from identical states, KELP fixture): horizontal and vertical separation max ≤ 1e-6 m, codes identical, bit-identical count reported. **Trajectory** (W10 real days, 10k particles, matched by time, v1.16 T6): main set (9000 at 300 m, D-020/D-021) gated at day 1 and day 10: horizontal median ≤ 0.01 m, p95 ≤ 0.1 m, max ≤ 1.0 m; vertical median ≤ 0.001 m, p95 ≤ 0.01 m, max ≤ 0.1 m; codes identical at every matched time. Edge sets edge_surface (500 at 10 m) and edge_bottom (500 at 10 m above the floor): per step and codes gated, day-10 metrics reported (OPEN-15 (a), approved 2026-11-21, D-042: amends D-020 / D-021 "report-only" for per-step separation and codes only). The thresholds are one decade tighter than G4.1 at every statistic, so KELP → fork CPU → fork GPU stays within the plan's ~1 m. Context (KELP vs stock Parcels, a different W, not a fork number): day 10 main 52 m / 0.54 km, edge_surface 73 m / 0.20 km, edge_bottom 2.1 km / 12.6 km (median / p95): every threshold above is at least 3 decades below these, so a modelling difference cannot pass. ORCHESTRA's G2.1 text "10 looped days" is superseded by D-002 (amended): tests use W10 real days. | tolerances P2.G2.1 per_step, trajectory_main, trajectory_edge; P2.G2.2 status_mapping |
| 3 Phase 5 done-criterion (223-day season vs 30-day looped run) | (OPEN-17 (a), approved 2026-11-21, D-042) The Phase 5 gate is G5.1-G5.4 (P) and G5.2 (R) as in ORCHESTRA; G5.4 runs 30 days on M31 (real data, cycle mode beyond the last record only if a test needs it). G5.5 (the plan's 223-day season, ~24 GB of real cropped data) is **deferred to Phase 8** by this decision; in Phase 5 a G5.5-proxy R report runs 223 days on M31 in cycle mode **with records reloaded from disk** (so the I/O volume per simulated day equals the real season's), reporting slot reuse, memory over time and GPU idle time. (Not adopted: (b) keep G5.5 in Phase 5, which needs the human to supply the season's data before Phase 5 tests are frozen.) | Phase 5 contract step (gates.yaml P5); this part writes no P5 entry |
| 4 Ichthyop reference runs (plan: Phase 0; ORCHESTRA: Phase 6) | Deferred to Phase 6, confirmed: they need a JDK and Ichthyop configs and serve biology comparisons only; G0.2 holds no Ichthyop golden (consistent); no gate before Phase 6 references Ichthyop; Ichthyop source code stays out of scope (ORCHESTRA section 6). | Phase 6 contract step |

### v1.21 Tracer placement and what is left for the Phase 2 contract step

Written 2026-11-21 (P1-T1b); contract v1, approved 2026-11-21 (D-042); reason part A hand-over (v1.2 note 1, v1.10);
OPEN-18.

Tracer placement. `nemo_to_sgrid` renames only U's y and V's x; T, S and W keep (y, x), so stock Parcels samples them
as if they sat on the F-point nodes, half a cell NE of the T points. No G2 gate samples tracers (G2.1 and G2.2 compare
trajectories and codes only). OPEN-18: (a, approved 2026-11-21, D-042) the KELP path samples T and S as KELP does (the T-cell value
of the containing element, `sample_field_nemo_cgrid`; the exact rule and an oracle fixture come with the Phase 2
contract step) and uses W on the raster of v1.2; user kernels sampling `fieldset.T` through the Parcels API keep stock
behaviour, and the half-cell shift is recorded as a known stock-Parcels property (so a stock script stays unchanged,
G2.3). (Not adopted: (b) the fork's conversion re-registers T, S, W on (y_center, x_center), which also changes
user-kernel sampling and departs from stock `nemo_to_sgrid`.)

Left for the Phase 2 contract step (not decided in part B):
- gates.yaml P2 (G2.1-G2.3): suite name, test files, gpu false; the test file names in tolerances.yaml P2 are proposals.
- The KELP per-step fixture and edge-case fixture formats (oracle-keeper): states in float64 at t = 0, 24 h, ..., 240 h
  for the 10k set, one KELP `nemo_cgrid3d_step` each (dt 1200 s, RK4, bracket of v1.16 T2); designed G2.2 particles
  (v1.12 S1-S10) with KELP codes and positions per step; the time-bracket fixture of v1.16 T2. (The dtype of the
  KELP golden positions, OPEN-16, is resolved: float64 in ~/data/golden/p0/kelp/w10_10k/kelp_traj.nc, no new golden;
  amended 2026-11-21, P1-T1c, D-042.)
- Phase 2 interfaces (stubs): the KELP kernel's signature, the SoA container of v1.13, the status derivation of
  v1.12, the bracket function of v1.16 T2.
- What a user kernel writing x, y, z does on the KELP path under OPEN-13 (a) (part B's recommendation, still to
  be fixed in the Phase 2 contract step: writes go to the float64 state).
- R-006 (analytic-case tolerances from the interpolation scheme, spherical case) stays with the Phase 3 G3.2b
  contract; part B does not change it.
(Pointer added 2026-11-22, P2-T1b, reason D-049; contract v1, approved 2026-11-22, D-052: every item above is
written in "Contract v1 (Phase 2 rows)" v1.23-v1.31, except the exact tracer sampling rule, deferred to Phase 6 by
OPEN-26 (a) on the condition of v1.31 TR1-TR5 (D-052 addition (2)), and R-006, which stays with Phase 3, v1.31;
wording updated 2026-11-22, P2-T1c, reason D-052.)

### v1.22 Amendments after the Phase 1 gate (D-048, Phase 1 audit) and open items

Written 2026-11-22 (P2-T1a architect), reason D-048 (human, checkpoint 3) and orchestra/reports/P1-AUDIT.md "Issues";
contract v1, approved 2026-11-22 (D-052; mark changed by P2-T1c). Part A of the Phase 2 contract step (D-049); the
Phase 2 rows (P2-T1b) follow. P0/P1 tolerances and gates are unchanged (the Phase 1 gate is closed, tag gate-P1); the new checks live in
the new tolerances key **P2a** and the new gates group **P2a** (gates G1.1a, G1.4a), judged with the Phase 2 gate
(`check.py gates P2a` next to `gates P2`) and runnable as soon as their tests are frozen (OPEN-22).

| Item | Source | Where | Test (tolerances / gate) |
|---|---|---|---|
| Production W default continuity + fixw; keyless config gets the default; parity tests set continuity + residual explicitly | D-048 item 2 | v1.0 OPEN-3 note, v1.5 W7, W8 | W8 test idea (run-config resolver, Phase 2 stub from P2-T1b) |
| Analytic-index cell search only with the general search as fallback / check | D-048 item 3, G1.5 | v1.1 H8 | gated in the phase that adds the fast path |
| `w_at_seam` == `surface_fix` (FIXW) / input (RESIDUAL) at every point, both sources | audit I2-1, D-048 item 5 | v1.5 W11 | P2a.G1.4a seam_fixw_equals_surface_fix, tests/contract/wfield/test_g14a_seam_fixw.py |
| Packed / non-float forcing refused | audit I6-1, D-048 item 5 | v1.7 L5 | P2a.G1.1a packed_forcing_refusal, tests/contract/conversion/test_g11a_packed_refusal.py |
| Non-float64 input to the seam-W functions refused | audit I6-2, D-048 item 5 | v1.5 W9, v1.17 M3 (OPEN-21) | P2a.G1.4a seam_w_input_dtypes, tests/contract/wfield/test_g14a_dtypes.py |
| North-edge NaN exception for V[:, ny−1, :] only | audit I2-2, D-048 item 5 | v1.7 L3 | P2a.G1.1a north_edge_exception_v_only, tests/contract/conversion/test_g11a_north_edge_v_only.py |
| Stale L3 sentence | audit I1-1 | v1.7 L3 | — (text) |
| W tests depend on G1.1's `decode_land` | audit I8-2 | gates.yaml G1.4 note, gpu interfaces module docstring | — (text) |

Resolution column added 2026-11-22 (P2-T1c, reason D-052); the columns "Options" and "Recommended" are kept as the
record of the question.

| OPEN | Question | Options | Recommended | Resolution (human, 2026-11-22, D-052) |
|---|---|---|---|---|
| OPEN-21 | Float32 (or other non-float64) arrays passed to the seam-W functions (`w_from_continuity`, `surface_fix`, `column_depth`, `interface_depth`, `w_at_seam` w_cont / d / H): refuse or widen (audit I6-2; D-048 item 5 leaves it to the contract) | (a) refuse with ValueError naming the argument, before any arithmetic (v1.5 W9 as written); (b) widen each floating input exactly to float64 at entry and compute in float64 | (a): the inputs are derived quantities, float64 by contract; a float32 one means float32 arithmetic already happened upstream (v1.17 M3), which (b) would hide while still producing a "float64" result that differs from the float64 path (the audit's probe). (a) needs no signature change. If (b) is chosen, W9's refusal text becomes "widened exactly at entry" and the test asserts float32 input == float64(input) call bitwise. | (a), as recommended: refuse with ValueError (v1.5 W9 as written; P2a.G1.4a seam_w_input_dtypes expects the refusal) |
| OPEN-22 | Where the D-048 checks are gated | (a) new gates group P2a (G1.1a conversion, G1.4a wfield), judged with the Phase 2 gate and runnable earlier; (b) fold them into P2 Phase 2 gates written by P2-T1b; (c) re-open P1 G1.1 / G1.4 membership | (a): P1 stays as gated (closed), the P2 Phase 2 rows stay P2-T1b's, and the conductor can run `gates P2a` before Phase 2 BUILD wires `w_at_seam` into the kernel (audit I2-1: "before w_at_seam is used at the seam"). (c) is excluded by the closed Phase 1 gate. | (a), as recommended: gates group P2a (G1.1a, G1.4a); the Phase 2 gate passes iff `check.py gates P2` and `check.py gates P2a` both PASS |

Note (added 2026-11-22, P2-T1b, reason D-049; contract v1, approved 2026-11-22, D-052): OPEN-22 is (a): gates group
P2a stays separate from P2; the Phase 2 gate is "`check.py gates P2` and `check.py gates P2a` both PASS". P2a G1.1a
also receives the T/S/W wet-point refusal test of v1.7 L3 "from Phase 2" (v1.26 R6). The human decided OPEN-21 (a)
and OPEN-22 (a) at checkpoint 1 (D-052; last sentence updated 2026-11-22, P2-T1c, reason D-052).

## Contract v1 (Phase 2 rows)

contract v1 Phase 2 rows, 2026-11-22, P2-T1b architect. Reason: D-049 (Phase 2 contract step, part B: everything
v1.21 leaves to the Phase 2 contract step). Status of every subsection: **contract v1, approved 2026-11-22
(D-052)**, all OPEN-23..OPEN-28 resolved (a), with the human's two additions folded in by P2-T1c (v1.25 C1 / C3:
run without a config file; v1.31 TR1-TR5: room for tracer sampling); OPEN-29 (v1.23) resolved by the human (D-053)
and written in by P2-T1d (status line changed 2026-11-22, P2-T1c, reason D-052; and 2026-11-22, P2-T1d, reason
D-053). Builds on parts A and B and on the P2-T1a amendments (v1.22), which it does not change. No P0/P1 tolerance or
gate changes; no existing P2/P4 number changes.

### v1.23 Open items (Phase 2 rows)

Written 2026-11-22 (P2-T1b), reason D-049; contract v1, approved 2026-11-22 (D-052). Numbering continues v1.22
(OPEN-21, OPEN-22). The rows v1.24-v1.31 are written for option (a) of each item, which the human approved for all
of OPEN-23..OPEN-28 (D-052); the columns "Options", "Recommended" and "If not recommended" are kept as the record of
the question, the column "Resolution" holds the decision (added 2026-11-22, P2-T1c, reason D-052). OPEN-29 was
raised by P2-T1c (D-052 addition (1) cannot be carried out as worded for the mesh path; below the table) and
resolved by the human (D-053; sentence extended 2026-11-22, P2-T1d, reason D-053).

| OPEN | Question | Options | Recommended | If not recommended | Resolution (human, 2026-11-22, D-052) |
|---|---|---|---|---|---|
| OPEN-23 | User-facing form and name of the KELP kernel (G2.3; v1.21 "the KELP kernel's signature") | (a) a plain Parcels kernel function `parcels.kernels.AdvectionRK4_3D_KELP(particles, fieldset)`, recognised by identity in `Kernel` / `ParticleSet.execute`, which then run the KELP path (v1.24); (b) a separate entry point (e.g. `parcels.kelp.run(...)` or a `KelpParticleSet`); (c) a FieldSet switch (e.g. a context key) with the stock `AdvectionRK4_3D` unchanged. Name alternatives for (a): `AdvectionKELP_3D`, `AdvectionRK4_3D_CGrid` | (a) with the name `AdvectionRK4_3D_KELP`: the G2.3 diff is one NAME token and no import line; the name says "the RK4 3-D advection, KELP's C-grid version" and sorts next to the stock kernel; identity detection is how the fork already special-cases AdvectionAnalytical / AdvectionRK45 (kernel.py:134-139). (b) breaks G2.3 by construction; (c) changes the meaning of a stock kernel through a non-kernel line, which G2.3 forbids | (b): G2.3 must be rewritten by the human. (c): G2.3's diff becomes a context line. Another name: replace the token in v1.24 K1, v1.29 D2, the stub name and P2.G2.3 user_script_diff | (a), as recommended: `parcels.kernels.AdvectionRK4_3D_KELP`, recognised by identity (v1.24) |
| OPEN-24 | How the KELP path gets its run config (mesh path, w_source, w_surface, w_file) in a user script that differs from stock only in the kernel name | (a) a TOML file named by the environment variable `PARCELS_KELP_CONFIG` (v1.25), resolved per W8; the script is unchanged; (b) allow one more changed line in G2.3 (e.g. a `fieldset.add_context` call); (c) infer the mesh from the coords dataset's source file and use only the W8 defaults | (a): G2.3 stays literally "only the kernel name"; the config is visible, versionable and testable; tests write explicit TOML files (continuity + residual). (c) is fragile (xarray does not guarantee the source encoding through subsetting and nemo_to_sgrid) and cannot express w_file | (b): v1.29 D2 allows that line and P2.G2.3 user_script_diff counts two changed statements. (c): the mesh rule of v1.25 C1 changes; FILE needs another source | (a), as recommended (TOML file named by `PARCELS_KELP_CONFIG`), **plus addition (1)**: if `PARCELS_KELP_CONFIG` is unset, documented defaults apply (production W = continuity + fixw), so an unmodified Parcels script runs without any config file (v1.25 C1, C3). The mesh path of that case: OPEN-29, resolved (D-053): inferred from the fieldset, else `PARCELS_KELP_MESH`, else ValueError (v1.25 C1 (i); added 2026-11-22, P2-T1d, reason D-053) |
| OPEN-25 | Which stock script G2.3 diffs | (a) oracle/golden_parcels.py (stock Parcels v4 on the Peru W10 crop, AdvectionRK4_3D + the stock DeleteOnError recovery kernel, already run in P0-T6); (b) docs/paper-v4/usecase_run_script.py | (a): its data exist locally, it ran in the oracle env, it uses the 3-D C-grid path the KELP kernel replaces, and its recovery kernel exercises v1.12 through a user kernel. (b) was not read in this session (outside the brief's file list); it may need other data | (b): v1.29 D1 and the fork copy's path change; the run test needs that script's data and arguments | (a), as recommended: oracle/golden_parcels.py |
| OPEN-26 | Tracer sampling rule (v1.21 OPEN-18 (a): "exact rule and an oracle fixture come with the Phase 2 contract step") | (a) defer the rule and its fixture to the contract step of the first phase whose gate samples T or S (expected Phase 6, biology); Phase 2 keeps only the T/S/W reader and its refusals (v1.26 R6); (b) write the rule (KELP `sample_field_nemo_cgrid`, T-cell value of the containing element) and a sampling fixture now | (a): no G2-G5 gate samples tracers (G2.1/G2.2 compare trajectories and codes, v1.21); a rule frozen now would be tested by nothing until Phase 6, and the oracle-keeper's Phase 2 time goes to the three fixtures G2 needs. Phase 4 must still decide whether T and S are resident on the device (v1.19 B3 counts them); that is a memory question, not the rule | (b): v1.31 gets the rule, v1.28 a fourth fixture (sampled T, S at the 10k starting states), and P2 a new entry outside the G2 gates (or a G2.1 supporting entry) | (a), as recommended (rule and fixture deferred to Phase 6), **plus addition (2)**: the deferral holds on condition that the step and kernel interfaces and the Phase 4 GPU kernel design leave room for sampling T at the particle without redesign; contract note v1.31 TR1-TR5 (not a gate; carried into the Phase 4 contract step, reviewed at the Phase 4 audit) |
| OPEN-27 | Inconsistency: P2.G2.2 status_mapping horizon "3 steps per case" (steps 0, 1, 2) vs the v1.12 S10 test idea "release at step 3: unchanged for steps 0-2, ALIVE from step 3" | (a) the S10 case uses release_step 2 (unchanged for steps 0-1, ALIVE and moving in step 2); the v1.12 S10 test idea is read with "2" for "3"; no number changes; (b) the S10 case alone runs 4 steps (horizon of P2.G2.2 amended for that case) | (a): keeps the approved tolerance; the KELP semantics checked (frozen before release_step, active from it) are the same | (b): P2.G2.2 horizon becomes "3 steps per case, 4 for S10" and the edge fixture stores 4 steps for that case | (a), as recommended: the S10 case uses release_step 2; no number changes |
| OPEN-28 | User kernels after the KELP kernel writing x, y, z (OPEN-13 (a) consequence, v1.21 "still to be fixed"), and Delete / t / dt in Phase 2 | (a) v1.30: change detection: a Parcels-visible x / y / z that differs bit for bit from the value the KELP path wrote replaces the float64 state (exact widening); dx / dy / dz are added in float64; untouched particles keep their float64 state; writes to t or dt refused; Delete retires the slot at once (no reuse in Phase 2); (b) x, y, z read-only on the KELP path (a write raises); (c) re-widen the visible arrays into the state after every step | (a): stock recovery kernels keep working (G2.3), deliberate writes take effect, and nobody's precision is lost. (b) breaks stock kernels that move particles; (c) rounds every particle to float32 each step (up to 0.85 m in longitude), which fails P2.G2.1 with the default Particle class | (b): v1.30 U2-U3 become refusals, P2.G2.3 user_writes (2)-(3) expect ValueError. (c): excluded by P2.G2.1 | (a), as recommended: change detection (v1.30 U1-U6) |

OPEN-29, raised 2026-11-22 (P2-T1c architect), reason D-052 addition (1); **resolved by the human 2026-11-22
(D-053)**, written in by P2-T1d (v1.24 K3, v1.25 C1, C3, C4, C6, v1.29 D4; mark changed 2026-11-22, P2-T1d, reason
D-053; was "pending human"). The P2-T1c brief allows a new OPEN item "only if an addition is impossible as worded",
and a signature change needs the human; both applied to the mesh path, so P2-T1c stopped there and wrote everything
else of addition (1) (v1.25 C1, C3).

| OPEN | Question | Options | Recommended | Consequence per option | Resolution |
|---|---|---|---|---|---|
| OPEN-29 | Where the KELP path gets `mesh_path` when `PARCELS_KELP_CONFIG` is unset (D-052 addition (1): "an unmodified Parcels script runs without any config file"). Every run-config key has a documented default except `mesh_path` (v1.25 C2: required; `KelpRunConfig.mesh_path: str` has no default). The KELP path cannot run without the derived mesh: `convert_mesh` needs e1/e2/e3, nlev, face levels, which the fieldset does not hold (oracle/golden_parcels.py loads only glamf / gphif from the mesh file, via `nemo_to_sgrid`). With no file read, nothing names the mesh | (a) **Infer from the fieldset, guarded**: at K3, when the variable is unset, K3 takes the file xarray records as the source of the fieldset's node coordinates (lon / lat = the user's glamf / gphif, e.g. their `encoding["source"]`) and calls `resolve_run_config({"mesh_path": that file})` itself (all other keys default); K3 (2)'s existing bitwise check (convert_mesh glamf / gphif == the fieldset's nodes) refuses a wrong file; no recorded source → ValueError naming `PARCELS_KELP_CONFIG` and `mesh_path`. No signature change if K3 does it (`load_run_config` is then called only when the variable is set; its unset branch raises ValueError saying K3 handles that case); the alternative placement (a keyword-only `mesh_path=None` on `load_run_config`) is a signature change. Precondition: a probe shows the source survives `nemo_to_sgrid` (merge, renames, possible isel) on oracle/golden_parcels.py's fieldset. (b) **Second variable**: new unbound constant `MESH_ENV = "PARCELS_KELP_MESH"`; with `PARCELS_KELP_CONFIG` unset, mesh_path = that variable, every other key its default; both unset → ValueError naming both. No signature change; no file, but one variable to set. (c) **No default**: unset → ValueError naming `PARCELS_KELP_CONFIG` and `mesh_path` (the P2-T1b text); addition (1) then only means "a config file needs no W key" | (a) in the no-signature-change placement if the probe passes, else (b). Only (a) lets an unmodified script run with nothing set, which is what D-052 asks; the bitwise node check means a wrong inference cannot be used silently, so the failure mode is a named error, not a wrong run (OPEN-24 (c) was rejected as the *only* mesh source, not as a guarded fallback). (b) meets "no config file" literally with no inference. (c) contradicts addition (1) | (a): v1.25 C1 case (i) gets the inference rule; K3 (1) branches on the variable; P2.G2.3 run_config_resolver adds "unset → kelp_run_config(pset) == (CONTINUITY, FIXW, mesh_path = the coords file) through execute; a fieldset without a recorded source → ValueError"; whether user_script_runs also runs with the variable unset is part of the decision (recommended: yes, as a second run of the same script). (b): `MESH_ENV` stub constant and its cases in run_config_resolver. (c): run_config_resolver keeps "unset → ValueError". Affected tasks in every case: test_g23_run_config.py (unset case), P2-B2 (`load_run_config`, K3); nothing else | **Resolved (human, 2026-11-22, D-053)**: (a) then (b) then (c), in this order, when `PARCELS_KELP_CONFIG` is unset: (a) mesh_path inferred from the source file xarray records for the fieldset's node lon / lat (the user's glamf / gphif, `encoding["source"]`), accepted only if K3's bitwise node check passes; else (b) the environment variable `PARCELS_KELP_MESH` (new unbound module constant `MESH_ENV` next to `RUN_CONFIG_ENV`; a constant, not a signature change); else (c) ValueError naming `PARCELS_KELP_CONFIG` and `PARCELS_KELP_MESH`. `PARCELS_KELP_MESH` set to "" → ValueError "set but empty" (same rule as C1 (iii)). With `PARCELS_KELP_CONFIG` set, its file's mesh_path rules as before and `PARCELS_KELP_MESH` is not read. The mesh source is recorded in the C6 INFO line (`mesh_source=fieldset / env / file`). No signature change: K3 does (a) itself and calls `load_run_config` for (b) / (c) and for a set variable. Written in v1.24 K3, v1.25 C1, C3, C4, C6, v1.29 D4; tests: P2.G2.3 run_config_resolver (cases a, b, c), user_script_runs (case a). (Was "Pending human"; changed 2026-11-22, P2-T1d, reason D-053) |

### v1.24 The KELP kernel: name, plug-in, run-loop sequence

Written 2026-11-22 (P2-T1b), reason D-049, v1.21 items "the KELP kernel's signature" and "the bracket function";
contract v1, approved 2026-11-22 (D-052); written for OPEN-23 (a), OPEN-24 (a), OPEN-28 (a), all approved. K3 (1)
names the unset-config case and K4 / K5 point to the tracer-room note v1.31 TR1-TR5 (added 2026-11-22, P2-T1c,
reason D-052 additions (1) and (2)). K3 (1)-(2): the mesh source of the unset case, OPEN-29 resolved (2026-11-22,
P2-T1d, reason D-053); K5 (2): payload indices and the blended step velocity (2026-11-22, P2-T1d, reason D-053
item (4); the blend is a clarification (D-054)). K4, K5 (3) and K6: clarifications after BUILD (2026-11-22, P2-T1f,
D-054; P2-B1 / P2-B2 observations): non-finite points in `find_elements`, the allowed time_dir values, RETIRED
slots during the step call, which slots the user kernels see; no signature, number, tolerance, gate or expected test
outcome changed. K3 (5a), the Phase 3 sentence of K3 (8), K5 (0) and the R31 pointer in K5 (3) added 2026-11-22
(P3-T1a, reason D-066 (3), D-066 (4) and ORCHESTRA G3.1; approved 2026-11-22 (D-073); no Phase 2 rule
removed). Sources:
src/parcels/_core/kernel.py:63-200 (Kernel accepts only `types.FunctionType`, runs `validate_kernel`, special-cases
AdvectionAnalytical / AdvectionRK45 by identity at :134-139); src/parcels/_core/particleset.py:343-420 (`execute`:
kernels as a function or a list, `Kernel(kernels, self)`, dt to float, start / end times); kernels/_advection.py:51-56
(AdvectionRK4_3D); E/kelp/numerics/nemo_cgrid.py:401-491 (`nemo_cgrid3d_step`), integrators.py:6027-6029 (rk4_step
dispatches to it for `uv_interp == "nemo_cgrid"` in 3-D); E/kelp/tracking.py:2696-2762 (`_resolve_time_bracket`).

| # | Convention | Statement (sign, units) | Cell-level test idea |
|---|---|---|---|
| K1 | Name and export | The KELP kernel is the plain function `AdvectionRK4_3D_KELP(particles, fieldset)` (a `types.FunctionType`, passes `validate_kernel`), defined in `parcels.kelp.run._run`, bound into `parcels.kelp.run.interfaces` (v1.27) and re-exported by src/parcels/kernels/__init__.py from `parcels.kelp.run.interfaces` (added to `__all__` next to AdvectionRK4_3D), so a script reaches it as `parcels.kernels.AdvectionRK4_3D_KELP`, exactly like the stock kernel. Imports must not form a cycle with `parcels/__init__.py` (the implementation imports Phase 1 interfaces lazily if needed). Its body is never the step: called outside the KELP path it raises RuntimeError naming `ParticleSet.execute`. | `parcels.kernels.AdvectionRK4_3D_KELP is parcels.kelp.run.interfaces.AdvectionRK4_3D_KELP`; `isinstance(..., types.FunctionType)`; calling it with dummies raises RuntimeError (P2.G2.3 user_script_runs uses the name) |
| K2 | Plug-in | `ParticleSet.execute(kernels, ...)` runs the **KELP path** iff the kernel list's first element is `AdvectionRK4_3D_KELP` (identity, as kernel.py:134); otherwise the stock path, unchanged bit for bit. On the KELP path: the KELP kernel appears exactly once and first; no stock advection or diffusion kernel of `parcels.kernels` (AdvectionRK4_3D, AdvectionRK4, AdvectionRK2, AdvectionRK2_3D, AdvectionEE, AdvectionRK45, AdvectionAnalytical, AdvectionDiffusionEM / M1, DiffusionUniformKh) is in the same list (ValueError naming both); further user kernels are allowed after it (K6, v1.30). The KELP kernel at another position, or twice: ValueError. | lists [KELP], [KELP, user] run; [user, KELP], [KELP, KELP], [KELP, AdvectionRK4_3D] raise ValueError; a stock list gives the same output as before the change (stock-path regression: the fork's own Parcels unit tests keep passing) |
| K3 | Setup (once per ParticleSet, at its first KELP-path execute) | (1) config (v1.25 C1; added 2026-11-22, P2-T1c, reason D-052; mesh source of the unset case rewritten 2026-11-22, P2-T1d, reason D-053, OPEN-29 resolved; was "config = `load_run_config()` ... its mesh path: OPEN-29"): if `PARCELS_KELP_CONFIG` is in `os.environ` (set, empty or not), config = `load_run_config()` (C1 (ii) / (iii); `PARCELS_KELP_MESH` is not read); if it is unset (C1 (i)), the documented defaults apply to every W key and mesh_path comes from, in this order: **(a) the fieldset**: the `encoding["source"]` that xarray recorded on the node-coordinate variables of the grid whose node lon / lat (2) compares (sgrid `node_coordinates`, i.e. lon and lat = the user's glamf and gphif renamed by nemo_to_sgrid); the candidate is accepted iff both variables carry a non-empty source string, the two are equal, `convert_mesh(candidate)` returns without raising, and its glamf, gphif equal the fieldset's node lon / lat bit for bit (the check of (2)); then config = `resolve_run_config({"mesh_path": candidate})`; otherwise (no source, two different sources, convert_mesh raised any `Exception`, nodes differ) (a) is **not accepted**, no error is raised for it, the reason is kept for the log (C6) and for the error of (c), and **(b) / (c)** follow: config = `load_run_config()`, which takes mesh_path from `PARCELS_KELP_MESH` (b; "" → ValueError "set but empty") or raises ValueError naming `PARCELS_KELP_CONFIG` and `PARCELS_KELP_MESH` (c), K3 adding the reason (a) was not accepted to that message; (2) mesh = `convert_mesh(config.mesh_path)`; its glamf, gphif must equal the fieldset grid's node lon / lat bit for bit (else ValueError "mesh_path does not match the fieldset", naming the mesh source: the config file, `PARCELS_KELP_MESH`; in case (a) this check is the acceptance test itself, so a mismatch there falls through to (b) instead of raising); the fieldset must hold U on (y_center, x) and V on (y, x_center) as nemo_to_sgrid makes them (v1.2), else ValueError; (3) d = `interface_depth`, H = `column_depth` (v1.5 W6), step_mesh = `build_step_mesh(mesh)`; (4) file_times = the fieldset's record times in s from record 0 (float64, v1.16 T1, T7); (5) dt = the execute dt in s, a positive (forward) or negative (backward) integer value (T3, OPEN-20 (a)); time_dir = sign(dt); the step gets abs(dt); (5a) dt divides every record spacing and the run start lies on the dt grid of the snapshots, else ValueError before any step: v1.35 R30 (OPEN-30, D-066 (3); amended 2026-11-22, P3-T1a, reason D-066 (3) (OPEN-30 decided by the human): item added; approved 2026-11-22 (D-073)); (6) the run window [t_run_start, t_end] must lie inside [file_times[0], file_times[-1]] in stop mode (v1.12 S13, ValueError before the first step), and t_end − t_run_start must be a whole number of steps (no clipped last step: Parcels' `_clip_dt_to_endtime` never clips on the KELP path; otherwise ValueError); (7) every particle's release time lies on a step boundary (T5); (8) SoA = `allocate_soa(capacity)` with capacity = the number of particles in Phase 2 (v1.19 sizing applies from Phase 3/4), filled by `release_into_soa` with the float64 positions of K8 in particle_id order, ids = Parcels' particle_id (v1.14 I3). Phase 3 (amended 2026-11-22, P3-T1a, reason ORCHESTRA G3.1 and this item's "v1.19 sizing applies from Phase 3/4": sentence added, the Phase 2 rule kept; approved 2026-11-22 (D-073)): capacity by v1.33 SL5 (`PARCELS_KELP_CAPACITY`, else this number), and the particles are written by the release write of v1.33 SL2 at step 0 (every particle due within one day of the start; the rest queued), which for every Phase 2 run writes all particles here as before. Later execute calls on the same set continue (step_i continues, T4). | a fieldset from another mesh file raises; with both variables unset the stock script's fieldset runs with mesh_source=fieldset (a), the same fieldset with the source removed runs from `PARCELS_KELP_MESH` (b) and raises naming both variables without it (c) (P2.G2.3 run_config_resolver; added 2026-11-22, P2-T1d, reason D-053); dt = 1200.5 raises; a runtime of 1000 s with dt 1200 raises; end after the last record raises before any step (S13) |
| K4 | Statics and element search | `StepMesh` = the Phase 1 ConvertedMesh plus KELP's element set (wet elements in np.nonzero order, then ONE ring of dry zero-velocity elements, v1.1 H5) with F-point corners SW, SE, NE, NW, and a search structure. `find_elements` returns KELP's containing element for every point, incl. exact edges and nodes (KELP's tie-break, v1.12 S9, R-007) and ring elements; -1 = in no element. A point whose lon or lat is not finite (NaN, ±inf) lies in no element: -1, without a search (clarified 2026-11-22, P2-T1f, D-054; P2-B1 observation; follows "-1 = in no element": KELP's grid-hash search has no defined result for such a point, its float → int cell index of a NaN is platform-dependent; every fixture point is finite). Analytic-index search only under v1.1 H8. Containment and local coordinates stay callable outside the step (v1.31 TR1; added 2026-11-22, P2-T1c, reason D-052 addition (2)). | P2.G2.1 step_mesh: elem_ji, corners == KELP static fixture; elements == KELP's at all fixture points |
| K5 | One step (step_i = 0, 1, ...; t = t_run_start + step_i·dt, exact, T3) | (0) Phase 3: the release write of v1.33 SL2 / SL4 / SL11 (amended 2026-11-22, P3-T1a, reason ORCHESTRA G3.1 (daily releases into free slots): item added; approved 2026-11-22 (D-073)); (1) `activate_pending(soa, step_i, t_run_start, dt)` (S10); (2) payload = `velocity_payload(t, file_times, config.on_exhausted, time_dir)` (idx_vel = idx_a; idx_vel_next = idx_b forward, idx_a backward, −1 steady; v1.16 "Payload indices and the step velocity"); the records idx_a and idx_b of the step's bracket (`resolve_time_bracket`) are each built once by `build_record_velocity` and cached while the bracket needs them (at most two resident in Phase 2); vel = record idx_vel on a collapsed bracket, otherwise KELP's time blend of records idx_a and idx_b at alpha with KELP's snaps (record idx_a itself if |alpha| < 1e-12, record idx_b itself if |alpha − 1| < 1e-12; v1.16 paragraph; a `RecordVelocity` with record = idx_vel and the blended u, v, w, built per step, not cached as a record); vel_next = the record idx_vel_next itself (None if −1) (amended 2026-11-22, P2-T1d, reason D-053 item (4); the blend is a clarification (D-054); was "vel = the RecordVelocity of payload.idx_vel, vel_next = that of idx_vel_next (None if −1), each built once ..."); (3) before = copy of kelp_status; `kelp_rk4_step(soa.lon, soa.lat, soa.z, soa.kelp_status, soa.failure_reason, soa.elem, step_mesh, vel, vel_next, payload.dt_to_next, abs(dt), time_dir)` in place (non-finite starts: v1.35 R31, OPEN-31, D-066 (4); amended 2026-11-22, P3-T1a, reason D-066 (4) (OPEN-31 decided by the human): pointer added; approved 2026-11-22 (D-073)) (clarified 2026-11-22, P2-T1f, D-054: time_dir must be +1.0 or −1.0, compared as float(time_dir) so the ints 1 / −1 pass; any other value, incl. 0.0 and NaN, makes `kelp_rk4_step` raise ValueError before any slot is changed; the run path always passes sign(dt), K3 (5), and KELP's step documents only these two values, nemo_cgrid.py:415-416. RETIRED slots: no later step evaluates a RETIRED slot and every SoA column of it (lon, lat, z, kelp_status, failure_reason, elem, state, particle_id, t_release, slot_state) keeps bit for bit the value it had at the end of the step in which it was retired, until RETIRED → FREE (Phase 3); `derive_parcels_state` is not applied to it; a slot deleted in a normal state stays (ALIVE, NONE), one deleted after 51 / 60 stays OUTSIDE with its reason (v1.30 U6, v1.13). `kelp_rk4_step` selects by kelp_status == ALIVE only and has no slot_state argument, so the run path keeps a RETIRED ALIVE slot out of the call; how is implementation-defined, provided no value of the slot differs after the call); (4) soa.state = `derive_parcels_state(before, soa.kelp_status, soa.failure_reason)` (v1.12); (5) Parcels-visible arrays of each live particle (mapped by particle_id, never by position): x, y, z = soa lon, lat, z cast to the pclass dtype (round to nearest), state = soa.state; (6) the user kernels after the KELP kernel, Parcels semantics (K6); (7) write-back and position update per v1.30; (8) unhandled error state: a state still 51 or 60 after the kernel list is reset to Success and the particle stays OUTSIDE, frozen in its slot (OPEN-12 (a): no exception on the KELP path, unlike stock `ErrorsToThrow`); (9) Parcels' t += dt (exact), outputs at outputdt as stock (the visible arrays are written; OPEN-13 (a)). Units: positions degrees / m positive down; t, dt s. Phase 6 tracer sampling enters as a separate pass between (4) and (5), on the end positions, with the same payload records (v1.31 TR4); nothing in (1)-(9) may prevent that (added 2026-11-22, P2-T1c, reason D-052 addition (2)). | P2.G2.1 per_step (step alone), trajectory (whole sequence); P2.G2.2 status_mapping (codes after (4)); P2.G2.3 user_writes (5)-(8) |
| K6 | User kernels after the KELP kernel | Run on the Parcels-visible arrays exactly as on the stock path, after K5 (5). Which particles they see (clarified 2026-11-22, P2-T1f, D-054; P2-B2 observation): in each step exactly the particles whose slot is ACTIVE after K5 (1)-(4), i.e. kelp_status ALIVE or OUTSIDE in v1 (an OUTSIDE particle stays ACTIVE, v1.13, and is passed on every later step with state Success, OPEN-12 (a), v1.30 U4); not PENDING ones (not yet released: v1.12 S10 "not executed", frozen at the release position; first seen in the step of their release_step) and not RETIRED ones (removed from Parcels' set, v1.30 U6). So no kernel sees a particle at a time before its release, as on the stock path. `particles.state` shows 51 / 60 in the step of the transition (v1.12 S2/S3, OPEN-12 (a)) and Success later; fields may be sampled through the Parcels API with stock behaviour (v1.21 OPEN-18 (a)). What their writes do: v1.30. | P2.G2.3 user_writes (4); G2.3 run: DeleteOnError logs only codes 51 / 60 |
| K7 | Test access | `kelp_state(pset)` returns the live SoA, `kelp_run_config(pset)` the resolved config (both ValueError before the first KELP-path execute). They are the only fork-internal accessors the kelpstep tests use. From Phase 3 `kelp_run_clock`, `kelp_release_queue` (v1.36) and `kelp_record_builds` (v1.42) of parcels.kelp.io.interfaces are test accessors too (runloop, output and the P3a kelpstep files) (amended 2026-11-22, P3-T1b, reason the part-A marker; approved 2026-11-22 (D-073)). | P2.G2.1 trajectory reads the float64 state through `kelp_state` after each 4 h segment |
| K8 | Float64 release positions (OPEN-13 (a) consequence) | `ParticleSet.__init__` and `ParticleSet.add` keep the caller's x, y, z (and release times) widened to float64 (`np.asarray(v, dtype=np.float64)`, exact for float32 and float64 input) in arrays alongside the pclass arrays, used to fill the SoA at K3 (8); the pclass arrays hold the pclass-dtype cast, as stock. So a stock script with the default float32 `Particle` starts the KELP path from the exact float64 release values (as KELP reads them). | P2.G2.1 soa_layout (5): default Particle, one step == per-step fixture at t = 0 within 1e-6 m (a float32 start misses by up to 0.85 m) |
| K9 | Never | The KELP path never imports `kelp` (v1.18 PK3), never evaluates the fieldset's U / V / W interpolators for advection (the step reads RecordVelocity), never raises Parcels' field errors for the KELP step (v1.12 rules), and does not change the stock path. | static scan (v1.18 PK3); a monkeypatched `fieldset.UVW.__getitem__` that raises is never called during a KELP-path step |
| K10 | Math mode of the CPU step (v1.17 applied to Phase 2) | fastmath off on every `@njit` of parcels.gpu.step and parcels.kelp.run (v1.17 M1); no FMA contraction (M2; Numba CPU without fastmath does not contract, the M2 probe proves it on the CPU build); float64 only, IEEE division and sqrt (M3); KELP's operation order (M5: d = b1·k1 + b2·k2 + b3·k3 + b4·k4 left to right; KELP's `sum` starts from the integer 0, which changes no value except the sign of a zero, irrelevant under the comparison rule). **cos**: the fork computes each transcendental with the same implementation KELP uses at that call site. KELP's step is NumPy-vectorised around a Numba core: where KELP evaluates cos on an array with NumPy (e.g. `I._z0(lat)` in the stage factor, nemo_cgrid.py:466), the fork calls `np.cos` on the stage-latitude array too, not `math.cos` inside a Numba loop, because NumPy may dispatch float64 cos to its own SIMD loops (e.g. on AVX-512 CPUs) whose last bit can differ from libm's; where KELP calls cos inside a Numba function, the fork does the same in Numba. The numerics-engineer lists every libm / NumPy transcendental call of KELP's RK4 3-D path with its implementation in P2-B1's report (v1.17 M4 asked for this list). The P2.G2.1 per_step threshold (1e-6 m) absorbs an ulp difference with 9 decades of margin, so a mismatch shows only in the reported bit-identical count, expected 100 % (exact_expected true). GPU (Phase 4): v1.17 unchanged. | P2.G2.1 per_step reports the count of bit-identical particles; the v1.17 M2 probe on the CPU build returns 0.0 |

### v1.25 Run config (v1.5 W8 resolver)

Written 2026-11-22 (P2-T1b), reason D-049, v1.5 W8 (D-048 item 2; P2-T1a left the resolver stub to P2-T1b);
contract v1, approved 2026-11-22 (D-052); written for OPEN-24 (a), approved, with D-052 addition (1) folded in
(2026-11-22, P2-T1c, reason D-052): C1 states the three cases of the variable (unset → documented defaults, no
config file needed, no error), C3 holds the one list of documented defaults, C6 covers the unset case. The mesh
path of the unset case, OPEN-29, is resolved by the human (D-053) and written into C1 (i), C3, C4 and C6 (2026-11-22,
P2-T1d, reason D-053; was "is OPEN-29 (v1.23, pending human)"); the empty-string rule of C1 (iii) is approved
(D-053). Stubs: `KelpRunConfig`, `resolve_run_config`, `load_run_config`, `RUN_CONFIG_ENV` and the new unbound
constant `MESH_ENV` in src/parcels/kelp/run/interfaces.py (docstrings state the same; no signature changed).

| # | Convention | Statement (types, units) | Cell-level test idea |
|---|---|---|---|
| C1 | Source | A KELP-path run takes its config from the environment variable `PARCELS_KELP_CONFIG` (stdlib `tomllib`, top-level table; no new dependency). The user script is not changed (G2.3); the variable, if used, is set by the user's shell, job file or test harness. Decided by `load_run_config` at K3 (1), before any step, in three cases (amended 2026-11-22, P2-T1c, reason D-052 addition (1); was "Unset variable, missing file or invalid TOML: ValueError naming `PARCELS_KELP_CONFIG`"): **(i) unset** (the name is absent from the environment): no file is read and no error is raised for the missing config; the documented defaults of C3 apply to every W key and to on_exhausted, so the production W is continuity + fixw and an unmodified Parcels script with the KELP kernel runs without any config file. `mesh_path` comes from, in this order (OPEN-29 resolved by the human, D-053; written 2026-11-22, P2-T1d, reason D-053; was "the mesh path of case (i) is OPEN-29 (v1.23, pending human)"): **(a) the fieldset**: the file xarray records as the source of the fieldset's node lon / lat (the user's glamf / gphif; `encoding["source"]` of both node-coordinate variables, equal), accepted only if v1.24 K3 (2)'s bitwise node check passes on it (K3 (1) states the acceptance test; a source that is absent, ambiguous, unreadable as a derived mesh or whose glamf / gphif differ is not accepted and raises nothing by itself); **(b) the environment variable `PARCELS_KELP_MESH`** (module constant `MESH_ENV`), read only when (a) is not accepted: its value is the mesh path (no file is read for the config; set to "" → ValueError naming `PARCELS_KELP_MESH`, "set but empty", same reason as (iii)); **(c)** neither → ValueError whose message names both `PARCELS_KELP_CONFIG` and `PARCELS_KELP_MESH` (and, at K3, why (a) was not accepted). (a) is done by K3 (it needs the fieldset); `load_run_config(environ)` holds (b) and (c), so `load_run_config(environ={})` raises (c), and `load_run_config(environ={"PARCELS_KELP_MESH": p})` returns the defaults with mesh_path p. A wrong mesh file from (b) still fails K3 (2) with ValueError. **(ii) set to a non-empty value**: it names the TOML file (minimal file: `mesh_path = "<derived mesh>"`); missing keys get the C3 defaults per key. A set variable never falls back to the defaults; errors are ValueError whose message contains `PARCELS_KELP_CONFIG`, the path and the case: the file does not exist ("does not exist"); it exists but cannot be read, e.g. a directory or no read permission ("cannot be read", with the OSError text); it is not valid TOML or not UTF-8 ("not valid TOML", with the tomllib message). The file's `mesh_path` rules; `PARCELS_KELP_MESH` is not read (sentence added 2026-11-22, P2-T1d, reason D-053). **(iii) set to the empty string**: ValueError naming `PARCELS_KELP_CONFIG` ("set but empty"), not the defaults (reason: a job line `PARCELS_KELP_CONFIG=$CFG` with CFG unset means a file was intended; running the production defaults instead would hide that). Approved by the human (D-053; mark added 2026-11-22, P2-T1d); the same rule holds for `PARCELS_KELP_MESH` = "" in case (i) (b). Where the defaults are documented: C3 (this contract) and the docstrings of `load_run_config` and `resolve_run_config` (src/parcels/kelp/run/interfaces.py), which carry the same list. | (i) (rewritten 2026-11-22, P2-T1d, reason D-053; was "`load_run_config(environ={})` raises no error ... (mesh_path: OPEN-29)") through `ParticleSet.execute` with both variables unset: (a) the stock script's fieldset → no error, `kelp_run_config(pset)` = (mesh_path = the derived mesh file, CONTINUITY, FIXW, None, "stop"), log `mesh_source=fieldset`; (b) the same fieldset with the source removed from lon / lat and `PARCELS_KELP_MESH` = the derived mesh → same config, `mesh_source=env`; a source naming a non-mesh file plus `PARCELS_KELP_MESH` → (b) as well; (c) source removed, `PARCELS_KELP_MESH` absent → ValueError naming both variables; `PARCELS_KELP_MESH` = "" (source removed) → ValueError "set but empty"; at function level `load_run_config(environ={"PARCELS_KELP_MESH": p})` → defaults with mesh_path p, `load_run_config(environ={})` → ValueError naming both; (ii) a path that does not exist, a directory, a file with invalid TOML each raise ValueError naming the variable, the path and the case; a file with only mesh_path resolves (and wins over a set `PARCELS_KELP_MESH`); (iii) `environ={"PARCELS_KELP_CONFIG": ""}` raises (P2.G2.3 run_config_resolver) |
| C2 | Keys | `mesh_path` (string, required: the derived NEMO mesh of section 4); `w_source` ("continuity" \| "file"); `w_surface` ("residual" \| "fixw"); `w_file` (string: the raw grid_W file, required iff w_source is "file", refused otherwise); `on_exhausted` ("stop" \| "cycle", default "stop"). `resolve_run_config` also accepts the WSource / WSurface members (programmatic use). Unknown keys are refused (a typo such as `w_surfce` must not fall back to a default). | each refusal case raises ValueError naming the key |
| C3 | Defaults (v1.5 W8, D-048 item 2) | Per key: a missing `w_source` → CONTINUITY, a missing `w_surface` → FIXW, independently (a config with only `w_surface = "residual"` gives continuity + residual). The defaults are applied in `resolve_run_config` only (case (i) of C1 applies the same list); `w_at_seam` keeps both arguments required (P2-T1a). **Documented defaults** (the one list; added 2026-11-22, P2-T1c, reason D-052 addition (1)): `w_source` = "continuity", `w_surface` = "fixw" (production W, D-048 item 2), `w_file` = none (only "file" needs it; "file" is never a default), `on_exhausted` = "stop" (v1.16 T2), `mesh_path` = no default (required in a file; case (i): (a) the fieldset's recorded source if K3's node check passes, else (b) `PARCELS_KELP_MESH`, else (c) ValueError, C1; amended 2026-11-22, P2-T1d, reason D-053, was "case (i): OPEN-29"). They hold for a file that omits a key and for a run without a file (C1 (i)); parity runs never rely on them (C5). | {mesh_path} → (CONTINUITY, FIXW); {mesh_path, w_surface = "residual"} → (CONTINUITY, RESIDUAL); {mesh_path, w_source = "file", w_file} → (FILE, FIXW) |
| C4 | Values | Strings are compared exactly (lower case, the enum values); anything else (other spelling, number, list) → ValueError naming the key and the allowed values. Paths are stored as given (str); existence is checked at K3 (ValueError naming the key and the path). A mesh path from `PARCELS_KELP_MESH` is stored as given; one inferred in case (a) is stored as xarray recorded it (sentence added 2026-11-22, P2-T1d, reason D-053). | "Continuity" raises; a missing mesh file raises at execute, naming mesh_path |
| C5 | Parity runs | Every run or fixture compared with KELP (P2.G2.1, P2.G2.2, the p2 fixtures' fork side, later G3.2b / P4 comparisons) writes `w_source = "continuity"` and `w_surface = "residual"` explicitly; no parity test relies on a default (v1.5 W8). Only G2.3's user-script run uses the defaults, and it compares with no KELP output. | the kelpstep tests' TOML files contain both keys (review item for the test freeze); run_config_resolver's execute part shows the default differs from residual |
| C6 | Record | At K3 the resolved config is logged once at INFO on the `parcels` logger as `KELP path: mesh_path=<path> w_source=<value> w_surface=<value> on_exhausted=<value> mesh_source=<source>` and kept for `kelp_run_config(pset)`; from Phase 3 the resolved pair is also an output attribute (Phase 3 contract step, with v1.18 PK4). The same line, with the default values, is logged in case (i) of C1 (no config file) (sentence added 2026-11-22, P2-T1c, reason D-052 addition (1)). `mesh_source` (field appended at the end of the line 2026-11-22, P2-T1d, reason D-053; the fields before it are unchanged) is `file` (case (ii): mesh_path from the `PARCELS_KELP_CONFIG` file), `fieldset` (case (i) (a)) or `env` (case (i) (b): `PARCELS_KELP_MESH`). When (a) was tried and not accepted, one more INFO line on the same logger, just before it, gives the reason: `KELP path: mesh not inferred from the fieldset: <reason>` (no source recorded / sources differ / convert_mesh raised <type: message> / glamf, gphif differ). `KelpRunConfig` gets no new field (the source is run metadata in the log; the Phase 3 contract step decides whether it also becomes an output attribute). Phase 3: the resolved pair, mesh_path, mesh_source, w_file and on_exhausted are schema-metadata keys of every KELP-path output file (v1.39 O7 (2); amended 2026-11-22, P3-T1b, reason ORCHESTRA G3.2a; approved 2026-11-22 (D-073)). | P2.G2.3 user_script_runs finds the line with continuity / fixw and `mesh_source=fieldset` in the script's output; run_config_resolver checks `mesh_source=` for cases (a), (b) and a TOML run |

### v1.26 Forcing at the seam per record; T/S/W reader

Written 2026-11-22 (P2-T1b), reason D-049 (brief item 3: what the fork does with the converted mesh, fluxes and
continuity W) and v1.7 L3 / L5 "from Phase 2" (D-046 item 3, D-050 item 4); contract v1, approved 2026-11-22
(D-052). F5 and R6 point to the tracer-room note v1.31 TR3 (added 2026-11-22, P2-T1c, reason D-052 addition (2)).
F4, F5: the records in use are the bracket's and the step velocity may be their blend (2026-11-22, P2-T1d, reason
D-053 item (4); clarification (D-054)).
Stubs: `build_record_velocity`, `read_tsw` (parcels.kelp.run.interfaces), `RecordVelocity`
(parcels.gpu.step.interfaces). Every function named here except those two is a Phase 1 contract function, used
unchanged.

| # | Convention | Statement (sign, units) | Cell-level test idea |
|---|---|---|---|
| F1 | U, V of a record | u, v = `face_velocities_from_sgrid(ds, record, mesh)` (v1.2, v1.7), ds = a Dataset holding the fieldset's U and V DataArrays with nemo_to_sgrid's dims (U on (y_center, x), V on (y, x_center)); record = 0-based index on the time axis (= index into file_times). (K, ny, nx) float64, m/s, positive towards +i / +j, the stored float32 widened exactly, 0.0 on land and at k ≥ face level. The stock script's `fillna(0.0)` (oracle/golden_parcels.py:18-20) changes no value the KELP path uses (KELP decodes those NaN to 0.0 too, v1.7 L1 / L3); on such data the L3 NaN refusal cannot fire (the user removed the markers), which is accepted. | P2.G2.1 record_forcing (a) raw and (b) fillna'd: u, v == KELP-reader fixture bitwise, records 0, 10 |
| F2 | Fluxes | flux_u, flux_v = `face_fluxes(u, v, mesh)` ((u·e2u)·e3u, (v·e1v)·e3v, m³/s, v1.6 P3), used only to build continuity W. The step itself takes u, v and the mesh statics, as KELP's step takes its VelocityField and mesh. | via F3 (w equals w_cont bitwise) |
| F3 | W of a record | CONTINUITY: w_cont = `w_from_continuity(flux_u, flux_v, mesh.area, mesh.nlev)` (v1.5 W2); FILE: w_file_up = `read_tsw(config.w_file, "vovecrtz", record, mesh)` (R6). Then w = `w_at_seam(w_cont or None, w_file_up or None, config.w_source, config.w_surface, d, H, mesh.nlev)` with d, H of K3 (v1.5 W3-W6, W9, W11). (K+1, ny, nx) float64, m/s, positive DOWN, 0.0 at k ≥ nlev. Continuity + residual gives KELP's w bit for bit (W11: RESIDUAL returns its input). The FILE source needs a W file whose time axis equals the fieldset's (else ValueError at K3). "Time axis equals" means: the W file's record times (time_counter decoded by its CF units and calendar, as xarray decodes the fieldset's) equal the fieldset's record times element by element, same count; a record count alone does not satisfy it (sentence added 2026-11-22, P3-T1b, reason audit A2-1, clarification (D-054), ratified, D-073; the code must follow it, v1.41 AU6; approved 2026-11-22 (D-073)). | P2.G2.1 record_forcing: w (continuity, residual) == fixture w_cont; w (continuity, fixw) == surface_fix(w_cont, d, H, nlev)[0] |
| F4 | RecordVelocity | `RecordVelocity(record, u, v, w)`, all float64, shapes as F1 / F3: the fork's form of KELP's VelocityField (u, v face rasters, w on interfaces) of the default float64 reader that made the p0 golden (v1.9 velocity-dtype note; checked by P2.G2.1 golden_content: no velocity_float32 key). Never float32 on the parity path (v1.17 M3). The blended step velocity of an interpolated bracket (v1.16 "Payload indices and the step velocity", KELP's `LazyLerpField`) is passed to `kelp_rk4_step` as a `RecordVelocity` too, with record = idx_vel (= idx_a, KELP's file_idx) and the blended float64 u, v, w (sentence added 2026-11-22, P2-T1d, reason D-053 item (4); clarification (D-054); no field changed). | kelp_rk4_step raises ValueError on a float32 u |
| F5 | Records in use | A step needs the two records of its bracket, idx_a and idx_b (v1.16 T2 and the paragraph "Payload indices and the step velocity": vel is their blend between snapshots, vel_next is idx_b forward and idx_a backward; one record if the bracket is collapsed) (amended 2026-11-22, P2-T1d, reason D-053 item (4), clarification (D-054); was "the records of its payload (idx_vel, idx_vel_next; v1.16 T2)", which misses idx_b on a backward step); each record is built once per run while needed (cache keyed by record); the blended vel is computed per step from the two cached records and is not a cache entry. Phase 2 keeps at most the two current records; the ring of v1.19 B4 is Phase 4/5. The cache is keyed by record index and can hold a second per-record object for the same records (Phase 6 tracers, v1.31 TR3). | a 10-day run builds each of the 11 W10 records exactly once (counter on build_record_velocity, P2.G2.1 trajectory, informative); from Phase 3 gated exact through the accessor `kelp_record_builds` (P3a G2.1a record_builds, v1.41 AU4, OPEN-46 (a); amended 2026-11-22, P3-T1b, reason audit A4-3 (2); approved 2026-11-22 (D-073)) |
| R6 | T/S/W reader (v1.7 L2 / L3 / L5 "from Phase 2") | `read_tsw(path, variable, record, mesh)`: opens the raw file with masking and scaling off; L5 dtype / scale_factor / add_offset check first (ValueError containing "packed"); `decode_land` with kind T (votemper), S (vosaline), W (vovecrtz) and the variable's _FillValue (else NC_FILL_FLOAT32); then a land marker (fill or NaN) at a derived wet point raises ValueError naming variable, record and (k, j, i): T, S at k < nlev[j, i] of an element cell (1 ≤ j < ny, 1 ≤ i < nx), W at interface k < nlev[j, i]; finite raw values at derived land points (E_T, rule 4) pass. Returns (K, ny, nx) as stored (float32), land NaN; W in the file convention (m/s, positive UP; `w_at_seam` flips and widens). Units: °C, PSU, m/s. Used in Phase 2 by the FILE source only (T and S sampling: Phase 6, OPEN-26 (a); it is the reader the Phase 6 tracer record of v1.31 TR3 uses). | P2a.G1.1a tsw_wet_point_refusal (test_g11a_tsw_refusal.py): planted fill / NaN at wet T and W points raise; at k = nlev accepted; packed copies refused |

### v1.27 Phase 2 interfaces and binding

Written 2026-11-22 (P2-T1b), reason D-049 (v1.21 "Phase 2 interfaces (stubs)"), binding rule of v1.8 (D-046);
contract v1, approved 2026-11-22 (D-052; docstrings amended by P2-T1c, reason D-052 additions (1) and (2), no
signature, field or `_CONTRACT_NAMES` change; docstrings amended and the unbound constant `MESH_ENV` added by
P2-T1d, reason D-053 / D-054, no signature, field or `_CONTRACT_NAMES` change; docstrings amended by P2-T1f,
2026-11-22, clarifications (D-054) after BUILD, no signature, field, binding or `_CONTRACT_NAMES` change). Stubs only (typed signatures, shapes, dtypes, units, docstrings,
`raise NotImplementedError`) plus the v1.8 binding block at the end of each new file.

| File | Owner | Implementation module | Contents (`_CONTRACT_NAMES`) | Gate |
|---|---|---|---|---|
| src/parcels/kelp/run/interfaces.py (new package `parcels.kelp.run`) | integration-engineer | src/parcels/kelp/run/_run.py (`parcels.kelp.run._run`) | 20 names: `KelpStatus`, `FailureReason`, `SlotState` (v1.12, v1.13 enums), `KelpRunConfig`, `resolve_run_config`, `load_run_config` (v1.25), `KelpParticleSoA`, `allocate_soa`, `release_into_soa`, `activate_pending` (v1.13 ST1-ST8, v1.16 T5), `derive_parcels_state` (v1.12), `TimeBracket`, `resolve_time_bracket`, `VelocityPayload`, `velocity_payload` (v1.16 T2), `read_tsw` (v1.26 R6), `build_record_velocity` (v1.26 F1-F4), `AdvectionRK4_3D_KELP` (v1.24 K1), `kelp_state`, `kelp_run_config` (v1.24 K7). Not bound: `RUN_CONFIG_ENV`, `MESH_ENV` (constant added 2026-11-22, P2-T1d, reason D-053; not a contract name, the 20 names are unchanged), type aliases. | G2.1, G2.2, G2.3; P2a G1.1a (read_tsw) |
| src/parcels/gpu/step/interfaces.py (new package `parcels.gpu.step`) | numerics-engineer | src/parcels/gpu/step/_cpu.py (`parcels.gpu.step._cpu`) | 5 names: `RecordVelocity` (v1.26 F4), `StepMesh`, `build_step_mesh`, `find_elements` (v1.24 K4), `kelp_rk4_step` (v1.24 K5 (3); Numba `@njit` port of KELP's `nemo_cgrid3d_step` RK4 path, fastmath off, v1.17) | G2.1 (per_step, step_mesh), G2.2 |

Front-end files edited in BUILD (not interfaces; integration-engineer): src/parcels/_core/kernel.py and
src/parcels/_core/particleset.py (v1.24 K2, K3, K5, K8, v1.30), src/parcels/kernels/__init__.py (K1 re-export from
`parcels.kelp.run.interfaces`). Phase 1 files (parcels.kelp.interfaces / _conversion, parcels.gpu.interfaces /
_wfield) are not changed: no Phase 2 name is added to a Phase 1 `_CONTRACT_NAMES`.

Binding (the v1.8 rules 1-5, applied per new file):
1. Package reason: a Phase 2 name added to a Phase 1 interfaces file would make the existing Phase 1 implementation
   module fail rule 4 ("missing") at import, which turns every closed Phase 1 test into an ImportError until BUILD
   delivers the name. New packages keep Phase 1 untouched. `parcels.kelp.run` is the data / integration side (run
   config, SoA, status, clock, forcing per record), `parcels.gpu.step` the numerics side (the step; the Phase 4 CUDA
   build implements the same five names in another module, named by the Phase 4 contract step).
2. Until the implementation module exists (`importlib.util.find_spec` returns None) the stubs stay and every
   kelpstep test FAILS with NotImplementedError. The kelpstep tests (and test_g11a_tsw_refusal.py) import the
   interfaces modules with a plain `import` (never `pytest.importorskip`), so an ImportError raised by the binding
   (a missing or mismatching name, a re-exported stub) is a collection error, i.e. FAIL, never SKIP.
3. An existing implementation module is imported unguarded; every contract name must be defined by it and match
   its stub (functions: parameter names, kinds, defaults, Numba `py_func` checked; dataclasses: fields, defaults,
   frozen flag, public attributes such as `KelpParticleSoA.capacity`; enums: members and values).
4. An implementation module never imports its own interfaces module. It may import the OTHER side's interfaces
   module (`_run` uses `parcels.gpu.step.interfaces.kelp_rk4_step` / `RecordVelocity` and
   `parcels.gpu.interfaces.WSource` / `w_at_seam`; `_cpu` uses `parcels.kelp.interfaces.ConvertedMesh`), so that
   the objects it builds are the bound ones. `_cpu` uses the integer code values of v1.12, not the enums of
   `parcels.kelp.run`, to avoid an import cycle.
5. `__init__.py` of `parcels.kelp.run` and `parcels.gpu.step` is optional (namespace subpackages work); if added, it is
   empty or imports only `.interfaces`, and never imports `kelp` (v1.18 PK3).
6. Neither interfaces file imports another interfaces or implementation module at run time (cross-references are
   under `typing.TYPE_CHECKING`), so importing a stub file never triggers another binding.

### v1.28 Phase 2 fixtures (oracle-keeper)

Written 2026-11-22 (P2-T1b), reason D-049 (v1.21 "fixture formats"), D-036 (time-bracket fixture), D-038 (per-step
fixture), D-033 (edge-case fixture), audit I5-1 (script hashes), I2-6 (golden content); contract v1, approved
2026-11-22 (D-052). Produced with **unmodified KELP** in the oracle env via `orchestra/bin/run-oracle` by
scripts in oracle/ (proposed: oracle/p2_kelp_step.py, oracle/p2_kelp_edge.py, oracle/p2_kelp_bracket.py), listed in
the golden manifest. npz written with `np.savez` (uncompressed). Every KELP comparison here is continuity + residual
(KELP's own W; v1.5 W8). Sizes: well under 50 MB in total.
Amended 2026-11-22 (P2-T1d, reason D-053 items (3), (4) and D-054): the R-007 point by the rule of v1.12 "R-007 edge
point" (F-S probes, F-E S9); the payload index semantics (F-P, F-E, F-B); and two clarifications (D-054), following
the p0 golden run: the KELP mesh setup and the F-P start states (paragraph "Mesh setup and start states" below the
table). No case count, step count, column, tolerance or self-check threshold changed.
Amended 2026-11-22 (P2-T1e, reason D-057 / D-058): F-E design rules S5 (D-057 (1)), the open-edge skip for S2 / S3 /
S8 (D-057 (2)) and the S3 distance sweep (D-058, the candidate family of P2-T2c, orchestra/reports/
P2-T2c-oracle-keeper.md), with the matching F-E self-checks and the `info` fields `skipped_edges` and `s3_sweep`.
No case-count rule, step count, column, tolerance or self-check threshold changed.

```
~/data/golden/p2/
  kelp_step/PROVENANCE.json
  kelp_step/static.npz     elem_ji (E, 2) i8: KELP's mesh elements in KELP order (wet, np.nonzero order, then the
                           ONE dry ring, v1.1 H5); n_wet () i8; corner_lon, corner_lat (E, 4) f8 (SW, SE, NE, NW);
                           probe_lon, probe_lat (Q,) f8 and probe_elem (Q,) i8 (KELP find_nearest_nodes +
                           find_containing_elements; -1 = none), Q >= 2000: >= 500 F nodes (bitwise glamf/gphif),
                           >= 500 midpoints of shared element edges (one coordinate bitwise a node value), >= 500
                           random interior points, >= 200 points within 0.1 cell outside the ring, and the R-007 edge
                           point (x, y) of v1.12 "R-007 edge point" (x = glamf[:, 256] = -79.70833587646484, y the
                           edge midpoint of row j*; P2-T1d, D-053; was "x = -79.708336 with its P0-T6 latitude");
                           info (JSON str: KELP attribute names read, mesh options cgrid / shrunk, mesh setup
                           exact_nearest / grid_hash_cell, j*, KELP version)
  kelp_step/start_hHHH.npz for HHH = 000, 024, ..., 240 (11 files):
                           t () f8 s since record 0; step_i () i8 = t / 1200; lon, lat, z (P,) f8 (P = 10000, golden
                           array order = particle_id); status (P,) i4; failure_reason (P,) i1; elem0 (P,) i8 (KELP start
                           element, -1 none); idx_vel () i8 (= idx_a, KELP's file_idx), idx_vel_next () i8 (idx_b
                           forward; -1: KELP passes no vel_next), dt_to_next () f8; dt () f8 = 1200.0;
                           time_dir () f8 = 1.0;
                           out_lon, out_lat, out_z (P,) f8; out_status (P,) i4; out_failure_reason (P,) i1;
                           out_u, out_v, out_w (P,) f8 (KELP's diagnostics); info (JSON str)
  kelp_edge/PROVENANCE.json
  kelp_edge/cases.npz      case (C,) U32 (name); row (C,) U4 ("S1".."S10"); release_step (C,) i8 (-1 = immediate);
                           lon, lat, z (C, 4) f8 (index 0 = start, n = after step n); status (C, 4) i4;
                           failure_reason (C, 4) i1; elem0 (C,) i8; t (4,) f8 = 0, 1200, 2400, 3600;
                           idx_vel, idx_vel_next (3,) i8 and dt_to_next (3,) f8 (payload per step: (0, 1) each
                           step); info (JSON str: per case the design rule applied and the chosen (j, i, k); KELP's
                           alpha per step; j* of the R-007 edge point; skipped_edges and s3_sweep of the F-E rules,
                           P2-T1e, D-057 (2) / D-058)
  kelp_bracket/PROVENANCE.json
  kelp_bracket/bracket.npz file_times_w10 (11,) f8 = 0, 86400, ..., 864000; file_times_one (1,) f8 = 0;
                           query t (Q,) f8, direction (Q,) i1, mode (Q,) U5 ("stop" / "cycle"), times (Q,) U3 ("w10" /
                           "one"); none (Q,) bool; idx_a, idx_b (Q,) i8; t_a, t_b, t_wrapped (Q,) f8 (undefined where
                           none); idx_vel, idx_vel_next (Q,) i8 (v1.16 "Payload indices and the step velocity");
                           dt_to_next (Q,) f8
```

| # | Fixture | KELP calls and rules | Self-checks (else the oracle-keeper stops and reports) |
|---|---|---|---|
| F-S | kelp_step/static.npz | Mesh: `NemoReader.load_mesh` on the derived mesh (cgrid, shrunk), as the P1 kelp_dump.py, then the mesh setup of the p0 golden run (paragraph "Mesh setup and start states" below; clarification (D-054), P2-T1d); elements and corners from the KELP mesh object (attribute names recorded in info); probe elements with `kelp.core.mesh.find_nearest_nodes` then `find_containing_elements`. Probe set: the R-007 edge point (x, y) and, among the F nodes, its lower node, by v1.12 "R-007 edge point" (P2-T1d, reason D-053). | the first n_wet rows of elem_ji equal ~/data/golden/p1/kelp_reader/static.npz elem_ji; the corners of those rows equal its F0..F3 |
| F-P | kelp_step/start_hHHH.npz (P2.G2.1 per_step) | Start state at t = 24·HHH·3600 s: t = 0 from the golden's release_lon / lat / z (ALIVE, NONE); later t from the p0 golden record whose time equals t (by value, v1.16 T6), lon, lat, z float64, status and failure_reason as stored; if the golden does not store failure_reason, the oracle-keeper re-runs oracle/golden_kelp.py's config with KELP to those times and stores the ParticleState (lon, lat, z must equal the golden bit for bit). Velocities: KELP's reader as in run_tracking (Fdrift3D, default float64 dtype) for the records of the payload. Payload: the one KELP's run loop builds for a step starting at t (`_resolve_time_bracket` and `_build_vel_payload`, temporal_interp on, stop mode); stored as idx_vel = KELP's file_idx (idx_a), idx_vel_next = the record index of the returned vel_next (idx_b forward, −1 for None), dt_to_next as returned (0.0 for None) (v1.16 "Payload indices and the step velocity"; P2-T1d, reason D-053 item (4)); every F-P start lies on a snapshot, so alpha = 0 and vel is record idx_vel itself. Step: `kelp.numerics.integrators.rk4_step(state, vel, mesh, 1200.0, 1.0, uv_interp="nemo_cgrid", vel_next=..., dt_to_next=...)` (dispatches to `nemo_cgrid3d_step`, integrators.py:6027-6029) on a ParticleState with nearest_node −1 and failure_reason set. elem0 from `find_containing_elements`. The 240 h state uses the collapsed last-record bracket (idx_vel == 10, KELP's steady fallback). | (1) the start states equal the golden records bit for bit; (2) 12 consecutive fixture-style steps from t = 0 reproduce the golden record at t = 14400 s bit for bit (lon, lat, z, codes): the payload use equals run_tracking's; (3) no NaN in out_lon / out_lat / out_z |
| F-E | kelp_edge/cases.npz (P2.G2.2 status_mapping) | Three steps from t = 0 (payload of t = 0, 1200, 2400 s; records 0 and 1), same step call as F-P; release_step through ParticleState.release_step and KELP's NOT_RELEASED rule. Design rules (positions on the Peru crop, record 0; the fixture records what KELP does, cases are labelled by KELP's outcome): S1: 3 interior wet points at 300 m; S2 / S3 / S8: per open edge (S, N, W) particles at distances 0.05, 0.2, 0.45, 0.9 and 1.1 × dt·abs(normal velocity) inside the edge where the flow leaves, at 10 m and 300 m; **open-edge skip** (added 2026-11-22, P2-T1e, reason D-057 (2)): an open edge with no edge element where the flow leaves at a design depth (the outward normal velocity this rule places its particles by is > 0 nowhere on that edge at that depth) gets no case at that depth, and the skip is recorded in `info["skipped_edges"]`, a list of objects {"edge": "S" / "N" / "W", "z_m": the design depth in m, "n_edge_elements": the wet edge elements tested, "n_outflow": 0} ([] if nothing is skipped; on W10 the N edge at 10 m, P2-T2b); >= 1 S2 case per open edge is still required (over both depths and the S3 sweep); **S3 sweep** (added 2026-11-22, P2-T1e, reason D-058: the candidate family of P2-T2c that found the natural S3 case; the fixture script re-runs it, the start is not hard-coded; float64, expressions in the order written): per open edge, its edge elements are the wet KELP elements of row j = 1 (S), row j = ny − 1 (N), column i = 1 (W), in KELP element order; for each edge element, the along-edge fractions a ∈ {0.1, 0.3, 0.5, 0.7, 0.9} (5 distinct positions) and every wet level k = 0, …, nlev − 1 (KELP's nlev raster at (j, i)) at mid-depth z = 0.5·(zw[k] + b), b = zw[k + 1] for k < nlev − 1 and zw[k] + e3b for k = nlev − 1 (KELP mesh zw and the column's e3b); a probe at the element fraction (u, v) = (a, 1e-4) for S, (a, 1 − 1e-4) for N, (1e-4, a) for W, lon = (1 − v)·((1 − u)·L_SW + u·L_SE) + v·((1 − u)·L_NW + u·L_NE) and lat the same with the corner latitudes (corners as in static.npz); one rk4_step from the probe (same call as F-P) gives KELP's u, v diagnostics (the first-stage velocity); where the outward normal velocity vn = −v (S), v (N), −u (W) is > 0, candidates at d = f·dt·vn m inward of the probe for f = round(0.80 + 0.01·n, 2), n = 0, …, 40 (`np.round(np.arange(0.8, 1.2001, 0.01), 2)`): S lat + d / M, N lat − d / M, W lon + d / (M·cos(deg2rad(lat))) with the probe's lat, M = `kelp.core.geometry.METERS_PER_DEG_LAT`, z unchanged; every candidate is stepped once and labelled by KELP's step-1 codes, (3, 2) → S3, (3, 1) → S2, (1, 0) → S8. Kept in cases.npz (each then run 3 steps like every case): every (3, 2) candidate; for each of them its f-neighbours f ± 0.01 (same element, a and k) whatever their outcome; per open edge the first 2 (3, 1) and the first 2 (1, 0) candidates in sweep order (edge element, a, k, f ascending); the others are counted, not stored. `info["s3_sweep"]`: per edge the numbers of probes, outflow probes and candidates per outcome; per kept case the edge, (j, i), a, k, f and vn; per (3, 2) case margin_k4_m and margin_end_m, the signed perpendicular distance (m, positive inside) of the 4th RK4 stage point and of the end point from the straight line through the element's two corners on the open edge (S: SW–SE, N: NW–NE, W: SW–NW) in the local plane x = lon·M·cos(deg2rad(lat of the point)), y = lat·M, the stage points from a replica of `nemo_cgrid3d_step`'s stage loop built from KELP functions only (P2-T2c; information, not gated). On W10 the sweep re-finds the P2-T2c case (W edge, element (127, 1), k = 4, start (−101.0408590090663, −20.42011585235596, 5.10017395292553 m), k4 ≈ 3e-5 m inside, end ≈ 7e-5 m outside the edge): knife-edge, but 30-70 × the P2.G2.1 per_step abs 1e-6 m, so a CPU fork within that tolerance classifies it as KELP does; a GPU build may not (RISKS R-009, Phase 4). If a later data set yields no natural (3, 2) case, D-057 (3) is the fallback (a synthetic forcing case whose field varies in space or time, all four stage points inside and the end point outside, labelled by KELP's outcome); S8 wall: 2 particles in the last wet column before the rule-4 wall with eastward u; S4: the S2 / S3 particles' steps 2 and 3; S5 (amended 2026-11-22, P2-T1e, reason D-057 (1); was "particles at z = 0.5, 2 and 10 m in columns where w[0] < 0 (upward) and abs(w[0])·dt exceeds z", which W10 cannot meet: abs(w[0])·dt ≤ 0.57 m, one qualifying column, the artefact, P2-T2b): w[0] = KELP's own W (continuity + residual, v1.5 W8) of record 0 at interface 0 of column (j, i), m/s, positive down, so upward is w[0] < 0; candidate columns: the wet KELP elements (j, i) with w[0] < 0, **excluding every column adjacent to the rule-4 land**: every (j, i) with i ≥ nx − 2 and abs(j − j_R) ≤ 1 for some rule-4 column (j_R, nx − 1) of the set R (tolerances.yaml header; PROVENANCE "crop_rule4_landed", converted to crop-local 0-based indices by section 1 C2), which contains the test-crop artefact column (111, 371); the **N = 5** candidate columns with the most negative w[0] (ties: smaller (j, i) first); in each, 3 particles at the T point (glamt[j, i], gphit[j, i]) at z0 = f·abs(w[0])·dt for f = 0.25, 0.5, 0.9 (dt = 1200.0 s; 15 cases); each case labelled by KELP's outcome: row S5 iff KELP's z after step 3 is exactly 0.0 with (ALIVE, NONE) at every step, otherwise by its codes like the other candidates (S1 if (ALIVE, NONE) throughout); >= 1 case must be S5; S6: particles 1 m above the true floor (z = H − 1) in 3 partial-bottom and 2 full-bottom columns with w > 0 (downward) at interface nlev − 1; S7: the centres of 3 dry-ring elements at 5 m and 2 points deeper inland (in no element); S9: >= 3 points exactly on shared element edges, >= 3 exactly on nodes (bitwise glamf / gphif; one of them the lower node of the R-007 edge, (x, gphif[j* − 1, 256], 300 m)), and the R-007 edge point (x, y, 300 m) of v1.12 "R-007 edge point" (x = glamf[:, 256] = −79.70833587646484, y the midpoint of the edge segment of row j*, z = 300 m; the P0-T6 latitude and depth were never recorded; amended 2026-11-22, P2-T1d, reason D-053, was "the P0-T6 point x = −79.708336 with its P0-T6 latitude and depth"); payload per step as F-P (idx_vel 0, idx_vel_next 1; the steps at t = 1200 and 2400 s use KELP's blended vel, alpha recorded in info); S10: 2 interior particles with release_step 2 (OPEN-27 (a), approved 2026-11-22, D-052; wording updated by P2-T1c). | every row S1-S10 has >= 1 case; >= 1 S2 case per open edge and >= 1 S3 case overall (if KELP produces no S3 in the candidates, the S3 sweep included, the oracle-keeper reports it and the conductor decides, D-057 (3) being the fallback; no case is faked); S5 cases end with z == 0.0 (true by the S5 labelling rule; the S5 exclusion set contains (111, 371)); S7 ring cases unchanged bit for bit; every skipped (edge, depth) is listed in `info["skipped_edges"]` and has no case; S3 sweep: the replica's set "all stage points in an element, end point in none" equals rk4_step's (3, 2) set and its in-domain end points equal rk4_step's bit for bit; on W10 a sweep that does not re-find the P2-T2c case is reported (not a stop if >= 1 S3 exists) (the S3-sweep, D-057 (3), S5-labelling, exclusion-set, skipped_edges and P2-T2c clauses added 2026-11-22, P2-T1e, reason D-057 / D-058; counts unchanged) |
| F-B | kelp_bracket/bracket.npz (P2.G2.1 time_bracket) | `kelp.tracking._resolve_time_bracket(t, file_times, n, mode, direction)` and the payload of `_build_vel_payload` (stored as in F-P: idx_vel = file_idx = idx_a; idx_vel_next = idx_b forward, idx_a backward, −1 for None; dt_to_next = t_b − t_wrapped forward, t_wrapped − t_a backward, 0.0 for None; P2-T1d, reason D-053 item (4)) for Q >= 1000 queries: every snapshot time of w10 in both directions and both modes; 400 random times inside the records; t = 864000 (last record, stop, both directions); t in (864000, 864000 + 86400·3] and t < 0 (cycle wraps; stop gives none); the single-record set ("one") in cycle mode; times at ± 1e-7 s and ± 1e-5 s of a snapshot (KELP's 1e-6 s tolerance). | for every w10 query in stop mode inside the records, the payload equals what F-P's run-loop path used at the same t (spot check of 20 times) |
| F-G | ~/data/golden/p0/kelp (no new fixture; audit I2-6) | The test-engineer's P entry P2.G2.1 golden_content checks the existing golden before G2.1 (output times, float64, release values, config key by key, provenance, manifest). | — (a test, not a fixture) |

Mesh setup and start states (added 2026-11-22, P2-T1d, reason D-054; P2-T2 oracle-keeper observations).
- Clarification (D-054), following the p0 golden run: the KELP mesh used by F-S, F-P and F-E is set up as KELP's
  `run_tracking` set up the mesh of the p0 golden (tracking.py:3056-3077): after `load_mesh`,
  `kelp.core.mesh.set_exact_nearest(mesh, True)` and then `kelp.core.mesh.apply_grid_hash_cell_rule(mesh,
  "occupancy")`, so the nearest-node anchors and the grid-hash cell equal the golden's (golden attributes
  exact_nearest = 1, grid_hash_cell = 0.17682237452). The oracle-keeper records both values in info. The fork side is not affected: `find_elements` must return KELP's element for every
  point (v1.24 K4), which this setup defines; the P1 reader fixture, which holds statics only, did not need it.
- F-P start states for t = 24, ..., 240 h are taken from the p0 golden by value (v1.16 T6), status and
  failure_reason as stored: F-P already says so (the golden stores both every 4 h, P2-T2); no change.

PROVENANCE.json of each p2 directory (audit I5-1, v1.9 style): inputs with sha256 (derived mesh, W10 forcing files,
the release set, ~/data/golden/p0/kelp/w10_10k/kelp_traj.nc where read), KELP version and commit, the producing
script's repository path, its **sha256** and the repository git commit, the exact KELP functions called, the
reader options (dtype), the self-check results, env versions (python, numpy, numba, xarray), created_utc. The
kelpstep tests check that the recorded script sha256 equals the script file at the test commit (a changed script
must re-produce its fixture).

### v1.29 G2.3: the user-script diff test

Written 2026-11-22 (P2-T1b), reason D-049 (brief item 2), ORCHESTRA G2.3; contract v1, approved 2026-11-22
(D-052); written for OPEN-23 (a), OPEN-24 (a), OPEN-25 (a), all approved. D4: one sentence on the unset-config case
added 2026-11-22 (P2-T1c, reason D-052 addition (1)); the run itself is unchanged. D4: the run now uses the unset
case (a), both variables unset (2026-11-22, P2-T1d, reason D-053, OPEN-29 resolved; the D-053 brief allows it); its
checks, horizon and metric are unchanged except the added `mesh_source=fieldset` in the C6 line. Tolerances: P2.G2.3
user_script_diff, user_script_runs.

| # | Convention | Statement | Cell-level test idea |
|---|---|---|---|
| D1 | Stock script | oracle/golden_parcels.py: stock Parcels v4 on the Peru W10 crop (nemo_to_sgrid with glamf / gphif coords, U / V / W from the crop files with fillna(0.0), `FieldSet.from_sgrid_conventions`, default `Particle`, `pset.execute([parcels.kernels.AdvectionRK4_3D, DeleteOnError], runtime, dt = 1200 s, output_file)`), the script that made the p0 Parcels golden (P0-T6). Its sha256 at the freeze commit is recorded in the test, so the stock side cannot drift. | the test's recorded sha256 equals the file's |
| D2 | Fork copy | tests/contract/kelpstep/scripts/golden_parcels_kelp.py, written by the test-engineer at the freeze as a byte copy of D1 with the one token replaced (protected like every test file). Engineers never edit it: if the fork cannot run it, the fork is fixed, not the script. | — |
| D3 | "Differs only in the kernel name", mechanically | Both files read as bytes and tokenized with Python's `tokenize.tokenize`; the ENCODING token is dropped; the sequences of (token type, token string) are compared position by position, **comments, docstrings, blank-line tokens and import lines included**. Pass iff the sequences have equal length and differ at exactly one position: stock NAME `AdvectionRK4_3D`, fork NAME `AdvectionRK4_3D_KELP`. No import line is added or changed (the kernel is reached as `parcels.kernels.AdvectionRK4_3D_KELP`, K1). No config line is added: the run config comes from `PARCELS_KELP_CONFIG` (v1.25 C1, OPEN-24 (a)) or, with it unset, from the documented defaults and the mesh source of C1 (i) (added 2026-11-22, P2-T1d, reason D-053). | a copy with an added comment, an added import, or `AdvectionRK4_3D` replaced in two places fails; the frozen copy passes |
| D4 | It runs and writes trajectories | In the fork env: `orchestra/bin/run python tests/contract/kelpstep/scripts/golden_parcels_kelp.py --days 1 --out-dir <scratch> --release <the G2.1 release set>`, with `PARCELS_KELP_CONFIG` and `PARCELS_KELP_MESH` both removed from the subprocess environment (v1.25 C1 case (i) (a): no config file, nothing set; the mesh path is inferred from the source of the script's glamf / gphif, which it opens from the derived mesh file, and accepted by K3's node check), so the production default continuity + fixw applies (v1.25 C3; the defaults, not the parity pair, because G2.3 is the user's view). The script's W from grid_W is loaded but unused (continuity). Checks: exit 0, output times, 10000 ids, positions in range, particles moved, deletion codes only 51 / 60 (the stock DeleteOnError kernel sees v1.12 codes, K6), the C6 log line with `mesh_source=fieldset` (P2.G2.3 user_script_runs). (Amended 2026-11-22, P2-T1d, reason D-053, OPEN-29 resolved; was "with `PARCELS_KELP_CONFIG` naming a scratch TOML with only `mesh_path` ... a run of the same script with the variable unset ... is part of OPEN-29's resolution".) Case (ii) (a TOML file) is exercised by run_config_resolver and by every kelpstep run that sets the parity pair; cases (b) and (c) by run_config_resolver. | as stated, P2.G2.3 user_script_runs |
| D5 | Scope | G2.3 compares no number with KELP (G2.1 does) and does not judge the output schema (Phase 3 G3.2a). | — |

### v1.30 User kernels writing x, y, z on the KELP path (OPEN-13 (a) consequence)

Written 2026-11-22 (P2-T1b), reason D-049 (v1.21: "what a user kernel writing x, y, z does ... writes go to the
float64 state", to be fixed here; brief item 6); contract v1, approved 2026-11-22 (D-052); written for OPEN-28 (a),
approved. Applies to the kernels after `AdvectionRK4_3D_KELP` in one step (v1.24 K5 (6)-(7)). Tolerance: P2.G2.3
user_writes. U6: pointer to the RETIRED-slot rule of v1.24 K5 (3) added 2026-11-22 (P2-T1f, clarification (D-054));
which particles the user kernels see: v1.24 K6. U4: clause on non-finite written positions (v1.35 R31) added
2026-11-22 (P3-T1a, reason D-066 (4); approved 2026-11-22 (D-073)).

| # | Convention | Statement (sign, units) | Cell-level test idea |
|---|---|---|---|
| U1 | What user kernels see | After the KELP step the path writes x, y, z of each live particle as the SoA's lon, lat, z cast to the pclass dtype (round to nearest; float32 for the default Particle) and remembers the written values. Units as stock: x degrees east, y degrees north, z m positive down. | with the default Particle, particles.x == float32(soa.lon) in the user kernel |
| U2 | Direct writes | After the last user kernel, for each live particle and each of x, y, z: if the visible value differs **bit for bit** from the value written in U1 (NaN compared by bits), the SoA value becomes that visible value widened exactly to float64; otherwise the SoA value is kept (no re-widening, so untouched particles keep full float64 precision). | P2.G2.3 user_writes (1), (2) |
| U3 | dx, dy, dz | The position update of the KELP path replaces Parcels' `_position_update` (kernel.py:113-121) for x, y, z: after U2, soa.lon = soa.lon + float64(dx), soa.lat = soa.lat + float64(dy), soa.z = soa.z + float64(dz) where the increment is non-zero (one float64 addition each; dx, dy in degrees, dz in m positive down, as stock); then dx = dy = dz = 0 and x, y, z are re-cast from the SoA. The KELP kernel itself writes no dx, dy, dz. | P2.G2.3 user_writes (3): z == z_kelp + 2.0 |
| U4 | No clamp, no validation | A written position is taken as is; the next KELP step treats it as KELP would (z → s in the start cell; a start point in no element gives S2 at that step, v1.12; a non-finite written x, y or z too, without a search and without raising, v1.35 R31, OPEN-31, D-066 (4); amended 2026-11-22, P3-T1a, reason D-066 (4) (OPEN-31 decided by the human): clause added; approved 2026-11-22 (D-073)). A write to an OUTSIDE particle changes its SoA position but not its codes (KELP's status is sticky; it stays frozen). | a particle moved onto land by a user kernel gets (3, 1) at the next step |
| U5 | t and dt | The clock is the run loop's (v1.16 T1, T3): a user kernel that changes particles.t or particles.dt on the KELP path makes the step end with ValueError naming the particle ids. | P2.G2.3 user_writes (6) |
| U6 | Delete (Phase 2 part of v1.12 S12) | `particles.state = StatusCode.Delete` (30): the slot becomes RETIRED in that step; its SoA values and codes stay unchanged from then on (also through every later `kelp_rk4_step` call, whatever its kelp_status: v1.24 K5 (3), clarified 2026-11-22, P2-T1f, D-054); the particle is removed from Parcels' set as on the stock path (no later kernel or output sees it); RETIRED → FREE reuse is Phase 3 (v1.13); its particle_id is never reused. Repeat 20 and StopExecution 40 / 41 stay with Phase 3 (v1.12 S12, G3.1) and are not gated in Phase 2. | P2.G2.3 user_writes (5); G2.3 run (DeleteOnError) |

### v1.31 Tracer sampling, R-006, gate map

Written 2026-11-22 (P2-T1b), reason D-049 (brief items 1, 7, 8); contract v1, approved 2026-11-22 (D-052). Tracer
paragraph and the tracer-room note TR1-TR5 amended / added 2026-11-22 (P2-T1c, reason D-052 addition (2)).

Tracer sampling (v1.10, v1.21, OPEN-18 (a)). No Phase 2 gate needs it: G2.1 and G2.2 compare trajectories and
codes, G2.3 runs a script without tracers. Approved (OPEN-26 (a), human, 2026-11-22, D-052; was "Proposed"): the
exact KELP-path sampling rule (T-cell value of the containing element, KELP `sample_field_nemo_cgrid`,
nemo_cgrid.py:497; tracking.py:175-191) and its oracle fixture move to the contract step of the first phase whose
gate samples T or S, expected **Phase 6** (biology). **Condition of the deferral (D-052 addition (2))**: the step
and kernel interfaces of Phase 2 and the Phase 4 GPU kernel design leave room for sampling T at the particle
without redesign; what that means concretely is the tracer-room note TR1-TR5 below, binding on the Phase 2 BUILD
(numerics P2-B1, integration P2-B2 / P2-B3) and on the Phase 4 contract step, which carries it into the GPU design;
the Phase 4 audit reviews it. Not a gate now (no Phase 2 or Phase 4 test samples T). Unchanged by the deferral:
OPEN-18 (a) itself (user kernels sampling `fieldset.T` through the Parcels API keep stock behaviour, half-cell shift
documented), the T/S/W reader and its refusals in Phase 2 (v1.26 R6), and v1.19 B3, which already counts T and S in
the device budget; whether T and S are resident on the device is a Phase 4 contract-step question (memory, not the
rule).

Tracer-room note (added 2026-11-22, P2-T1c, reason D-052 addition (2); a contract note, not a gate). "Sampling T at
the particle" = after a step, for each ALIVE particle, a value of T (°C; S in PSU likewise) from the record(s) of
the step's bracket at the particle's end position, by the rule the Phase 6 contract step writes (KELP's T-cell value
of the containing element, possibly with an interpolation that needs local coordinates).

| # | Convention | Statement (what must stay possible; units, dtypes) | Cell-level test idea / review item |
|---|---|---|---|
| TR1 | Position in the mesh after the step | For every particle after every step, its containing element (index into `StepMesh.elem_ji`, i.e. KELP element (j, i)), its level k and its local coordinates (xi, eta: dimensionless in the element; s: KELP's vertical coordinate of v1.3, from z in m positive down) must be obtainable, equal to what KELP's sampling would use, either **recomputed** from the end position (lon, lat in degrees, z in m) with `find_elements` (bit-exact vs KELP, P2.G2.1 step_mesh) and the same z → s and local-coordinate routines the step uses, or **kept** from the step's end-cell search (the `elem` column, v1.13 ST7, may hold the end element after a successful step; it stays a hint, results must not depend on it; xi, eta, s as columns per TR2 if Phase 6 adds them). Phase 2 obligation (numerics, `parcels.gpu.step._cpu`): the containment test, the z → s conversion and the local-coordinate computation are separate functions (internal `@njit` helpers are fine, they are not contract names) that a later sampler can call with the same arithmetic; none exists only inlined in `kelp_rk4_step`. | review (P2-B1 report lists the helpers; Phase 4 audit): a sampler can be written by calling `find_elements` and these helpers on the end positions, without editing the step; Phase 6 gates the sampled values |
| TR2 | Per-particle storage | Phase 6 may add per-particle columns (e.g. sampled T, S; dtype fixed by the Phase 6 contract) to `KelpParticleSoA` and to the device SoA, each a new 1-D array of length `capacity` indexed by slot p. Adding one allocates one array and moves no particle and no existing array (v1.13: data never moves between slots; `KelpParticleSoA` is frozen, its arrays are never rebound). Phase 2 obligation (integration and numerics): no code depends on the exact field list of `KelpParticleSoA`: fields are accessed by name; no positional unpacking or `dataclasses.astuple`, no packing of the columns into one 2-D block or structured array, no copy or compaction loop with a fixed column count. The field list is binding-checked (v1.27 rule 3), so the addition is a Phase 6 contract change. Budget: two float64 columns at the v1.19 capacity of 2.5 M slots are 40 MB. | review (P2 audit, Phase 4 audit): a scratch subclass or copy of the SoA with one extra float64 column runs a step unchanged; Phase 4: one extra device allocation, no kernel signature change for the step |
| TR3 | Per-record tracer field | T and S of a record are (K, ny, nx) at T points, °C / PSU, from `read_tsw` (float32 as stored, land NaN, v1.26 R6). Extension point: a **sibling per-record object** (e.g. a frozen `RecordTracer(record, temp, salt)`), keyed by the same record index and built for the same records as `RecordVelocity`, held in the same per-record cache (v1.26 F5); `RecordVelocity`'s fields and `build_record_velocity` do not change. Phase 2 obligation (integration): the record cache is keyed by record index and can hold a second object per record (not hard-wired to exactly one `RecordVelocity`). Phase 4 obligation: each slot of the device record ring (v1.19 B4) can hold one or two more (K, ny, nx) arrays, uploaded with the same record index and buffering as u, v, w (B3 already counts T and S). | review: the Phase 4 contract step states the ring slot layout with the tracer arrays as optional members |
| TR4 | Time and place in the run loop | Sampling for step n runs as a separate pass after the step and the status derivation and before the Parcels-visible arrays are written (v1.24 K5, between (4) and (5)), on ALIVE particles, with the step's record bracket (`velocity_payload`: idx_vel, idx_vel_next, dt_to_next; the temporal rule is Phase 6's); it changes no position and no code. `kelp_rk4_step`'s signature is not extended for tracers. Phase 4: the GPU design may fuse the sampling into the step kernel or run a second kernel over the same slots; either way the step kernel's argument list, register / shared-memory budget and outputs must not make TR1 impossible (e.g. by discarding the end element in a way that cannot be recomputed bit-exactly). | review: the Phase 4 contract step names the choice (fused or second kernel) and shows TR1 holds |
| TR5 | Carry and review | The Phase 4 contract step carries TR1-TR4 into the GPU design (device SoA allocation per field, record ring slot layout, step kernel outputs) and states how each is met; the **Phase 4 audit reviews it** (review item: adding a T column and a sampling pass needs no change to `kelp_rk4_step`'s signature, the existing SoA arrays or `RecordVelocity`). If the Phase 4 design cannot meet an item, OPEN-26's condition fails: that is a contract issue for the human, not an engineer decision. The sampling rule, its oracle fixture and its gate come with the Phase 6 contract step. | Phase 4 audit checklist item; no test in Phase 2 or Phase 4 |

R-006 (analytic-case tolerances from the interpolation scheme, spherical case) stays with the Phase 3 G3.2b contract
(v1.21); nothing in the Phase 2 rows depends on it.

Gate map (gates.yaml P2; suite kelpstep; all gpu false; the test-engineer writes tests/contract/expected_ids/
kelpstep.json at the freeze; the conversion-suite file joins the existing conversion expected ids):

| Gate | Test file | Tolerance entry | Code under test (owner) | Inputs |
|---|---|---|---|---|
| G2.1 | test_g21_golden_content.py | P2.G2.1 golden_content | none (golden check) | p0 kelp golden |
| G2.1 | test_g21_bracket.py | P2.G2.1 time_bracket | resolve_time_bracket, velocity_payload (integration) | p2/kelp_bracket |
| G2.1 | test_g21_step_mesh.py | P2.G2.1 step_mesh | build_step_mesh, find_elements (numerics) | p2/kelp_step static + start, p2/kelp_edge elem0 |
| G2.1 | test_g21_forcing.py | P2.G2.1 record_forcing | build_record_velocity (integration) on Phase 1 functions | p1/kelp_reader rec000, rec010; raw W10 crop |
| G2.1 | test_g21_soa.py | P2.G2.1 soa_layout | SoA functions, K8 in ParticleSet (integration) | synthetic; p2/kelp_step start_h000 |
| G2.1 | test_g21_per_step.py | P2.G2.1 per_step | kelp_rk4_step (numerics), forcing built from Phase 1 functions in the test | p2/kelp_step |
| G2.1 | test_g21_trajectory.py | P2.G2.1 trajectory_main, trajectory_edge | the whole KELP path through ParticleSet.execute (both) | p0 kelp golden |
| G2.2 | test_g22_status.py | P2.G2.2 status_mapping | kelp_rk4_step + derive_parcels_state (both) | p2/kelp_edge |
| G2.2 | test_g22_derivation.py | P2.G2.2 state_derivation | derive_parcels_state (integration); static scan of both modules | synthetic |
| G2.3 | test_g23_user_script.py | P2.G2.3 user_script_diff, user_script_runs | the front end (integration) | oracle/golden_parcels.py, scripts/golden_parcels_kelp.py |
| G2.3 | test_g23_run_config.py | P2.G2.3 run_config_resolver | resolve_run_config, load_run_config, K3 (integration) | synthetic; p2/kelp_step start_h000 |
| G2.3 | test_g23_user_writes.py | P2.G2.3 user_writes | K5 (5)-(8), v1.30 (integration) | p2/kelp_edge (S3 case), p0 release set |
| P2a G1.1a | conversion/test_g11a_tsw_refusal.py | P2a.G1.1a tsw_wet_point_refusal | read_tsw (integration) | raw W10 grid_T, grid_W, scratch copies |

BUILD split (proposed; the conductor writes the briefs):
- P2-B1 numerics-engineer: src/parcels/gpu/step/_cpu.py (StepMesh incl. the dry ring and the element search,
  RecordVelocity, kelp_rk4_step as a Numba `@njit` port of KELP's nemo_cgrid3d_step RK4 path, KELP's stage weights
  and libm cos, fastmath off), optional src/parcels/gpu/step/__init__.py. Tests: test_g21_step_mesh, test_g21_per_step,
  and the per-step part of test_g22_status. Depends on the frozen tests and on the p2 fixtures (F-S, F-P, F-E); uses
  Phase 1 functions only, so it runs in parallel with P2-B2.
- P2-B2 integration-engineer: src/parcels/kelp/run/_run.py (run config, SoA, status derivation, bracket and payload,
  read_tsw, build_record_velocity, kernel marker, accessors), optional __init__.py; front end in
  src/parcels/_core/kernel.py, src/parcels/_core/particleset.py, src/parcels/kernels/__init__.py (v1.24 K1-K3, K5-K8,
  v1.30). Tests: test_g21_bracket, test_g21_forcing, test_g21_soa (1)-(4), test_g22_derivation,
  test_g23_run_config (resolver part), test_g11a_tsw_refusal. Depends on the frozen tests and F-B.
- P2-B3 integration-engineer after P2-B1 and P2-B2 are merged: end to end: test_g21_soa (5), test_g21_trajectory,
  test_g22_status (whole), test_g23_user_script, test_g23_run_config (execute part), test_g23_user_writes.
- P2a fixes (P2-T1a's tests) are independent of all three and should be merged before P2-B2 wires w_at_seam into
  build_record_velocity (audit I2-1).

## Contract v1 (Phase 3 rows)

contract v1 Phase 3 rows, part A, 2026-11-22, P3-T1a architect. Reason: ORCHESTRA.md section 7 Phase 3 (G3.1, G3.3;
G3.2a / G3.2b are part B), D-066 (3)-(5) (OPEN-30, OPEN-31 and the memory policy, decided by the human), D-069
(Phase 3 in this session), orchestra/reports/PHASE-P2.md "Issues carried forward" items 1 and 3. Status of every
subsection: **approved 2026-11-22 (D-073)**; decisions in DECISIONS D-071 (approved, D-073). Every
real choice is an OPEN item of v1.32 (OPEN-32..OPEN-39) with a recommendation; the rows are written for the
recommended option. Part B (P3-T1b, marker "Part B: to do" at the end of this part) adds the output schema (G3.2a),
status counts (G3.2b), the rows carried from the Phase 2 audit, the tolerances.yaml / gates.yaml P3 entries, the
oracle fixtures, the gate map and the BUILD split. No existing number, tolerance, metric, subset, horizon, gate,
suite, test path, signature, `_CONTRACT_NAMES` list or expected test outcome is changed. Existing rows that these
rows amend carry a dated pointer (v1.12 S2, v1.13, v1.14, v1.16 T4, v1.24 K3, K5, v1.30 U4). The tolerance values in
this part are proposals for tolerances.yaml P3; part B writes the entries. Part B is written (v1.38-v1.44, P3-T1b,
approved 2026-11-22 (D-073), D-072); it amends v1.12 (dtypes bullet), v1.14 I4, v1.18 PK4, v1.24 K7, v1.25 C6, v1.26 F3, F5 by
dated pointers (sentence added 2026-11-22, P3-T1b, reason ORCHESTRA G3.2a / G3.2b).

Inputs decided by the human and written as rules (not OPEN items): OPEN-30 (D-066 (3): refuse at setup unless dt
divides the record spacing and the run start lies on the dt grid of a snapshot; exact rule v1.35 R30); OPEN-31
(D-066 (4): a non-finite start position marks only that particle OUTSIDE and the step does not raise; v1.35 R31);
memory policy (D-066 (5): heavy suites take the exclusive machine lock; v1.37 MP1-MP6), implemented by the
test-engineer in the first Phase 3 task together with the check.py evidence fixes A6-1, A6-3, A9-1 (v1.37 E1-E6).
Plan inconsistencies (ORCHESTRA.md section 6): items 1-6 are resolved (v1.20, D-027, D-037..D-040); no Phase 3 row
reopens one. GPU math mode: v1.17 (OPEN-14 (A), D-042) is unchanged; v1.34 CK12 states what it means for a restart.

### v1.32 Open items (Phase 3 rows, part A)

Written 2026-11-22 (P3-T1a), approved 2026-11-22 (D-073). Numbering continues OPEN-31 (DECISIONS.md;
OPEN-30 and OPEN-31 are decided, D-066, and written as rules in v1.35).
Every row of v1.33-v1.36 is written for the recommended option; "Consequence" says what changes otherwise.

| OPEN | Question | Options | Recommended | Consequence per option | Resolution |
|---|---|---|---|---|---|
| OPEN-32 | When does a particle get a slot (v1.13 FREE → PENDING)? Phase 2 writes every particle of the set at K3 (8), capacity = their number. A stock Parcels v4 script states daily releases as particle times in ONE set (the v4 ParticleSet signature has no repeatdt); 20,000 per day for 223 days are 4.46 M particles against 2.5 M slots (v1.19 B1) | (a) **release queue with a one-day lookahead**: a particle without a slot waits in a host queue ordered by (release_step, particle_id) and is written into FREE slots at the start of the first step n with release_step − n ≤ L, L = floor(86400 / abs(dt)) steps (v1.33 SL2); setup applies the same rule at the first step; (b) every particle known to the set gets a slot at once (at setup and at each `ParticleSet.add`), as Phase 2; (c) as (a) with L = 0 (written in its release step) | (a): runs the stock one-set idiom within B1's capacity; B1's margin already assumes "one day of releases (20,000) in PENDING"; one upload of a day's releases suits the GPU (Phase 4/5); a set within capacity whose releases all lie within one day of the start behaves exactly as in Phase 2 | (a): v1.33 as written. (b): no queue, SL2 becomes "at setup and at add"; a season script in one set fails with the capacity error of SL5; `kelp_release_queue` is dropped. (c): L = 0 in SL2; PENDING then lasts zero steps, B1's PENDING margin and the Phase 5 batching lose their basis | decided (a), D-073 |
| OPEN-33 | Capacity on the CPU build (v1.19 B1 is the target; B6 auto-sizing is Phase 4) | (a) the environment variable `PARCELS_KELP_CAPACITY` (a positive integer) if set, else N0 = the number of particles in the set at its first KELP-path execute (the Phase 2 rule, so every Phase 2 run is unchanged); the GPU build (Phase 4) replaces the default by B6; (b) always 2.5 M slots: a 128 MB SoA per set on the CPU and every step scans 2.5 M slots (values unchanged, time lost); (c) a run-config key `capacity` | (a): no change to any Phase 2 interface, test or run; tests and season runs set the variable; the B1 capacity error names it | (a): v1.33 SL5, constant `CAPACITY_ENV`. (b): SL5 fixed number; Phase 2 runs slower. (c): `KelpRunConfig` gains a field, a Phase 2 interface change: the binding (v1.27 rule 3) fails until `_run.py` follows, so the closed kelpstep suite breaks meanwhile and is re-frozen | decided (a), D-073 |
| OPEN-34 | Lifetime. v1.13 says "or its lifetime ends (Phase 3)". The plan (2.0 M peak, 20,000 per day: about 100 days if all live equally long), stock Parcels and KELP (`run_tracking` has no age limit) define none | (a) **no built-in lifetime**: a particle leaves only by `StatusCode.Delete` (30) from a user kernel; the stock idiom is an `age` Variable and a kernel that deletes at age ≥ T; v1.13 "its lifetime ends" reads "a user lifetime kernel deletes it"; (b) a built-in maximum age (new run-config key, retired at release_step + N) | (a): stock-compatible, no config change, KELP comparisons (no deletion) unaffected; G3.1, G4.4 and G5.4 scenarios use a user lifetime kernel | (a): v1.33 SL7. (b): new `KelpRunConfig` field (binding as OPEN-33 (c)), retirement in K5 before the user kernels, a new test row | decided (a), D-073 |
| OPEN-35 | Scope of G3.1 "no particle moves in memory" | (a) **the KELP SoA** (v1.13 ST1-ST8; on the GPU build the device SoA, Phase 4): fixed slots, arrays never rebound; Parcels' particle data (`pset._data`: Parcels-visible x, y, z, t, dt, state, particle_id and the user variables ST9) is the stock front end and keeps stock semantics (concatenate on add, delete on removal), mapped to slots by particle_id (v1.24 K5 (5)); (b) Parcels' particle data in fixed slots too (masks instead of delete / concatenate) | (a): v1.13 / the `KelpParticleSoA` docstring already keep user variables in Parcels' data; (b) redesigns the stock ParticleSet and changes the stock path (v1.24 K2 "unchanged bit for bit") | (a): v1.33 SL8, SL9; whether user variables (ST9) move into the device SoA is a Phase 4 contract-step question. (b): a new front-end design row set, the stock-path regression tests change | decided (a), D-073 |
| OPEN-36 | How a checkpoint is requested and resumed (G3.3). Stock and fork `ParticleSet.from_particlefile` raise NotImplementedError (particleset.py:281-308); stock has no checkpoint | (a) **two functions between execute calls**: `write_checkpoint(pset, path)` after an `execute` returned; `resume_from_checkpoint(fieldset, pclass, path)` in a new process returns a ParticleSet whose next `execute` continues; (b) periodic checkpoints inside `execute` (KELP's `checkpoint_freq`: every N steps and at the end), configured by a key; (c) `ParticleSet.from_particlefile` on the KELP path | (a) for v1: a checkpoint then always lies on a step boundary with the output file closed (stock `execute` closes it on return), and no stock signature changes; (b) can be added for Phase 5 long runs by a contract change; (c) cannot give a bit-identical continuation: an output file holds pclass-dtype positions (float32 by default, OPEN-13 (a)) and no queue, clock, id high-water mark or slot layout | (a): v1.34 CK1, CK11. (b): a config key (binding as OPEN-33 (c)) and a write point in v1.24 K5; CK1 changes. (c): CK11 replaced; G3.3 can then only be a tolerance check | decided (a), D-073 |
| OPEN-37 | Checkpoint file format | (a) **one uncompressed `.npz`** (`numpy.savez`; numpy only, no new dependency) with every array under a fixed member name and one JSON member `meta`; written to a temporary name in the same directory, flushed and fsync'ed, then `os.replace`d (atomic on POSIX), so a killed write never leaves a file under the final name; (b) Parquet / Arrow (as the output): arrays of different lengths (slots, queue, Parcels data, file times) need several tables, scalars go into schema metadata; (c) a restart block inside the output file, as KELP's writers (`restart_valid` written 0 first, writers.py:53-63, 601-661) | (a): exact bytes, one file, atomic, readable with numpy alone; (c) is impossible with the stock `ParquetWriter` (a Parquet file is not updated in place) | (a): v1.34 CK10. (b): CK10 lists the tables; `pyarrow` stays the only reader. (c): excluded | decided (a), D-073 |
| OPEN-38 | Run config on resume | (a) **the checkpoint's resolved config is used**; `PARCELS_KELP_CONFIG` and `PARCELS_KELP_MESH` are not read; the mesh is the recorded `mesh_path` (or the keyword `mesh_path` of `resume_from_checkpoint`), accepted only if its sha256 equals the recorded one and K3 (2)'s node check passes; (b) K3 (1) runs again from the environment and must give the saved config (else ValueError naming the key) | (a): a continuation is the same run; the W pair cannot change silently; a moved mesh file is handled by the keyword with the hash check. (b) fails late for a job whose environment changed between segments and gains nothing | (a): v1.34 CK7, CK11. (b): CK11 step (3) becomes "K3 (1) and compare" | decided (a), D-073 |
| OPEN-39 | User kernels signalling Repeat (20), StopExecution (40), StopAllExecution (41) on the KELP path (v1.12 S12: "Phase 3 (G3.1)"). Stock: Repeat re-runs that kernel for those particles until no Repeat (kernel.py:259-263); 40 stops the particle for the rest of the execute call, its own t stays behind; 41 ends the call (kernel.py:291-292) | (a) Repeat: stock semantics per user kernel (that user kernel re-runs for those particles; the KELP step is not repeated); StopExecution 40: refused, ValueError at the end of that step naming the ids (on the KELP path the clock is global, v1.16 T1, a particle cannot fall behind it); StopAllExecution 41: the call returns after the current step (stock; the Phase 2 code does this); (b) Repeat and StopExecution both refused; (c) 40 freezes the particle for the rest of the call and it continues at the run clock in the next call (time lost, unlike stock) | (a): keeps every stock meaning that the global clock allows and refuses the one it cannot | (a): v1.33 SL12. (b): SL12 refuses 20 too. (c): SL12 adds a "stopped" set held out of the step like RETIRED slots | decided (a), D-073 |

### v1.33 Slots and releases (G3.1)

Written 2026-11-22 (P3-T1a), approved 2026-11-22 (D-073). Reason: ORCHESTRA G3.1; v1.13 (slot states,
"lifetime (Phase 3)", "RETIRED → FREE (Phase 3/5)"), v1.14 I1, I2, v1.19 B1, v1.24 K3 (8) ("v1.19 sizing applies
from Phase 3/4"), v1.30 U6 ("RETIRED → FREE reuse is Phase 3"), v1.12 S12. Written for OPEN-32..OPEN-35 and OPEN-39,
option (a) each. Sources: src/parcels/kelp/run/_run.py (Phase 2: SoA filled at setup with capacity = the number of
particles; `_slots_of` refuses ids added after the first execute); src/parcels/_core/particleset.py:200-244 (`add`:
offset = current max id + 1), :265-271 (`remove_indices`), :359-477 (`execute`: output only between kernel calls);
tests/contract/kelpstep/test_g21_soa.py (`release_into_soa` never reuses a RETIRED slot; the SoA arrays keep their id
and data pointer), test_g23_user_writes.py (5) (a retired slot stays RETIRED with its values through later steps).
Units: t, dt in s (v1.16); positions degrees / m positive down; step counts are integers.
SL8 (3) restated 2026-11-28, P3-T1g, clarification (D-054), D-088 (the old wording conflicted with SL2's queue order;
no number, tolerance, gate or expected test outcome changed) (sentence added 2026-11-28, P3-T1g, reason D-088).

| # | Convention | Statement (types, units) | Cell-level test idea |
|---|---|---|---|
| SL1 | Slot states and the only transitions | FREE → PENDING (release write, SL2), PENDING → ACTIVE (`activate_pending` at step release_step, v1.16 T5), ACTIVE → RETIRED (Delete 30 from a user kernel, v1.30 U6; no other cause, OPEN-34 (a)), RETIRED → FREE (the free sweep, SL4). No other transition exists (no PENDING → RETIRED: user kernels never see PENDING particles, v1.24 K6; an OUTSIDE particle stays ACTIVE, OPEN-12 (a)). A particle waiting in the release queue (SL2) has no slot; it is not a slot state. | after every step of the SL8 scenario, every slot's (state before, state after) pair is one of the four transitions or unchanged; a planted PENDING → RETIRED write in a scratch copy is reported |
| SL2 | Release write (OPEN-32 (a)) | Every particle of the set that has no slot is in the **release queue**, ordered by (release_step, particle_id) ascending, release_step = (t_release − t_run_start) / dt, an exact integer ≥ 0 (T5; for a backward run dt < 0 and t_release ≤ t_run_start). At the start of step n (before `activate_pending`, SL11) every queued particle with release_step − n ≤ L, L = floor(86400.0 / abs(dt)) steps (one day; 72 for dt = 1200 s), is written into a FREE slot by `release_into_soa` with its float64 release values (v1.24 K8) and its particle_id, in queue order; it is then PENDING until step release_step. Step n = the step that starts at t_run_start + n·dt (T4); at setup n = step 0 of the run. A set whose particles all have release_step ≤ L (every Phase 2 run: all release at t = 0, or S10 at step 2) is written completely at step 0, as Phase 2 K3 (8). Queued particles are NOT_RELEASED for every purpose outside the SoA (KELP's status for them; status counts, part B). | queue of 600 particles, 100 per day at days 0..5 (dt 1200, L = 72): after the write of step 0 exactly the 200 particles with release_step ≤ 72 have slots (days 0 and 1: release_step 0 and 72), at step 1 none is added, at step 145 the day-2 particles (release_step 144) are in slots since step 72; the write happens before activation (a release_step-n particle written in step n is ACTIVE after that step's activation) |
| SL3 | Slot choice | `release_into_soa` takes the lowest FREE slots in ascending slot order, in queue order (v1.13 "lowest free slot first"); it never takes a RETIRED slot (Phase 2 rule, test_g21_soa). Slot choice is deterministic for a given run and must not change any result (SL10). | 3 FREE slots {2, 5, 9} and 3 queued particles with ids 10, 11, 12 due at step n: slots 2, 5, 9 hold ids 10, 11, 12 |
| SL4 | RETIRED → FREE (lazy free sweep) | A RETIRED slot keeps every column bit for bit (v1.24 K5 (3), v1.30 U6) until a release write needs it: when the write of SL2 at step n needs more slots than are FREE, **every** RETIRED slot whose final output record has been written becomes FREE (`free_retired`: particle_id −1, lon, lat, z, t_release 0.0, kelp_status 0, failure_reason 0, slot_state FREE, elem −1, state 0, i.e. `allocate_soa`'s FREE values), then SL3 applies. In Phase 3 the output is synchronous (written between kernel calls, particleset.py:450-465) and a deleted particle is removed from Parcels' set before the next output (stock), so its final record is always already written: every RETIRED slot qualifies. Phase 5 (asynchronous output) adds "and no pending output transfer reads it". Lazy, not eager: an eager free at the end of the deletion step would change the expected outcome of P2.G2.3 user_writes (5) (the slot stays RETIRED with its values through later steps). | capacity 4 (SL5), ids 0-3 released at step 0, id 4 with release_step 80 (written at step 80 − 72 = 8), id 1 deleted in step 5: slot 1 stays RETIRED with its values in steps 5-7, at step 8 it is FREE and then holds id 4 (PENDING until step 80); no sweep happens while a FREE slot remains |
| SL5 | Capacity (OPEN-33 (a); v1.19 B1) | capacity = int(`PARCELS_KELP_CAPACITY`) if that environment variable is set (a decimal integer ≥ 1, else ValueError naming it; read once at K3), else N0 = the number of particles in the set at its first KELP-path execute (Phase 2's rule). Fixed for the life of the set (SL8). The GPU build (Phase 4) replaces the default by B6 auto-sizing. A release write that finds fewer FREE slots than due particles after the sweep raises ValueError at the start of that step, before any slot changes, naming the step, the counts (due, FREE, ACTIVE, PENDING, capacity) and `PARCELS_KELP_CAPACITY` (B1: never a silent drop). | capacity 300 via the variable, 100 per day at days 0..5, a lifetime kernel deleting at age ≥ 2 days: runs 6 days with at most 300 slots used (the day-k + 1 particles are written at day k, L = 72); with a lifetime of 3 days it raises at step 144 (the write of the day-3 particles) naming the counts; `PARCELS_KELP_CAPACITY=0` / `"x"` raise |
| SL6 | `ParticleSet.add` on a KELP-path set (v1.14 I1, I2) | After the set's first KELP-path execute, `add` (and `+=`) of another set: (1) ids: the added ids are offset by the set's **high-water mark** next_id (1 + the largest id ever assigned in this set, kept by the run path, v1.34 CK5) instead of stock's current max + 1, so an id is never reused even after the highest-id particle was deleted (I1); this also holds when the set is empty (stock `add` replaces the data of an empty set without offset, particleset.py:224-227); (2) every added particle's release time must satisfy T5 on the run's grid and lie at or after the run clock t (forward; at or before for backward), else ValueError naming the ids; (3) the added particles enter the release queue with their float64 release values (K8) and are written by SL2. Before the first KELP-path execute `add` is stock (I2 as written). The stock path is unchanged. | ids 0-2 at day 0, id 2 deleted on day 1, add 3 particles on day 2: ids 3, 4, 5 (stock would give 2, 3, 4); an added particle with t_release before the run clock raises; one at 3.5·dt raises (T5) |
| SL7 | Lifetime (OPEN-34 (a)) | No built-in lifetime: v1.13 "ACTIVE → RETIRED ... or its lifetime ends" reads "a user kernel deletes it (Delete 30)", e.g. a user `age` Variable (float64 s) incremented by `particles.dt` and a kernel setting `particles.state = StatusCode.Delete` where age ≥ T. Such a kernel runs after the KELP kernel (v1.24 K6) and sees ACTIVE particles only. | the SL8 scenario uses this idiom; a particle released at day d with T = 2 days is RETIRED in the step that ends at d + 2 days and not written at later output times |
| SL8 | "No particle moves in memory" as a checkable rule (G3.1; scope OPEN-35 (a)) | For a set on the KELP path, from its first KELP-path execute until it is discarded: (1) every field array of `KelpParticleSoA` (v1.13 ST1-ST8) is the same object with the same data pointer (`arr.__array_interface__["data"][0]`), length = capacity, after every step, execute call, release write, free sweep and add; (2) a particle keeps one slot from its release write until that slot is freed: for every id, the slot p with `soa.particle_id[p] == id` is the same at every observation; (3) ids are never reused (v1.14 I1, SL6 (1): the high-water mark next_id) and a particle is written into a slot once only (SL2 writes queued particles only, and a written particle leaves the queue; SL1 has no transition back to the queue; a deleted particle has left Parcels' set when its slot is freed, SL4), so no id is held by two slots at once, and once an id's slot is freed (SL4: particle_id −1) no slot ever holds that id again; with (2), every id is held by at most one slot over the life of the set. A freed slot's next particle need not have an id larger than every id assigned before: SL2 writes in (release_step, particle_id) order, so in the scenario of this row the added ids 600-649 (release day 4) are written before the day-5 ids 500-599, which were assigned at set creation (changed 2026-11-28, P3-T1g, clarification (D-054), D-088: the earlier text "a freed slot's next particle has an id larger than every id assigned before (SL6), so no slot ever holds an earlier id again" cannot hold under SL2's queue order in this row's own scenario, P3-T4a Q1; its purpose, no id reuse in the slots, is kept); (4) compaction or sorting (Phase 4) builds index lists over slots and never permutes the SoA (v1.13); (5) across a restart the slot layout is preserved (v1.34 CK2: slot p holds the same particle after resume). | the G3.1 scenario ("SL8 scenario"): 100 particles per day at days 0..5 in one set (release times on the day grid) plus one `add` between execute calls at day 3 of 50 particles released at day 4, capacity 350 (SL5; peak live + PENDING = 350 at day 3), lifetime 2 days (SL7), dt 1200 s on W10 (continuity + residual), executed in daily segments: after every step record the (id → slot) map and the ten array pointers; assert (1)-(3) at every step |
| SL9 | Parcels' particle data (OPEN-35 (a)) | `pset._data` keeps stock semantics on the KELP path (arrays concatenated on `add`, entries deleted on removal); it is the user-facing view, mapped to slots by particle_id at every step (v1.24 K5 (5), `_slots_of`); it holds every particle of the set, queued ones included (their Parcels t = their release time, as stock). G3.1's rule is SL8, not a property of these arrays. | — (scope statement; the SL8 test reads the SoA through `kelp_state`) |
| SL10 | Results independent of the slot layout (v1.14 I1) | Every per-id result (lon, lat, z, kelp_status, failure_reason, Parcels-visible values, output rows) is the same bit for bit whatever the capacity and slot assignment, because the step evaluates every particle independently (KELP `nemo_cgrid3d_step` has no inter-particle term) and every key is particle_id (I5). | the SL8 scenario with capacity 350 and with capacity 700 (650 particles: no reuse): per id, every SoA column bitwise equal at every step (compared by id, not by slot), and the output files equal row set by row set |
| SL11 | Run-loop order per step (amends v1.24 K5) | Step n: (0) release write SL2 (with the sweep SL4 if needed); (1) `activate_pending` (K5 (1)); (2)-(9) as v1.24 K5, with v1.35 R31 inside (3). Nothing writes releases at any other point (`add` only queues). | an `add` between execute calls changes no slot until the next step starts |
| SL12 | Repeat, StopExecution, StopAllExecution from user kernels (v1.12 S12; OPEN-39 (a)) | Repeat 20: the user kernel that set it runs again for those particles until none is Repeat, as stock (kernel.py:259-263); the KELP step is not repeated; then the next user kernel runs. StopExecution 40: ValueError at the end of that step naming the ids and this row (a particle cannot fall behind the global clock, v1.16 T1). StopAllExecution 41: the execute call returns after the current step, positions and clock as at the end of that step (the Phase 2 code does this). Delete 30: v1.30 U6 and SL4. | a user kernel setting Repeat once for one id runs twice for it in that step and once for the others; 40 raises naming the id; 41 at step 3 of a 10-step call returns with the run clock at t_run_start + 4·dt |

Tolerance proposals for G3.1 (part B writes them into tolerances.yaml P3.G3.1; comparison rule of the tolerances.yaml
header; every entry abs 0, rel 0, metric max, because these are structural and bookkeeping properties with no
rounding: one differing pointer, slot, id or count is a logic error):

| Proposed entry | Quantity | abs | rel | Horizon | Metric | Reason for the value |
|---|---|---|---|---|---|---|
| slot_stability | SL8 (1)-(3): array pointers, (id → slot) map, no reused id | 0 | 0 | every step of the SL8 scenario (6 days, 432 steps at dt 1200 s) | max (every step, every id) | structural rule of v1.13; no arithmetic involved |
| release_write | SL2, SL3, SL4, SL5: write steps, slots taken, sweep, capacity refusal | 0 | 0 | the SL2-SL5 synthetic cases (SoA functions and short executes) | max (exact equality, ValueError where stated) | bookkeeping with integers only |
| slot_independence | SL10: per-id SoA columns and output rows, capacity 350 vs 700 | 0 | 0 | every step and every output time of the SL8 scenario | max on every value; NaN compared by bits | per-particle independence of the step (no inter-particle term) and id keys (I5): any difference is a slot-dependent bug |
| add_ids | SL6 | 0 | 0 | synthetic | exact | integer rule |
| user_codes | SL12 | 0 | 0 | 10-step synthetic run | exact | control flow only |

### v1.34 Checkpoint and restart (G3.3)

Written 2026-11-22 (P3-T1a), approved 2026-11-22 (D-073). Reason: ORCHESTRA G3.3; v1.14 I2 ("a
restart keeps ids"), v1.15 G1 / G2 ("nothing is checkpointed", "a restart at step 360 draws the same numbers at step
361"), v1.16 T4 ("checkpointed (G3.3) and continues across restarts"); written for OPEN-36, OPEN-37, OPEN-38, option
(a) each. Sources: stock and fork `ParticleSet.from_particlefile` raise NotImplementedError (fork
src/parcels/_core/particleset.py:281-308); stock `ParticleFile` (src/parcels/_core/particlefile.py:76-191) writes one
Parquet file per `execute` call and refuses an existing path unless mode "w"; KELP's checkpoint (E/kelp/tracking.py:
2576-2585, 2647-2656: written after the output of step i, stamped with the last fully executed global step; resume
passes `start_step_i = step_i + 1`; E/kelp/writers.py:53-63, 601-661: lon / lat / z float64, status, failure_reason,
release_step, elem, step_i, file_idx, `restart_valid` 0 while writing); the fork's run state (src/parcels/kelp/run/
_run.py `_KelpRun`: soa, config, mesh_source, mesh, step_mesh, d, H, ds, file_times, t_run_start, dt, time_dir, t,
sorted_ids / sorted_slots, record cache). Units: s for every time (v1.16 T1), integers for step indices and ids.

| # | Convention | Statement (types, units) | Cell-level test idea |
|---|---|---|---|
| CK1 | When (OPEN-36 (a)) | `write_checkpoint(pset, path)` is called between `execute` calls, on a set that has run on the KELP path (else ValueError: a set that never ran is its own restart). The state is then at a step boundary: every step up to the run clock t has run completely (v1.24 K5 (0)-(9)), the output file of the last `execute` is closed (stock `execute` closes its `ParticleFile` on return), the release queue holds what SL2 has not written yet. A checkpoint is never written inside `execute`. | `write_checkpoint` on a fresh set raises; after `execute(runtime = 5 days)` it writes; the file's step_next == 360 for dt 1200 s from t = 0 |
| CK2 | SoA | Every column of `KelpParticleSoA` (v1.13 ST1-ST8: particle_id, lon, lat, z, t_release, kelp_status, failure_reason, slot_state, elem, state) for **every slot** 0..capacity−1, FREE and RETIRED included, dtypes as v1.13, bytes unchanged. Resume allocates new arrays of the same capacity and copies the bytes, so slot p holds the same particle after resume (SL8 (5)); the elem hints are kept (they must not matter, ST7, but keeping them makes the continuation trivially identical). | write, read: every column bitwise equal (NaN payloads included), capacity equal |
| CK3 | Release queue | The queued particles (SL2) in queue order: particle_id int64, lon, lat, z float64 (the K8 float64 values), t_release float64. | a checkpoint at day 1 of the SL8 scenario (step_next 72) holds the days 2-5 particles, not yet written, in (release_step, id) order |
| CK4 | Clock and step index (v1.16 T1-T5, KELP global_step_i) | t_run_start, dt (signed, s), t (the run clock = t_run_start + step_next·dt, exact by T3), **step_next** (int64: the global index of the next step to run, = KELP's restart_step_i + 1), lookahead L (int64, SL2), file_times (float64 (n,), s from record 0). The bracket, the payload and alpha are not stored: they follow from t and file_times (T2). | after `execute(runtime = 360·dt)` from t = 0: step_next 360, t 432000.0; after resume `kelp_run_clock(pset)` equals the saved clock |
| CK5 | Ids (v1.14 I1, I2) | next_id (int64, the high-water mark of SL6). Every id in the SoA, the queue and Parcels' data keeps its value. | v1.14 I2's test: two releases of 3 give ids 0-5; checkpoint, resume, add 3: ids 6, 7, 8 |
| CK6 | Parcels' particle data (OPEN-35 (a)) | Every array of `pset._data` by name (all Variables of the pclass incl. those with to_write False, e.g. t, dt, state, and Parcels' internal arrays such as ei), dtype and shape unchanged, in Parcels' order; the float64 release values `_pos64` (K8); the pclass's variable list (name, dtype, to_write) for the resume check. User variables (ST9, e.g. age) are thereby continued exactly. Object dtypes are refused (ValueError naming the variable). | a user float64 `age` and a float32 user Variable are bitwise equal after resume; the resume of a checkpoint with a different pclass (one Variable more, or another dtype) raises naming it |
| CK7 | Run config and mesh identity (OPEN-38 (a)) | The resolved `KelpRunConfig` (mesh_path, w_source, w_surface, w_file, on_exhausted as strings / null) and mesh_source; the mesh file's sha256 (hex) and size in bytes; the fieldset's U and V `encoding["source"]` paths (provenance only, not compared). On resume the saved config is used as is; the environment variables of v1.25 C1 are not read. | resume with `PARCELS_KELP_CONFIG` naming a residual / fixw file still runs with the saved pair (`kelp_run_config(pset)` equals the saved one); a mesh file with one changed byte (same size) raises naming mesh_sha256 |
| CK8 | Not stored, rebuilt (and why that is exact) | (1) the per-record velocity cache and the blended step velocity: `build_record_velocity` is a deterministic function of (fieldset data, record, mesh, config), gated bitwise (P2.G2.1 record_forcing), and the blend follows from t (v1.16 paragraph); (2) ConvertedMesh, StepMesh, d, H: functions of the mesh file (verified by CK7's hash); (3) RNG state: none exists (v1.15 G1 counter-based; KELP's 3-D C-grid step draws no numbers, G6); when diffusion is added, its contract step adds seed and realization_id to `meta` (format version 2); (4) Numba and module caches. Any future derived state that is not a pure function of the stored items, the mesh file and the fieldset (e.g. an adaptive cache that changes results) must be stored or forbidden; that is a contract change. | the G3.3 continuation equality itself (CK13) shows the rebuilt items are exact; the resumed run's record builds are counted and equal to the records its bracket needs |
| CK9 | Provenance in the file | format "parcels-kelp-checkpoint", version 1 (int), created_utc (ISO 8601, Z), parcels_version, parcels_fork_commit (the fork checkout's git commit, as v1.18 PK4; "unknown" outside a git checkout). | the fields exist; version 2 or another format string raises at read |
| CK10 | File format (OPEN-37 (a)) | One `.npz` written by `numpy.savez` (uncompressed), suffix ".npz" required (else ValueError). Members: `meta` (0-d unicode array, UTF-8 JSON: CK7, CK9, the pclass variable list, the member list), `clock_f8` (3,) float64 = (t_run_start, dt, t), `clock_i8` (4,) int64 = (step_next, next_id, capacity, L), `file_times` (n,) float64, `soa__<field>` for the ten SoA fields, `queue__particle_id`, `queue__lon`, `queue__lat`, `queue__z`, `queue__t_release`, `pdata__<name>` per array of Parcels' data, `pos64__x`, `pos64__y`, `pos64__z`. Every float64 value is stored in an array member, never only in JSON. Read with `allow_pickle=False`. Written to a temporary file in the target directory, flushed and fsync'ed, then `os.replace`d onto the path, so no file with the final name is ever partial; an existing path raises ValueError unless `overwrite=True` (then replaced atomically). | write, read round trip bitwise; a monkeypatched `os.replace` that raises leaves no file under the final name and an existing checkpoint unchanged; `np.load(path, allow_pickle=False)` lists exactly the members above |
| CK11 | Resume (OPEN-36 (a), OPEN-38 (a)) | `resume_from_checkpoint(fieldset, pclass, path, *, mesh_path=None)` → ParticleSet, in any process: (1) read and check format, version and members (ValueError naming what is missing); (2) pclass variable list equal (names, order, dtype, to_write); (3) config from the checkpoint, mesh = `mesh_path` if given else the saved one: exists, size and sha256 equal; `convert_mesh` and K3 (2)'s bitwise node check and U / V dims against the fieldset; (4) the fieldset's file_times (K3 (4)) equal the saved ones bit for bit; the step grid of v1.35 R30 holds for the saved (t_run_start, dt); (5) a new set whose Parcels data, `_pos64`, SoA (new arrays, same capacity, bytes copied), queue, clock and next_id equal the saved ones; it is on the KELP path at once: its next execute does not run K3 (1)-(8) again (the checks of (3)-(4) replace them). The next `execute(kernels, dt, runtime / endtime, output_file)` needs the saved dt exactly (else ValueError) and `AdvectionRK4_3D_KELP` first (K2); the user passes the same user kernels (code is not stored; the user's duty, documented); it continues at step_next. `PARCELS_KELP_CAPACITY` is not read on resume. | each check raises ValueError naming its item (changed dt, other fieldset times, other mesh, other pclass); the resumed set's first `execute` logs the C6 line with the saved config and one INFO line `KELP path: resumed from checkpoint <path> at step <step_next>` |
| CK12 | Builds and hosts (v1.17) | A checkpoint is build-independent state (float64 positions, integer codes). Bit-identical continuation is promised on the **same build and host** as the unbroken run: CPU → CPU in Phase 3 (G3.3). A CPU checkpoint resumed on the GPU build is a valid start, but its continuation agrees with the CPU run only to P4.G4.1 tolerances (v1.17 M4, M7: libdevice cos may differ in the last bits); GPU → GPU continuation on the same build is expected bit-identical (M7, G4.2); the Phase 4 contract step decides whether G4.2 adds a GPU restart case. A host change may change the CPU libm path (audit A1-3); G3.3 runs both segments on the gate host. | — (scope; G3.3 runs on one host) |
| CK13 | What "bit-identical continuation" compares (G3.3) | Run U (unbroken): one process, `execute` over the whole window W, one output file. Run C (checkpointed): `execute` over [t0, tc], output file A, `write_checkpoint`; a **new process** (subprocess through `orchestra/bin/run`) `resume_from_checkpoint`, `execute` over [tc, t_end], output file B; same script otherwise. Equal **bit for bit** (abs 0, rel 0, NaN by bit pattern): (1) the whole SoA of U and C at t_end (every column, every slot); (2) Parcels' particle data (every array) and `_pos64` at t_end; (3) `kelp_run_clock` and the release queue at t_end; (4) U's output rows with t ≤ tc equal A's rows, U's rows with t ≥ tc equal B's rows (B starts with the record at tc, which stock `execute` writes as its initial condition), same columns, dtypes, values and row order (the row set per time as part B defines it); where tc is not on the output grid the comparison covers the times present in both files. Also equal: an in-process split (U' = `execute` [t0, tc] then `execute` [tc, t_end] on the same set, no checkpoint) against U, as a control. | G3.3 cases: (i) the G2.1 10k set on W10, tc = 5 days (step 360, a snapshot and an output time); (ii) tc = step 361 (between snapshots: the blended step velocity is rebuilt from t); (iii) the SL8 scenario (queue, retired slots, a user lifetime kernel, one user NaN write giving R31 at the next step, one OUTSIDE particle), tc at day 2 and a second checkpoint of the resumed run at day 4 (a chain of two restarts); (iv) v1.14 I2 and v1.15 G2 key tests through `kelp_run_clock` (step_next continues, the next release starts at next_id) |

Tolerance proposals for G3.3 (part B writes them into tolerances.yaml P3.G3.3):

| Proposed entry | Quantity | abs | rel | Horizon | Metric | Reason for the value |
|---|---|---|---|---|---|---|
| restart_continuation | CK13 (1)-(4) | 0 | 0 | cases (i)-(iii): W10 from t = 0 to 10 days (720 steps at 1200 s), tc as stated | max over every value of every compared array and row; NaN equal iff the bit patterns are equal | both runs execute the same code on the same build and host with the v1.17 math mode (no fastmath, no contraction, no parallel float reduction, M5) from bitwise the same state; any difference means state was lost or rebuilt differently, which is exactly what G3.3 must catch; a tolerance would hide it |
| checkpoint_roundtrip | CK2-CK10: write then read | 0 | 0 | static (one checkpoint per case) | exact per member | a file format stores bytes |
| checkpoint_refusals | CK1, CK10, CK11 refusals and the atomic write | — | — | synthetic | each case raises ValueError naming its item / leaves no partial file | control flow |
| restart_keys | CK4, CK5 (v1.14 I2, v1.15 G2, v1.16 T4) | 0 | 0 | case (iv) | exact | integer rule |

### v1.35 Decided rules: run setup on the step grid (OPEN-30) and non-finite start positions (OPEN-31)

Written 2026-11-22 (P3-T1a), approved 2026-11-22 (D-073); the decisions are the human's (D-066
(3) and (4)). Amends v1.24 K3 (new item (5a)), v1.24 K5 (3), v1.12 S2, v1.30 U4 (pointers added there). Sources:
P2-AUDIT A8-1 (setup checks whole steps of the window and release times, not the record spacing; a run with daily
records and dt = 6400 s passes setup and aborts in step 13 with "step endpoint past next snapshot",
src/parcels/gpu/step/_cpu.py:353-354), A8-2 (a NaN / inf start makes scipy's cKDTree raise "'x' must be finite" for
the whole call, src/parcels/gpu/step/_search.py:48, 170); KELP's steady fallback with a warning,
E/kelp/tracking.py:2343-2358; KELP's start-cell search, E/kelp/numerics/nemo_cgrid.py:449-451, 473-475 (a start point in
no element fails interpolation: INTERPOLATION_FAILED, position kept).

| # | Convention | Statement (types, units) | Cell-level test idea |
|---|---|---|---|
| R30 | Step grid at setup (OPEN-30, D-066 (3); v1.24 K3 (5a)) | After K3 (4) (file_times, float64 s from record 0, n records) and K3 (5) (dt, an integer number of seconds, T3), with a = abs(dt): if n ≥ 2, (1) every record spacing Δ_k = file_times[k + 1] − file_times[k] (k = 0..n−2) is a whole number of seconds and Δ_k % a == 0.0, and (2) (t_run_start − file_times[0]) % a == 0.0 (Python float `%`, exact for integers below 2^53, v1.16 T3); else ValueError before any step and before any output, naming dt, the offending k and Δ_k or t_run_start, and this row. n = 1: no condition (the bracket is always collapsed, steady). In cycle mode the period P = t_last − t_first + Δ_{n−2} (v1.16 T2) is a multiple of a by (1), so the grid holds across a wrap. Function: `check_step_grid(file_times, t_run_start, dt)` (v1.36), also called by `resume_from_checkpoint` (CK11 (4)). Consequence: every step [t, t + dt] lies inside one record interval, so dt_to_next ≥ abs(dt) for every step of an accepted run, the step's "endpoint past next snapshot" error is unreachable from the run path, and KELP's steady fallback is never needed (fork and KELP agree on every accepted run). Release times satisfy T5 on this grid, hence lie on it too. | daily W10 records: dt = 6400 s refused at setup naming Δ_0 = 86400 (A8-1's example; no output file written); dt = 1200 s with t_run_start = 600 s refused naming t_run_start; dt = 7200 s with t_run_start = 3600 s refused; dt = 1200 s from 0 and dt = −1200 s from 864000 accepted; record times (0, 86400, 172801) refused for any dt > 1 (Δ_1 = 86401); a single-record fieldset in cycle mode accepted |
| R31 | Non-finite start positions in the step (OPEN-31, D-066 (4); v1.24 K5 (3)) | In `kelp_rk4_step`, before any search, every evaluated slot (kelp_status ALIVE) whose lon, lat or z is not finite (`np.isfinite` false: NaN, +inf, −inf) is taken out of the evaluation: no nearest-node query, no grid-hash cell, no stage. At the end of the call it gets kelp_status OUTSIDE 3 and failure_reason INTERPOLATION_FAILED 1 (v1.12 S2: its start point lies in no element; `find_elements` returns −1 for it, v1.24 K4), its lon, lat, z unchanged bit for bit (the NaN / inf bit patterns kept), elem −1, diagnostics u, v, w 0.0. The call does **not raise** for it. Every other slot's result is bit for bit the result of the same call with those slots' kelp_status set to NOT_RELEASED (i.e. as if they were not evaluated). `derive_parcels_state` then gives ErrorInterpolation 51 for that particle in that step (v1.12 table), visible to user recovery kernels (K6), reset to Success afterwards and frozen OUTSIDE (K5 (8), OPEN-12 (a)). Applies on the CPU build (Phase 3 BUILD, numerics) and the GPU build (Phase 4: a finiteness test before the search). Reason for INTERPOLATION_FAILED and not OUT_OF_BOUNDS: the start point (stage 1) is in no element, which KELP classifies as an interpolation failure (`ok0` false makes `ok_n` false, nemo_cgrid.py:450-475); OUT_OF_BOUNDS is reserved for an end point outside with all stages inside (S3). No KELP fixture holds such a state (KELP's own search raises there), so the reference of this rule is the contract, not KELP. | 5 ALIVE slots: lon NaN, lat +inf, z NaN, and 2 finite: the call returns; the 3 become (3, 1) with positions bitwise unchanged and elem −1; the 2 finite equal the call with the 3 set to NOT_RELEASED, bitwise; through `execute`: a user kernel writes NaN into x of one id in step k (v1.30 U2): no exception, that id is (3, 1) after step k + 1 with state 51 seen by a following user kernel in step k + 1, every other id bitwise equal to the same run without the write |

### v1.36 Phase 3 interfaces (part A) and binding

Written 2026-11-22 (P3-T1a), approved 2026-11-22 (D-073); binding rules of v1.8 / v1.27 applied to a
new file. Stubs only (typed signatures, docstrings, `raise NotImplementedError`) plus the binding block at the end.

| File | Owner | Implementation module | Contents (`_CONTRACT_NAMES`, part A) | Gate |
|---|---|---|---|---|
| src/parcels/kelp/io/interfaces.py (new package `parcels.kelp.io`, no `__init__.py` needed, v1.27 rule 5) | integration-engineer | src/parcels/kelp/io/_io.py (`parcels.kelp.io._io`) | 11 names: `KelpRunClock`, `ReleaseQueue`, `KelpCheckpoint` (frozen dataclasses), `resolve_capacity` (SL5), `check_step_grid` (R30), `free_retired` (SL4), `kelp_release_queue`, `kelp_run_clock` (accessors, as v1.24 K7), `write_checkpoint`, `read_checkpoint`, `resume_from_checkpoint` (CK1-CK11). Not bound: the constants `CAPACITY_ENV`, `RELEASE_LOOKAHEAD_S`, `CHECKPOINT_FORMAT`, `CHECKPOINT_VERSION`. Part B adds the output names to the same file and tuple. | G3.1, G3.3 (part B maps them) |
| src/parcels/gpu/step/interfaces.py (Phase 2 file) | numerics-engineer | unchanged | docstring of `kelp_rk4_step` amended for R31 (approved 2026-11-22 (D-073)); no signature, field or `_CONTRACT_NAMES` change | R31's gate (part B) |

Why a new package (v1.27 rule 1 applied again): a Phase 3 name added to src/parcels/kelp/run/interfaces.py would make
the existing `parcels.kelp.run._run` fail the binding ("missing") at import, so every closed kelpstep test would turn
into an ImportError until BUILD delivers the name. `parcels.kelp.io` keeps Phase 2 untouched. Its implementation may
import `parcels.kelp.run.interfaces` and `parcels.gpu.step.interfaces` (rule 4: the other side's interfaces), and the
Phase 2 implementation `_run.py` changes in BUILD where v1.33 / v1.35 amend K3 / K5 (front end: `ParticleSet.add`,
SL6). The binding rules 2-6 of v1.27 hold unchanged for the new file (stubs FAIL with NotImplementedError until
`_io.py` exists; plain imports in tests, never `importorskip`).

### v1.37 Memory policy (heavy suites) and the check.py evidence task

Written 2026-11-22 (P3-T1a), approved 2026-11-22 (D-073); the policy is the human's (D-066
(5)); the evidence fixes are P2-AUDIT A6-1 (major), A6-3, A9-1 (PHASE-P2.md carried item 1). Implemented by the
test-engineer as the first Phase 3 task (tests/check.py and tests/contract/conftest.py; orchestra/bin/ is human-only,
ORCHESTRA.md section 9, and needs no change: `lock.held("machine", exclusive=True)` and `orchestra/bin/lock.py machine
--exclusive -- <cmd>` exist). Sources: tests/check.py:125-172 (run_suite holds the machine lock shared), :197-223
(reject_reason), :286-340 (gates); orchestra/bin/lock.py; tests/contract/harness/test_g06_locks.py:88-101 (plain
suites must share the machine lock); P2-AUDIT item 6 (kelpstep peaks at about 3.3 GB on the 7.9 GB WSL VM; two OOM
kills).

| # | Rule | Statement | Test idea (harness suite; part B names the gate) |
|---|---|---|---|
| MP1 | Heavy suites | A suite is **heavy** iff gates.yaml's top-level key `suites` lists it with `heavy: true`. Heavy now: kelpstep (peak about 3.3 GB); data, conversion and wfield (amended 2026-11-29, P4-T0, reason D-097: P3-V peaks 1673, 3577 and 4740 MB, above MP4's 1500 MB, P3-AUDIT A9-1; they were listed not heavy). Not heavy: harness, mesh. Part B adds every Phase 3 suite (expected heavy: they run `execute` on the Peru crop). A suite not listed is **not** heavy (so G0.6's scratch suite keeps sharing, test_g06_locks.py:88-101); every contract suite must be listed (check.py prints a WARNING for an unlisted directory under tests/contract/). | a scratch suite listed heavy and a plain one: never overlap; two plain ones still overlap (G0.6 unchanged) |
| MP2 | Lock | `check.py suite <heavy>` (and every run of a heavy suite that `gates` starts) holds the machine lock **exclusive** for its whole pytest subprocess; other suites hold it shared, as now. Lock order is always machine, then gpu (no lock-order deadlock). perf-runner stays exclusive. The lock wait is recorded (`lock_wait_s`, exists). | two heavy runs serialise; a heavy run waits for a running plain run and blocks new ones |
| MP3 | No nesting | A heavy suite never starts `check.py suite` or `check.py gates` from inside a test (it would wait for its own lock). harness, which does (G0.1, G0.6), stays not heavy. | static check: no test file of a heavy suite contains `check.py` in a subprocess call |
| MP4 | Measurement | Every results JSON records `peak_rss_mb` (the largest resident set of the pytest subprocess tree, e.g. `resource.getrusage(RUSAGE_CHILDREN).ru_maxrss` read after the run, in MB of 10^6 B) and `heavy` (bool). A run of a non-heavy suite above 1500 MB prints a WARNING naming the suite; changing a flag is a contract change (gates.yaml, D-048). | the field exists and is > 0 in a fresh run |
| MP5 | Scratch runs | Agents' scratch runs that load the Peru mesh and run `execute` or build fixtures run under `orchestra/bin/lock.py machine --exclusive -- <cmd>` (the conductor puts this into every such brief; P2-AUDIT A6-2: scratch runs took no lock). | — (brief rule; audited) |
| MP6 | Gates | `check.py gates` runs suites one after the other (as now), each heavy one under MP2; with E2 each suite runs at most once per invocation. | covered by E2 |
| E1 | Fresh runs are evidence only if usable (A6-1) | `gates` applies `reject_reason` to the record its own `run_suite` returns, exactly as to stored records; a rejected fresh run is not evidence: the gates of that suite FAIL with the reason printed (e.g. "tree fingerprint differs (or the tree changed during the run)"); no automatic re-run loop. | a scratch suite whose test touches an untracked file during the run: `gates` FAILs with that reason, it does not PASS on the run |
| E2 | One run per suite per invocation (A6-1) | Within one `gates <phase>` invocation every suite is run (or its stored evidence taken) at most once, and every gate of that suite is judged on that one record. | a phase with two gates on one scratch suite and no evidence: exactly one new results file |
| E3 | Incomplete runs are not evidence (A6-3) | `reject_reason` rejects a record whose `exitstatus` is not 0 or 1 (pytest: 0 all passed, 1 tests failed; 2 interrupted, 3 internal error, 4 usage error, 5 no tests, negative = killed by a signal) or whose `tests` list is empty: "incomplete run (exitstatus X, N tests)". A killed run then never sticks as the latest evidence. | planted records `{"exitstatus": -9, "tests": []}` and exitstatus 2 with 10 tests: both rejected; `gates` re-runs |
| E4 | Rows show the evidence (A6-3) | Every gate row prints and stores the evidence file name and its exitstatus, for `tests: all` and for prefix gates alike. | the gates JSON rows have `evidence_file` and `exitstatus` |
| E5 | Stub-failure classification (A9-1) | At a test freeze the test-engineer runs `check.py stub-failures <suite>` (new subcommand): one full run of the suite on the current stubs; every failed or errored test gets a class from the innermost traceback frame inside the repository: **stub** = NotImplementedError raised in a `src/parcels/**/interfaces.py`; **assert** = AssertionError or pytest's `Failed` (e.g. "DID NOT RAISE") raised in the test file; **code** = any other exception whose innermost repository frame is under `src/parcels/` (fork behaviour BUILD must change; listed with the message for the conductor's review against the contract); **other** = everything else: an exception in test code, conftest or test helpers (p0lib / p2lib), a collection error. The classes are recorded per test in the results JSON (via the tests/contract/conftest.py sidecar: `exc_type`, `crash_path`, `failure_class`); tests that pass on the stubs are listed. Exit status non-zero iff any test is **other** (a test defect: the freeze is refused). The freeze record (D-0xx entry or task report) lists the counts per class. | a scratch suite with four planted tests (NotImplementedError from a scratch interfaces.py stub, a false assert, a ValueError from a scratch src module, an `ast.walk(None)` in the test): classes stub, assert, code, other; exit non-zero; D-062's and D-063's defects would be **code** and **other** |
| E6 | Scope | E1-E5 change tests/check.py and tests/contract/conftest.py only; no gate membership, tolerance or expected id changes; `freeze-ids` and the tests manifest are re-frozen as usual after the change. | — |

### Part B (P3-T1b): v1.38-v1.44

Written 2026-11-22 (P3-T1b architect), reason ORCHESTRA G3.2a / G3.2b, PHASE-P2.md "Issues carried forward" items 2
and 4 (audit A1-1, A2-1, A2-2, A2-4, A3-1, A4-1..A4-3, A5-1, A7-1), RISKS R-006, the part-A marker (which this
part replaces; its text is kept below as the record of what part A deferred). Status of every subsection: **approved
2026-11-22 (D-073)**; decisions in DECISIONS D-072 (approved, D-073). Every real choice is an
OPEN item of v1.38 (OPEN-40..OPEN-46) with a recommendation; the rows are written for the recommended option (a).
Part A's rules (v1.32-v1.37) are not changed; where part A deferred an item to part B (the marker) it is filled here
and named. No existing number, tolerance, metric, subset, horizon, gate, suite, test path, signature or expected test
outcome is changed; `_CONTRACT_NAMES` of src/parcels/kelp/io/interfaces.py (a part-A file) gains the four
output names of v1.42. Plan inconsistencies (ORCHESTRA.md section 6): items 1-6 stay resolved (v1.20, D-027,
D-037..D-040); no row of part B reopens one. GPU math mode: v1.17 (OPEN-14 (A), D-042) is unchanged: Phase 3 is the
CPU build (every P3 / P3a gate gpu false); fastmath off, no FMA contraction, IEEE division / sqrt, KELP's libm per
call site (v1.24 K10) are what makes G3.3's bit-identical continuation and G3.2b's exact codes possible, and P3a
G2.1a now tests the CPU side of M1 / M2 (audit A1-1, v1.41 AU1) and, since 2026-11-28 (P3-T1i, reason D-091), M5's
rule on the CPU's `parallel=True` loops: the allow-list scan and the thread-count check of v1.45. The GPU (libdevice cos, M4 / M7) changes none of
the P3 numbers: a GPU restart case and GPU status counts are Phase 4 contract-step items (v1.34 CK12, RISKS R-009).

### v1.38 Open items (Phase 3 rows, part B)

Written 2026-11-22 (P3-T1b), approved 2026-11-22 (D-073). Numbering continues OPEN-39 (v1.32).
Every row of v1.39-v1.44 is written for the recommended option; "Consequence per option" says what changes otherwise.

| OPEN | Question | Options | Recommended | Consequence per option | Resolution |
|---|---|---|---|---|---|
| OPEN-40 | Output format. v1.14 I4 ("stock Parcels zarr layout"), ORCHESTRA G3.2a ("dims, variables, dtypes, attributes") and G5.3 ("zarr readable by stock Parcels tooling") say zarr; stock Parcels 4.0.4.dev7 and the fork write **Parquet** (pyarrow; src/parcels/_core/particlefile.py, identical to stock: `get_schema` :32-49, `set_metadata` :127-136, `write` :146-186), and the stock reader `read_particlefile` :230-292 refuses any suffix other than ".parquet" | (a) **follow stock: Parquet** through the stock `ParticleFile` (long form, one row per written particle and write, one row group per write); G3.2a's "dims, variables, dtypes, attributes" reads "columns, Arrow dtypes, field and schema metadata, row order"; v1.14 I4 amended (v1.39 O14); G5.3's "zarr" reads "Parquet" (the Phase 5 contract step confirms; asynchronous writing stays Phase 5); (b) a fork-only zarr writer, as ORCHESTRA's wording says; (c) both | (a): the only format the pinned stock tooling opens; ORCHESTRA's zarr wording predates the stock change to Parquet | (a): v1.39 as written; ORCHESTRA G3.2a / G5.3 wording is the human's to update (the gate check itself is v1.39 O10, O11). (b): "opens with stock Parcels tooling" fails by construction (`read_particlefile` asserts ".parquet"); a new writer and schema contract. (c): two writers and twice the tests; the zarr half still fails O10 | decided (a), D-073 |
| OPEN-41 | How the fork extras enter the file (v1.12 "both KELP codes are written (int8)", v1.18 PK4 `parcels_fork_commit`, v1.25 C6 "the resolved pair is also an output attribute") while G2.3 forbids any script change | (a) **writer side, KELP path only**: the fork's `ParticleFile` (front-end file, BUILD) appends two int8 fields `kelp_status`, `failure_reason` after the pclass fields, and the fork's schema-metadata keys after the stock keys, when the set runs on the KELP path; values from the SoA by particle_id; the fork's stock path writes exactly stock's file (v1.24 K2); (b) as (a), plus `parcels_fork_commit` on stock-path files too (PK4 "fork output" read literally); (c) the KELP path adds two `Variable`s to the user's pclass at setup so the unchanged stock writer writes them; (d) a sidecar file | (a): no script change, the stock path stays stock (K2), the codes come from the authoritative SoA, not from a per-step copy | (a): v1.39 O2, O7. (b): O7 (2) adds that key on the stock path; O11's stock-path check allows it. (c): user kernels see two new particle variables, the pclass changes (CK6's pclass check, scripts that list variables), codes copied every step. (d): stock tooling reads trajectories without codes; G3.2b counts from two files | decided (a), D-073 |
| OPEN-42 | Rows of particles not yet released (PENDING slots and the release queue, v1.33 SL2) | (a) **stock row rule**: stock `_to_write_particles` on Parcels' t (particlefile.py:204-227) decides, as on the stock path: a not-yet-released particle (Parcels t = its release time, v1.33 SL9) has its first row at the write whose time equals its release time, with codes (NOT_RELEASED 4, NONE 0), and none before; (b) KELP's layout: a row for every particle of the set at every write, NOT_RELEASED rows before release (KELP's NetCDF writer, E/kelp/writers.py:454-491) | (a): the fork's row set equals stock Parcels' for the same script (G3.2a); KELP's counts are recovered exactly by v1.40 SC1 (a particle without a row before its release time counts as NOT_RELEASED) | (a): v1.39 O4. (b): rows stock never writes (positions of unreleased particles), the row set differs from stock's, the writer needs its own selection | decided (a), D-073 |
| OPEN-43 | KELP reference of G3.2b ("status counts match KELP on the edge cases"); audit A4-1: no particle fails in G2.1, and F-E runs 3 steps at step level only | (a) **both**: the F-E cases through `ParticleSet.execute` with an output file (3 steps, existing fixture), and a new multi-step execute-level KELP fixture **F-M** (W10, 10 days, daily releases at days 0-4, particles at the open edges, the coast, the bottom, the surface, plus an interior control; v1.43); (b) F-E through execute only; (c) F-M only | (a): F-E pins every row S1-S10 by design; F-M exercises failures over many steps, sticky OUTSIDE for days, the release queue and the K5 (8) reset at scale, through the writer, which A4-1 found unexercised | (a): v1.40 SC2, SC3; fixture F-M. (b): A4-1 stays open; no new fixture. (c): rows without natural cases in F-M (S9 nodes, S10 at a step) are not counted at execute level | decided (a), D-073 |
| OPEN-44 | Interior analytic case vs stock Parcels (G3.2b second half). RISKS R-006: the p0 analytic goldens are planar Cartesian; audit A7-1: no independent (non-KELP) check of the KELP path | (a) **a new spherical case F-A** in the NEMO layout the KELP path reads (derived-mesh schema of section 4, regular 1/12° lon / lat grid at 12.1-14.5° S, 5 levels with a partial bottom cell, uniform zonal flow (same at every level), W = 0 by continuity, 11 identical daily records), run by stock Parcels and by KELP in the oracle env, closed-form trajectories stored; gated: status counts fork vs stock (SC4 (1)) and fork positions vs the closed form with a tolerance from the scheme (uniform face values are reproduced exactly, so only rounding remains, SC4 (2)); stock positions reported; (b) the p0 planar goldens: the KELP path cannot run them (no NEMO mesh; metres instead of degrees); (c) the interior of the real W10 runs, fork vs the P0 stock golden: not analytic; stock reads W from the file (D-019) and deletes 116 particles with 52 (R-007), so counts legitimately differ | (a): the only case both codes run unchanged with a known answer; spherical metrics (cos(lat) at three latitudes), every level and the partial bottom cell (as particle location and in the W column) are exercised; R-006's "tolerances from the interpolation scheme" become numbers | (a): v1.40 SC4, SC5; fixture F-A; P3.G3.2b analytic_interior; R-006 closed for the horizontal part, the vertical part (W ≠ 0) stays open. (b): needs a planar mode on the KELP path (new rows). (c): only an R report is possible; G3.2b's second half has no P test | decided (a), D-073. SC5 / F-A amended by D-078 (OPEN-47 option (2)) (note added 2026-11-28, P3-T1f, reason D-078): SC5's closed form carries KELP's metric factor fac and states stock's λ_M (RISKS R-010, next to R-006); F-A has 6 levels with level 5 land (NEMO jpk layout), so stock's depthw axis covers every z0 (the K = 5 layout had made stock delete the 12 z0 = 43 m ids; RISKS R-011 records the Peru counterpart); the stock run uses float64 positions. The option text above is unchanged |
| OPEN-45 | Where the Phase 2 audit test rows (A1-1, A2-4, A4-3 (2), A5-1) and the code-fix tests (A2-1, A2-2, A3-1) are gated; the P2 / P2a gates are closed (tag gate-P2) | (a) **gate group P3a** (judged with the Phase 3 gate, as P2a was with Phase 2) with new gate ids per topic: G2.1a, G2.2a, G2.3a (suite kelpstep), G1.1b (suite conversion), next to the harness gates G0.1a, G0.6a of v1.37; new test files only, P2 / P2a membership unchanged; the Phase 3 gate passes iff `check.py gates P3` and `check.py gates P3a` both PASS; (b) add the files to the P2 / P2a gates; (c) put them into the G3.x gates | (a): closed gates stay closed; the Phase 2 topics stay visible as such | (a): gates.yaml P3a as written. (b): P2 gate membership changes and no longer matches the gate-P2 tag. (c): G3.x mix Phase 2 code checks with run-loop checks | decided (a), D-073 |
| OPEN-46 | v1.26 F5 "each record built once" (informative; audit A4-3: the counter was never implemented) and v1.34 CK8's "record builds are counted" | (a) **bound test accessor** `kelp_record_builds(pset)` (parcels.kelp.io.interfaces, v1.42) and the count gated exact: a W10 run from t = 0 over 10 days builds each record 0-10 exactly once; a resumed run builds exactly the records its brackets need; (b) F5 stays informative (no accessor; reported only) | (a): a cache bug (a record rebuilt every step, or records never evicted) costs time and memory without changing a value, so only a count can catch it; integers, exact | (a): P3a G2.1a record_builds; P3.G3.3 restart_continuation (CK8 part). (b): no new name; CK8's test idea reports the count | decided (a), D-073 |

### v1.39 Output (G3.2a)

Written 2026-11-22 (P3-T1b), approved 2026-11-22 (D-073). Reason: ORCHESTRA G3.2a; v1.12 dtypes
bullet ("Output (Phase 3): both KELP codes are written"), v1.14 I4, v1.16 T6 / T7, v1.18 PK4, v1.25 C6; the
part-A marker's deferred item "the output row set per output time" (v1.33 SL7, SL10, v1.34 CK13 (4)). Written for
OPEN-40, OPEN-41, OPEN-42, option (a) each. Sources: src/parcels/_core/particlefile.py (fork, identical to stock:
`get_schema` :32-49, `ParticleFile.__init__` :76-119 (suffix ".parquet", mode None / "w", compression "zstd"),
`set_metadata` :127-136, `write` :146-186, `_get_vars_to_write` :200-201, `_to_write_particles` :204-227,
`read_particlefile` :230-292); src/parcels/_core/particleset.py:406-409 (metadata and `parcels_kernels` at execute),
:441-476 (initial write at the start time, then a write at every outputdt between kernel calls; the file closes when
execute returns); src/parcels/_core/particle.py:123-175 (default Particle: written variables t float64, z, y, x of
the spatial dtype, particle_id int64, each with attrs; dz, dy, dx, dt, state not written); src/parcels/kelp/run/
_run.py:782-888 (K5 (5)-(9): Parcels' t advances for ACTIVE particles only; deleted particles leave Parcels' data in
their deletion step); the stock references ~/data/golden/p0/parcels/{short_1k_1d,w10_10k}/parcels_traj.parquet
(oracle/golden_parcels.py, stock 6befcc70, PROVENANCE "output_convention"); E/kelp/writers.py:139-160, 454-491 (KELP's
status / failure_reason attributes; a row for every particle at every output). Units: x degrees east, y degrees
north, z m positive down, t s since the fieldset's time origin (record 0, v1.16 T1); codes as v1.12.

| # | Convention | Statement (types, units) | Cell-level test idea |
|---|---|---|---|
| O1 | Format and file (OPEN-40 (a)) | The output is the stock `ParticleFile` file: one Parquet file per `execute` call (suffix ".parquet"; an existing path refused unless mode "w"; compression as given, stock default "zstd"), long form (one row per written particle and write), one row group per write, written by pyarrow's `ParquetWriter`. The KELP path uses the same class; it adds only O2 (2), O7 (2) and O9 (2). Passing the same `ParticleFile` object to a second `execute` fails as on the stock path (particlefile.py:161); a new file per call is the user's duty, as stock. | a KELP-path run: `pyarrow.parquet.ParquetFile(path).num_row_groups` == the number of writes; the same ParticleFile in a second execute raises as on the stock path |
| O2 | Columns and Arrow dtypes | (1) the pclass Variables whose `to_write` is not False, in pclass order, Arrow type `pa.from_numpy_dtype(Variable.dtype)` (stock `get_schema`): default `Particle`: t double, z float, y float, x float, particle_id int64; with `get_default_particle(np.float64)` z, y, x double; user Variables with their own dtype; (2) on the KELP path only (OPEN-41 (a)), appended after (1): `kelp_status` int8 and `failure_reason` int8 (v1.12 dtypes; KELP stores status as int32, compared by value, v1.13 ST5). No other column: no slot index, no Parcels `state` (to_write False, v1.12), no u, v, w diagnostics. | default Particle on the KELP path: field names == ["t", "z", "y", "x", "particle_id", "kelp_status", "failure_reason"], types (double, float, float, float, int64, int8, int8); the fork's stock-path run of the same script writes the first five only |
| O3 | Values | x, y, z: the Parcels-visible arrays at the write: the float64 SoA lon, lat, z cast to the pclass dtype, round to nearest (v1.24 K5 (5), OPEN-13 (a)); at the initial write of a set's first call (no step has run) the pclass-cast release values, as stock. t: Parcels' t (float64 s since the fieldset origin): the run clock for an ACTIVE particle, its release time for a not-yet-released one (v1.33 SL9). particle_id: v1.14. kelp_status, failure_reason: the pair of the particle's slot at that step boundary (after the last completed step, before the next step's release write and activation, v1.33 SL11); (NOT_RELEASED 4, NONE 0) for a particle in the release queue (no slot). User Variables: Parcels' values (v1.13 ST9), as stock. Function: `kelp_output_codes(pset, particle_ids)` (v1.42). | after an execute, every row's pair equals `kelp_output_codes` of its id at that write; at the last write it equals the id's `kelp_state` pair; with the default Particle the last write's x == float32(kelp_state lon) bit for bit |
| O4 | Rows per write (OPEN-42 (a)) | The rows of a write at time T are the particles of Parcels' data selected by stock `_to_write_particles(pset._data, T)` (abs(t − T) ≤ abs(dt)/2, finite t and id). On the KELP path, per state: ACTIVE ALIVE and ACTIVE OUTSIDE particles at every write (their t is the run clock; OUTSIDE ones frozen, written with their codes, OPEN-12 (a), v1.13); a PENDING or queued particle only at a write with T == t_release (its Parcels t stays at t_release until it is ACTIVE, v1.24 K5 (9)), with (4, 0); a RETIRED particle never after its deletion step (it leaves Parcels' data in that step, v1.30 U6, before the next write), so its last row is the last write at or before the start of its deletion step (v1.33 SL7 "not written at later output times"); a FREE slot holds no particle. KELP writes every particle at every output, NOT_RELEASED included; v1.40 SC1 maps the two. | one set, outputdt = dt = 1200 s: id 0 released at 0 and deleted by a user kernel in step 5 has rows at 0..5·dt only; id 1 started at an F-E S2 position has a row at every write, (3, 1) from the write after its failing step; id 2 released at 3·dt has its first row at 3·dt with (4, 0); id 3 released 2 days after the start (queued, L = 72) has its first row at its release time |
| O5 | Row order | Within a write, rows in the order of Parcels' data (stock `indices_to_write`, ascending); row groups in write order (increasing t forward, decreasing backward). Parcels' data order on the KELP path is creation order with deletions removed (v1.33 SL9): ascending particle_id for every set built by `ParticleSet(...)` and `add` (ids increase, v1.14 I2, v1.33 SL6), unless the user passes `particle_ids` out of order (then Parcels' order, as stock). Never slot order (v1.14 I4). | the SL8 scenario: particle_id strictly increasing in every row group; capacity 350 and 700 write identical row sets (SL10) |
| O6 | Write times and setup order | As stock `execute`: an initial write at the call's start time, then one at every `outputdt` between kernel calls (step boundaries); the file is closed when `execute` returns. KELP-path additions: (1) `ParticleSet.execute` runs K3 (first KELP-path call of the set; on a resumed set the CK11 checks have run already) and the run-window checks of K3 (6) for this call **before the initial write**, so every refusal (v1.35 R30, v1.12 S13, a window that is not whole steps, O12) leaves no output file, and O3 has a SoA at the initial write; (2) `outputdt` must be a whole multiple of abs(dt) (`outputdt % abs(dt) == 0.0`, Python float, exact for integer seconds, v1.16 T3), else ValueError at (1) naming outputdt and dt (otherwise the stock loop ends a kernel call inside a step, which K3 (6) refuses after the initial write). | dt 1200 s, outputdt 1800 s: ValueError, no file; R30's dt = 6400 s case: ValueError, no file; outputdt 14400 s: writes at 0, 14400, ... s |
| O7 | Schema metadata | (1) The stock keys in stock order with stock content: feature_type "trajectory", Conventions "CF-1.6/CF-1.7", ncei_template_version "NCEI_NetCDF_Trajectory_Template_v2.0", parcels_version (the fork's `parcels.__version__`), parcels_grid_mesh (repr of the fieldset mesh), parcels_kernels (the kernel names of that call, e.g. "AdvectionRK4_3D_KELP DeleteOnError"). (2) KELP path only (OPEN-41 (a)), after them, in this order (`OUTPUT_METADATA_KEYS`, v1.42), all UTF-8 strings: `parcels_fork_commit` (O8), `kelp_output_version` "1", `kelp_mesh_path`, `kelp_mesh_source` (file / fieldset / env, v1.25 C6; on a resumed set the stored value, CK7), `kelp_w_source`, `kelp_w_surface`, `kelp_w_file` ("" if none), `kelp_on_exhausted`, `kelp_dt_s` (dt as an integer string, e.g. "1200", "-1200"), `kelp_t_run_start_s` (`repr(float(t_run_start))`, e.g. "0.0"); on a resumed set kelp_mesh_path is the mesh file in use (CK11 (3)). No wall-clock value, so two runs of the same script write identical schemas (SL10, CK13). Function: `kelp_output_metadata(pset)`. This is v1.25 C6's output attribute (the resolved W pair and the mesh source) and v1.18 PK4's `parcels_fork_commit`. | keys == the stock reference's keys followed by OUTPUT_METADATA_KEYS; kelp_w_source / kelp_w_surface equal `kelp_run_config(pset)`; the fork's stock-path file has the stock keys only |
| O8 | `parcels_fork_commit` (v1.18 PK1, PK4) | `parcels_fork_commit()`: the 40-hex git commit (HEAD) of the checkout or worktree whose src/ holds the imported `parcels` package, followed by "-dirty" iff `git status --porcelain --untracked-files=no -- src` there is non-empty; "unknown" if that directory is not in a git work tree or git fails. Computed once per process. Used by O7 and by the checkpoint (v1.34 CK9). | in the main checkout equal to `git rev-parse HEAD` (plus "-dirty" with a modified tracked file under src/); a copy of src/ outside any git tree gives "unknown" |
| O9 | Field metadata | (1) pclass fields: the Variable's attrs (stock); t gets the fieldset time interval's CF attrs (units "seconds since <record 0>", calendar; v1.16 T7). (2) `kelp_status`: long_name "KELP particle status", flag_values "1 2 3 4", flag_meanings "alive beached outside not_released"; `failure_reason`: long_name "KELP particle failure reason", flag_values "0 1 2 3 4", flag_meanings "none interpolation_failed out_of_bounds surface_hit bottom_hit" (KELP writers.py:139-160, as strings: Arrow field metadata holds strings; `OUTPUT_STATUS_ATTRS`, `OUTPUT_REASON_ATTRS`, v1.42). | field metadata of t, z, y, x, particle_id equal the stock reference's bytewise; the two extra fields carry exactly these keys and values |
| O10 | "Opens with stock Parcels tooling" (G3.2a) | In the oracle env (`orchestra/bin/run-oracle`, stock Parcels 4.0.4.dev7), on the fork's KELP-path file: `parcels.read_particlefile(path)` (decode_times True) and `read_particlefile(path, decode_times=False)` return without error with every column (the two extras included) and the file's row count; with decode_times True, t decodes to the datetimes the same call gives on the stock reference at equal t values (t = 0 → 2013-10-01T12:00:00); `pyarrow.parquet.read_table` in the oracle env gives the same values as in the fork env. | a run-oracle subprocess dumps column names, dtypes, row count, the decoded first and last t, and the sha256 of each column's bytes; the test compares with the fork-env pyarrow read |
| O11 | Schema equality with stock (G3.2a) | For the same script and pclass, the fork's KELP-path file and the stock reference have: (1) the same pclass fields (names, order, Arrow types, field metadata bytewise), followed by exactly the two extras; (2) the same stock schema-metadata keys in the same order with equal values except parcels_version (any string) and parcels_kernels (the one-token kernel change of G2.3), followed by the O7 (2) keys; (3) one row group per write and the same write times. The fork's stock-path run (stock kernel) of the same script writes a schema equal to the stock reference's except parcels_version. Row values are not compared with stock (another W and another step; G2.1 compares numbers with KELP). References: ~/data/golden/p0/parcels/short_1k_1d/parcels_traj.parquet (default Particle, 1 day, 1000 particles) and F-O (float64 Particle plus a float32 user Variable with attrs, v1.43). | the G2.3 one-token copy (tests/contract/kelpstep/scripts/golden_parcels_kelp.py) run for 1 day on the short_1k_1d release set, and the one-token copy of the F-O script, each vs its stock reference |
| O12 | Refusals of the writer path (KELP path) | Before any step and any output (O6 (1)): a pclass Variable named `kelp_status` or `failure_reason` (ValueError naming it and this row); outputdt not a whole multiple of abs(dt) (O6 (2)). | each raises; no file exists afterwards |
| O13 | Output across a restart (v1.34 CK13 (4); the deferred "row set" item) | Each call writes its own file (O1). By O3 / O4 the rows at a step boundary depend only on Parcels' data and the SoA there, which a checkpoint keeps (CK2, CK6), so the resumed call's initial write at tc equals the unbroken run's write at tc whenever tc is a write time of it, and CK13 (4) holds as written. When tc is not on the unbroken run's output grid (CK13 case (ii)), the resumed call writes at tc + k·outputdt, which U does not have; then file B is compared with the second file of the in-process control split U' of CK13 (same tc, same outputdt) bit for bit, and file A with U for t ≤ tc (filling CK13 (4)'s "times present in both files"). | CK13 case (ii): B == U'₂ row set by row set; case (i): B's first row group == U's row group at tc |
| O14 | v1.14 I4 amended (OPEN-40 (a)) | I4 "The trajectory dimension of the output is indexed by particle_id (stock Parcels zarr layout, G3.2a)" reads: the output identifies trajectories by the particle_id column (attrs cf_role "trajectory_id") of the long-form Parquet table (stock Parcels 4.0.4.dev7 layout); the output never exposes slots. I4's test idea stands: the set of particle_id values in the files of a run == the ids of the particles ever released. | as I4 |

### v1.40 Status counts (G3.2b)

Written 2026-11-22 (P3-T1b), approved 2026-11-22 (D-073). Reason: ORCHESTRA G3.2b; audit A4-1,
A4-2, A4-3 (1), A7-1; RISKS R-006, R-007; v1.12 rules ("status counts equal KELP's (G3.2b)", "Reverse direction");
v1.33 SL2 (queued particles are NOT_RELEASED); the marker's item (6). Written for OPEN-43 and OPEN-44, option (a).
Sources: E/kelp/writers.py:454-491 (every particle, every output, status and failure_reason); oracle/golden_parcels.py
(stock DeleteOnError recovery kernel and its deletion log, D-022); ~/data/golden/p2/kelp_edge/cases.npz (F-E);
~/data/golden/p0/analytic/PROVENANCE.json (planar, closed form); src/parcels/_core/utils/interpolation.py:65
(stock deg2m = 1852·60) and E/kelp/core/geometry.py:28 (KELP METERS_PER_DEG_LAT = 111120.0, the same value).
SC4 and SC5 amended 2026-11-28, P3-T1f (reason D-078: OPEN-47 decided, option (2) of the P3-T1e analysis; RISKS
R-010, R-011 next to R-006). Added sources: kelp/numerics/nemo_cgrid.py:100-107, 184-193 (oracle env; KELP's face
fluxes u·e2u, its plane edge lengths with M); stock Parcels 4.0.4.dev7 in the oracle env (read only):
_core/model.py:225-228 (CGrid_Velocity on F-A), interpolators/_xinterpolators.py:235-246, 291-292, 312-315 and
_core/utils/interpolation.py:178-198 (edge weights Δφ·deg2m, jac = det·deg2m, u /= deg2m·cos(y)), _core/mesh.py:11,
:41-45 (EARTH_RADIUS, deg2m = 111120.0 m = M), _core/particle.py:138-178 (`get_default_particle`, float32 x, y, z by
default) (P3-T1e facts F2, F3).
SC2 (1) and SC4 (1): T = 0 clause added 2026-11-28, P3-T1h, clarification (D-054), D-090 (the pair at T = 0 is SC1's
(NOT_RELEASED 4, NONE 0), as v1.39 O3 gives for the initial write and SC3 already states; no number, threshold, gate or
attainable expected outcome changed; P3-T4b contract issue 2) (sentence added 2026-11-28, P3-T1h, reason D-090).

| # | Convention | Statement (types, units) | Cell-level test idea |
|---|---|---|---|
| SC1 | Status counts | For a write time T and a run whose particles are the id set P (known from the release set): count(T, s, r) = number of ids p ∈ P whose pair at T is (s, r), where the pair at T is the row of p at T (O3); (NOT_RELEASED 4, NONE 0) if p has no row at T and T < t_release(p) (forward; T > t_release backward) (O4, v1.33 SL2); p is counted as "deleted" (a separate count, not a pair) if it was deleted before T. Any other missing row (a released, undeleted particle) and any pair outside the five of v1.12 is a failure. KELP: the count over every trajectory of its output at time T (status int32 compared by value); KELP never deletes. At T = 0 KELP has no record (v1.16 T6): its pair is (4, 0) for every particle (before step 0 every particle is NOT_RELEASED; release_step-0 particles become ALIVE in step 0, v1.12 S10). Matching by time value only (T6). | a synthetic file and release list give the expected counts; a file lacking one released particle's row at one T fails; a row with (1, 2) fails |
| SC2 | KELP edge cases through execute (OPEN-43 (a), F-E; audit A4-3 (1)) | One ParticleSet holding every F-E case (float64 start lon, lat, z; t = 0, or t = 2400 s for the S10 cases, release_step 2), default Particle, run config continuity + residual (v1.25 C5), `execute([AdvectionRK4_3D_KELP, recorder], dt = 1200 s, runtime = 3600 s, output_file with outputdt = 1200 s)`; `recorder` is a user kernel after the KELP kernel recording (particle_id, particles.state) per step. Gated: (1) per case and T ∈ {0, 1200, 2400, 3600} s the pair at T (SC1, from the file) equals F-E status / failure_reason at index T / 1200 for T > 0, and (NOT_RELEASED 4, NONE 0) at T = 0 for every case (SC1's T = 0 rule; O3: the initial write precedes step 0's release write and activation, so every slot or queued particle is NOT_RELEASED there; F-E index 0 is the start state handed to KELP, ALIVE for the immediate cases, not a KELP output record, v1.16 T6; as SC3 "T = 0 by SC1") (T = 0 clause added 2026-11-28, P3-T1h, clarification (D-054), D-090: the earlier wording "F-E at index T / 1200" for T = 0 could not hold together with O3); (2) count(T, s, r) equal (the counts of the pairs of (1)); (3) after the call `kelp_state` lon, lat, z equal F-E index 3 within 1e-6 m (as P2.G2.2 status_mapping); (4) the recorder saw state ErrorInterpolation 51 for every case whose F-E pair becomes (3, 1) in step n, ErrorOutOfBounds 60 for (3, 2), in step n only, and Success in every other step it saw the particle (v1.24 K6; A4-3: code 51 through a user kernel). The cases are independent (no inter-particle term, v1.33 SL10), so one set equals per-case runs. | as stated; the same set built in reversed case order gives the same per-case results |
| SC3 | Multi-step execute-level case (OPEN-43 (a), F-M; audit A4-1) | The F-M release set (lon, lat, z float64; release time t_release = 86400·d s, d = 0..4) in one ParticleSet (t as timedelta64 from the fieldset origin; particle_id = release-set row order, v1.14 I3), default Particle, continuity + residual, `execute(AdvectionRK4_3D_KELP, dt = 1200 s, runtime = 10 days, output_file outputdt = 14400 s)`, default capacity (SL5). Per write time T = 0, 14400, ..., 864000 s (61; KELP's 60 records matched by time value, T = 0 by SC1): gated (1) per id the pair equals F-M's; (2) count(T, s, r) equal for every pair; (3) per id the rows follow O4 (first row at t_release, a row at every later write); reported, not gated: (4) separations h, v (P2 definition) of the file's x, y, z (widened) from F-M's lon, lat, z per group (edge_S, edge_N, edge_W, coast, bottom, surface, interior): median, p95, max and the count equal to KELP's value rounded to float32; (5) per day and group the number of ALIVE → OUTSIDE transitions (fork and KELP). A non-finite position at a compared point fails (SC6). | as stated |
| SC4 | Interior analytic case vs stock Parcels (OPEN-44 (a), F-A; R-006, A7-1; R-010, R-011 and OPEN-47 option (2), D-078, added 2026-11-28, P3-T1f) | On the F-A files, the fork (KELP path, continuity + residual; continuity W is 0 there) runs the F-A release set with `[AdvectionRK4_3D_KELP, DeleteOnError]` (oracle/golden_parcels.py's recovery kernel, copied into the test's script), dt 1200 s, 10 days, outputdt 14400 s; the stock run with `[AdvectionRK4_3D, DeleteOnError]` (W from the F-A grid_W file, 0) and pclass `parcels._core.particle.get_default_particle(np.float64)` (float64 x, y, z in stock_traj.parquet; the default Particle's float32 storage would add up to 267 m of rounding drift, P3-T1e F3; name as D-076 (2); pclass added 2026-11-28, P3-T1f, reason D-078) is stored in the fixture. Gated: (1) status counts: at every write time T > 0 the fork's count of (ALIVE 1, NONE 0) == the number of stock rows == 60, and at T = 0 (the initial write, before step 0) the fork's count of (NOT_RELEASED 4, NONE 0) == the number of stock rows == 60 and its count of (ALIVE 1, NONE 0) == 0 (O3, SC1's T = 0 rule; as SC3 "T = 0 by SC1"; T = 0 clause added 2026-11-28, P3-T1h, clarification (D-054), D-090: the earlier wording "at every write time ... (ALIVE 1, NONE 0) == 60" could not hold at T = 0 together with O3); both deletion logs empty; every id has a row at every write in both files (by the v1.12 reverse mapping a stock deletion with 60 / 51 would count as (3, 2) / (3, 1) and fail); (2) fork positions vs the closed form of SC5, by id and time from the fork's float64 state (`kelp_state` after each of 60 execute segments of 14400 s, as P2.G2.1 trajectory): horizontal h max ≤ 1e-5 m, vertical v max ≤ 1e-6 m (P3.G3.2b analytic_interior). Reported, not gated (G3.2c; list rewritten 2026-11-28, P3-T1f, reason D-078; was "stock positions vs the closed form and vs the fork, KELP vs the closed form (F-A self-check)"): (a) stock (float64) vs λ_M of SC5 (closed_form.npz lon_m; F-A self-check (6) bounds it as test data); (b) fork vs stock, which is KELP's metric factor fac (expected about 61 m max after 10 days, RISKS R-010); (c) KELP vs SC5 (closed_form.npz lon; F-A self-check (1)); each as h and v, median, p95, max and the number of compared points (SC6 (2)). Gated parts (1) and (2) are unchanged (D-078). | as stated |
| SC5 | Closed form of F-A (amended 2026-11-28, P3-T1f, reason D-078: OPEN-47 option (2); was λ(t) = λ0 + t·u0 / (M·cos(φ0·DEG2RAD)), which is λ_M below, and "z0 the mid-depth of level k" for the 5-level layout) | A particle starting at (λ0, φ0, z0), z0 the mid-depth of wet level k (z0 = (zw[k] + zw[k + 1]) / 2 for k < 4; zw[4] + e3t_ps / 2 = 43 m for the partial bottom level k = 4, the last wet level; level 5 is land everywhere (F-A, NEMO jpk layout) and holds no particle; so z0 = 5, 15, 25, 35, 43 m, values unchanged), moves along its latitude with the stored face velocity u0 = float64(float32(0.1)) m/s. Gated closed form (KELP's scheme, which the fork reproduces bit for bit, G2.1): λ(t) = λ0 + ((t·u0)·fac)/(M·cos(φ0·DEG2RAD)), φ(t) = φ0, z(t) = z0, with fac = (ra·DEG2RAD)/M (≈ 1.000710254), ra = 6371229.0 m (the F-A mesh's radius, NEMO's), M = 111120.0 m per degree (KELP METERS_PER_DEG_LAT = 1852·60, equal to stock Parcels' deg2m) and DEG2RAD = π / 180, all float64, evaluated in exactly this order: fac = (ra·DEG2RAD)/M first; then (t·u0), times fac, divided by the product M·cos(φ0·DEG2RAD), added to λ0. Source of fac: KELP divides the face flux u·e2u·e3u (e2u = ra·Δ·DEG2RAD from the mesh) by its own plane edge length M·Δφ, so its velocity is u0·fac (kelp/numerics/nemo_cgrid.py:100-107, 184-193; RISKS R-010). Stock Parcels' scheme, reported only (SC4): λ_M(t) = λ0 + (t·u0)/(M·cos(φ0·DEG2RAD)) (fac = 1, same order, φ and z as above): stock's CGrid_Velocity weights the face values by the edge lengths Δφ·deg2m and divides by jac = det·deg2m, the same length for a rectangular cell, then divides by deg2m·cos(y) with deg2m = 111120.0 m = M; it never reads e1, e2 or ra (P3-T1e F2). Each is its scheme's exact answer: every wet u face (levels 0-4) holds u0, v = 0 and w = 0 everywhere (flux_u = u0·e2u·e3u is the same along i, so continuity W is exactly 0), so every horizontal, vertical and temporal blend of equal values returns the same value up to one rounding of the blend, every RK4 stage velocity is the same at the particle's latitude (u0·fac in KELP's scheme, u0 in stock's) and every stage displacement is the same; only floating-point rounding remains (SC4 (2) reason). u is uniform in depth on purpose: with level-dependent u the answer would depend on the vertical interpolation weights at z0, which is not what this case checks (spherical metrics, the partial bottom cell as a location, counts vs stock). | F-A self-check (1): KELP's own run equals λ(t) (with fac) within SC4 (2)'s thresholds; F-A self-check (6): stock's float64 run equals λ_M(t) within the same thresholds (both checks named 2026-11-28, P3-T1f, reason D-078); else the oracle-keeper stops and reports (the scheme assumption is wrong) |
| SC6 | Non-finite values in comparisons (audit A4-2) | Every P3 / P3a comparison: (1) a compared position (x, y, z of a file row; lon, lat, z of the SoA, a fixture or a closed form) must be finite on both sides, except where a rule keeps a non-finite value on purpose (v1.35 R31: a user-written NaN / inf kept bit for bit; such points are compared by bit pattern and left out of statistics); a non-finite value elsewhere fails the test, whatever the codes, OUTSIDE particles included; (2) median, p95 and max are taken over all compared points, nothing is dropped (tests/contract/p0lib.py `stats` drops non-finite values and is not used for P3 gates without a prior all-finite assert), and the number of compared points is recorded and must equal the expected number (the ids with a row at T); (3) bitwise comparisons (abs 0, rel 0) compare floats by bit pattern (a `view` as unsigned integers), never by `==` or `np.isclose`, so NaN equals NaN iff the bits are equal. | a scratch copy of a fork result with NaN planted in one OUTSIDE particle's lon fails SC2 (3) and SC3 (4); the planted value is found by the finiteness assert, not hidden by the statistics |
| SC7 | v1.35 R31 tests (gate G3.2b) | (1) Function level, `kelp_rk4_step`: R31's 5-slot case; each non-finite kind (NaN, +inf, −inf) in each of lon, lat, z alone; one slot with all three NaN; every result as R31 states (codes (3, 1), positions unchanged bit for bit, elem −1, no exception; the finite slots bitwise equal to the call with the non-finite slots set to NOT_RELEASED). (2) Execute level: R31's user-kernel case through the KELP path with an output file (outputdt = dt): no exception; that id's row after step k + 1 has (3, 1), its x bit pattern equals the pclass-dtype cast of the SoA lon (the user's NaN widened, then cast back); a user kernel after the KELP kernel sees state 51 for it in step k + 1 and Success later; every other id bitwise equal (SoA and rows) to the same run without the write. | as stated |

### v1.41 Rows carried from the Phase 2 audit

Written 2026-11-22 (P3-T1b), approved 2026-11-22 (D-073). Reason: PHASE-P2.md "Issues carried
forward" items 2 and 4; P2-AUDIT A1-1, A2-1, A2-2, A2-4, A3-1, A4-3, A5-1 (orchestra/reports/P2-AUDIT.md:456-468);
OPEN-45 (a) and OPEN-46 (a). For each item: the rule it concerns, whether the merged code follows it (then only a test
is added), or whether the code must change toward an unchanged rule (integration-engineer, BUILD). No rule changes:
no OPEN item for a rule change was needed. v1.26 F3 gets one clarification (D-054), AU6.
AU1 amended 2026-11-28, P3-T1i (reason D-091: OPEN-48 decided by the human as (c1) + (c2); an approved contract
change, D-048). AU1's old wording "and no `parallel=True` (M5)" cited M5 for a stricter rule than M5 states (M5
forbids floating-point reductions and scans across threads and prescribes one thread per particle; it does not
forbid threads). AU1 now tests M5's rule with an allow-list (v1.45 PA1-PA4) and measures thread-count independence
(v1.45 TC1-TC4). The merged code is unchanged (the five functions stay verbatim KELP 1.1.0 copies); AU1 stays "test
only".

| # | Audit item | Rule (unchanged) | Code vs rule | Test (file, gate) and cell-level test idea |
|---|---|---|---|---|
| AU1 | A1-1: no test of K10's M2 probe and M1's fastmath scan (and, amended 2026-11-28, P3-T1i, reason D-091: of M5's rule on the `parallel=True` loops, OPEN-48 (c1) + (c2)) | v1.24 K10, v1.17 M1, M2, M5; v1.45 PA1-PA4, TC1-TC4 (added 2026-11-28, P3-T1i, reason D-091) | follows (the audit re-ran the probe: 0.0; the five `parallel=True` loops carry no floating-point value across prange iterations, OPEN-48); test only | kelpstep/test_g21a_math_mode.py (P3a G2.1a cpu_math_mode, thread_count): (1) AST scan of every module under src/parcels/gpu/step/, src/parcels/kelp/run/, src/parcels/kelp/io/ and every src/parcels module they import from those packages: every decorator or call of numba `njit`, `jit`, `vectorize`, `guvectorize`, `cfunc` (any import alias) has no `fastmath` keyword or the literal `fastmath=False`; `parallel=True` appears only as the literal keyword of a numba decorator placed directly on one of the five allow-listed functions of v1.45 PA1 (src/parcels/gpu/step/_cgrid.py `_loop_interp_nemo_cgrid`; src/parcels/gpu/step/_search.py `_gh_sample_stats`, `_node_xyz_fill`, `_grid_hash_nearest_batch`, `_loop_find_containing_elements`), and every other `parallel` keyword other than absent or literal False, at any other site, is reported (M5; v1.45 PA2); in each allow-listed function the scan reports (i) an accumulator across prange iterations: a name bound before the prange loop (parameters included) that the loop body updates by an augmented assignment (`+=`, `-=`, `*=`, `/=`, ...) or by `x = x op ...` / `x = ... op x`, and the same update of an element of an array bound before the loop whose index does not contain the prange loop variable; (ii) a NumPy reduction or scan call anywhere in the loop body (sum, prod, mean, cumsum, cumprod, dot, ...: the list of v1.45 PA3); (iii) an atomic call in the body (v1.45 PA3); no `math.fma` / `np.fma`; the scan's self-test: a scratch copy of one module with `fastmath=True` planted is reported; a scratch copy of one allow-listed function with a planted accumulator (`acc = 0.0` before the prange loop, `acc += ...` in its body) is reported; `parallel=True` planted on a numba function outside the allow-list is reported (v1.45 PA4); (2) the M2 probe `a * b + c` with a = 1 + 2^-30, b = 1 − 2^-30, c = −1.0, compiled with `numba.njit` using the keyword set the scan found on the step's decorators, and evaluated by NumPy, returns 0.0 (contracted: −2^-60); (3) thread-count check (OPEN-48 (c2), v1.45 TC1-TC4; tolerances P3a.G2.1a thread_count): P2.G2.1 per_step on F-P start_h000 (10,000 particles, one step of 1200 s, elem hints −1) run in two separate child processes, one at NUMBA_NUM_THREADS = 1 and one at Numba's default thread count (which must be ≥ 2), gives bitwise equal lon, lat, z, u, v, w (bit patterns, SC6 (3)), kelp_status, failure_reason and elem (scan text of (1) and item (3) amended 2026-11-28, P3-T1i, reason D-091; (1) was "..., and no `parallel=True` (M5); ... the scan's self-test: a scratch copy of one module with `fastmath=True` planted is reported"; (2) unchanged) |
| AU2 | A2-4: no test of K1, K2, K9 | v1.24 K1, K2, K9 | follows (audit probe); test only | kelpstep/test_g23a_kernel_plugin.py (P3a G2.3a kernel_plugin): K1 `parcels.kernels.AdvectionRK4_3D_KELP is parcels.kelp.run.interfaces.AdvectionRK4_3D_KELP`, a `types.FunctionType`, a direct call raises RuntimeError naming `ParticleSet.execute`; K2 [KELP] and [KELP, user] run one step, [user, KELP], [KELP, KELP], [KELP, AdvectionRK4_3D], [KELP, DiffusionUniformKh] raise ValueError (both names in the message where two kernels clash); K9 a monkeypatched `fieldset.UVW.__getitem__` (and `fieldset.UV.__getitem__`) that raises is never called during a KELP-path step; no `import kelp` / `from kelp` in src/parcels (PK3 static scan) |
| AU3 | A4-3 (1): code 51 never seen by a user kernel in a test | v1.24 K6, v1.12 S2, OPEN-12 (a) | follows; test only | output/test_g32b_edge_counts.py (G3.2b, v1.40 SC2 (4)) and the R31 case of SC7 (2) |
| AU4 | A4-3 (2): v1.26 F5 "each record built once" counter not implemented | v1.26 F5 (gated by OPEN-46 (a)) | the internal counter exists (`build_counts`); no accessor; BUILD adds `kelp_record_builds` | kelpstep/test_g21a_forcing_setup.py (P3a G2.1a record_builds): 10 particles of the G2.1 release set, continuity + residual, ten `execute` calls of one day each from t = 0 (no output): `kelp_record_builds(pset)` == {r: 1 for r in 0..10}; a 1-day run from t = 0: {0: 1, 1: 1}; a backward 1-day run from t = 864000 s: {9: 1, 10: 1} |
| AU5 | A5-1: D-064 (2) and (4) pin no test | v1.24 K5 (3) (time_dir ±1.0 only), K4 (non-finite point → −1) | follows (D-064 was written to the merged code); test only | kelpstep/test_g22a_step_pins.py (P3a G2.2a step_pins): `kelp_rk4_step` with time_dir 0.0, NaN, 2.0, −0.5 raises ValueError and every array is bitwise equal to its copy taken before; 1, −1 (ints) and 1.0, −1.0 accepted; `find_elements` returns −1 without raising for lon or lat NaN, +inf, −inf (and with all finite points of the same call unchanged) |
| AU6 | A2-1: FILE source compares the W file's record count only | v1.26 F3 "a W file whose time axis equals the fieldset's", with the clarification (D-054) written into F3: the W file's record times (time_counter decoded by its CF units and calendar, as xarray decodes the fieldset's) equal the fieldset's record times (`ds["time"]` values) element by element, same count | does not follow: `_check_w_file` (src/parcels/kelp/run/_run.py:685-696) must compare the decoded times (integration-engineer) | kelpstep/test_g21a_forcing_setup.py (P3a G2.1a w_file_time_axis): config FILE + residual with w_file = a scratch copy of the W10 grid_W whose time_counter values are shifted by +86400 s (still 11 records) → ValueError at K3 naming w_file and the first differing record, before any step and any output; the unedited W10 grid_W → one step runs |
| AU7 | A2-2: `read_tsw` refuses T / S markers at every (j, i) | v1.7 L3, v1.26 R6: T, S refused at k < nlev of an element cell (1 ≤ j < ny, 1 ≤ i < nx) only; W at every interface k < nlev | stricter than the rule: `read_tsw` (_run.py:462-467) must restrict the T / S refusal to element cells (integration-engineer) | conversion/test_g11b_tsw_frame.py (P3a G1.1b tsw_frame_and_messages): with a test-built ConvertedMesh of the derived mesh (`dataclasses.replace`) whose nlev is ≥ 1 at a frame cell (0, i) and a scratch votemper copy with the fill value at (k < nlev, 0, i): accepted, NaN there; the same marker at (k < nlev, 1, i): ValueError; a fill at interface k < nlev of (0, i) in a vovecrtz copy: ValueError (W has no element-cell restriction) |
| AU8 | A3-1: inf / non-fill > 1e30 raise without variable, record and (k, j, i) | v1.7 L3 ("raises ValueError naming variable, record and (k, j, i)") | does not follow on the T / S / W path (`decode_land` message only, _conversion.py:250-251): `read_tsw` must name them (integration-engineer) | conversion/test_g11b_tsw_frame.py: planted +inf and 1e31 (non-fill) at a land T point and at a wet T point of votemper, and at an interface of vovecrtz: ValueError whose message contains the variable name, the record and the (k, j, i) of the planted point |

### v1.42 Phase 3 interfaces (part B) and binding

Written 2026-11-22 (P3-T1b), approved 2026-11-22 (D-073); binding rules of v1.8 / v1.27 as in v1.36.

| File | Owner | Implementation module | Contents added by part B | Gate |
|---|---|---|---|---|
| src/parcels/kelp/io/interfaces.py (part A, v1.36) | integration-engineer | src/parcels/kelp/io/_io.py | 4 bound names (`_CONTRACT_NAMES` 11 → 15): `kelp_output_codes` (O3), `kelp_output_metadata` (O7), `parcels_fork_commit` (O8, CK9), `kelp_record_builds` (OPEN-46 (a)); constants, not bound: `OUTPUT_STATUS_COLUMN`, `OUTPUT_REASON_COLUMN`, `OUTPUT_FORMAT_VERSION`, `OUTPUT_STATUS_ATTRS`, `OUTPUT_REASON_ATTRS`, `OUTPUT_METADATA_KEYS` | G3.2a, P3a G2.1a, G3.3 (CK8, CK9) |

Front-end files edited in BUILD (not interfaces; integration-engineer): src/parcels/_core/particlefile.py (O2 (2),
O3, O7 (2), O9 (2); the stock path unchanged), src/parcels/_core/particleset.py (O6 setup order and outputdt check,
O12; v1.33 SL6 `add`), src/parcels/kelp/run/_run.py (v1.33, v1.35 R30, AU4, AU6, AU7), src/parcels/kelp/_conversion.py
only if AU8 needs it there. The binding (v1.27 rule 3) checks all 15 names as soon as `_io.py` exists, so the first
BUILD task that creates `_io.py` defines every name (a not-yet-built function may raise NotImplementedError from
`_io.py`; E5 then classes its tests "code", which is expected until the later task). Test accessors (pointer added in
v1.24 K7): `kelp_run_clock`, `kelp_release_queue` (part A) and `kelp_record_builds` (part B) are fork-internal
accessors the runloop, output and P3a kelpstep tests may use, next to `kelp_state` / `kelp_run_config`.

### v1.43 Phase 3 fixtures (oracle-keeper)

Written 2026-11-22 (P3-T1b), approved 2026-11-22 (D-073). Reason: v1.40 SC3, SC4, SC5, v1.39 O11
(the marker's item (9)). Produced with **unmodified** KELP and stock Parcels in the oracle env via
`orchestra/bin/run-oracle` (the F-A builder is plain numpy / xarray and may run in either env) by scripts in oracle/
(proposed: oracle/p3_kelp_multistep.py, oracle/p3_analytic_sphere.py, oracle/p3_analytic_stock.py,
oracle/p3_parcels_schema.py), every run under `orchestra/bin/lock.py machine --exclusive -- ...` (v1.37 MP5), listed
in the golden manifest. npz with `np.savez` (uncompressed). Every KELP run uses KELP's own W (continuity + residual,
v1.5 W8). Sizes: under 50 MB in total. PROVENANCE.json per directory as v1.28 (inputs with sha256, KELP / stock
versions and commits, the producing script's path, its sha256 and the repository commit, the exact functions called,
the self-check results, env versions, created_utc); the P3 tests check that the recorded script sha256 equals the
script at the test commit. The existing stock reference ~/data/golden/p0/parcels/short_1k_1d/parcels_traj.parquet is
used as is (no new run).
Amended 2026-11-28, P3-T1f: row F-A, the analytic_sphere entries of the tree below (reason D-078, OPEN-47 option (2));
row F-M self-checks (3), (4) and the kelp_multistep codes.npz entry (clarification (D-054), D-077); row F-O's pclass
name (clarification (D-054), D-076 (2)).

```
~/data/golden/p3/
  kelp_multistep/PROVENANCE.json
  kelp_multistep/release_set.txt   KELP inicloud with the optional 4th column: lon lat z release_offset_s; "#" header
                                   naming the rule; row order = particle_id
  kelp_multistep/release_set.npz   lon, lat, z (P,) f8; t_release (P,) f8 (s since record 0); day (P,) i8;
                                   group (P,) U9 ("edge_S", "edge_N", "edge_W", "coast", "bottom", "surface",
                                   "interior"); P = 2000
  kelp_multistep/kelp_config.yaml  oracle/golden_kelp.py's config with inicloud = release_set.txt, n_steps 720,
                                   output_freq 12
  kelp_multistep/kelp_traj.nc      KELP's output (60 records 4..240 h; lon, lat, z f8, status i4, failure_reason i1)
  kelp_multistep/codes.npz         t (61,) f8 = 0, 14400, ..., 864000; status (P, 61) i1, failure_reason (P, 61) i1
                                   (index 0: (4, 0) for every particle, SC1; 1..60 from kelp_traj.nc by time value);
                                   lon, lat, z (P, 61) f8 (index 0 = release values; at index >= 1 NaN where the
                                   status is 4, as KELP writes NOT_RELEASED rows; D-077, 2026-11-28, P3-T1f);
                                   counts (61, 5, 5) i8 (particles per time, status 0..4, reason 0..4); info (JSON str)
  analytic_sphere/PROVENANCE.json
  analytic_sphere/mesh_mask.nc     derived-mesh schema of section 4 (synthetic, below)
  analytic_sphere/analytic_1d_20131001_20131011_grid_{T,U,V,W}.nc   11 daily records (KELP's *_grid_T.nc token rule)
  analytic_sphere/release_set.txt  lon lat z (60 rows; row order = particle_id)
  analytic_sphere/closed_form.npz  t (61,) f8; lon, lat, z (60, 61) f8 (SC5 λ(t) with fac; gated); lon_m (60, 61) f8
                                   (SC5 λ_M(t), fac = 1; stock's scheme, reported); fac () f8; level (60,) i8
                                   (lon_m, fac added 2026-11-28, P3-T1f, reason D-078)
  analytic_sphere/stock_traj.parquet, stock_deletions.csv   stock Parcels run (oracle/p3_analytic_stock.py; float64
                                   pclass, so x, y, z are double; 2026-11-28, P3-T1f, reason D-078)
  analytic_sphere/kelp_traj.nc     KELP run (self-check only)
  parcels_schema/PROVENANCE.json
  parcels_schema/parcels_traj.parquet   stock run of oracle/p3_parcels_schema.py (F-O)
```

| # | Fixture | Rules (KELP / stock calls, design) | Self-checks (else the oracle-keeper stops and reports) |
|---|---|---|---|
| F-M | kelp_multistep (P3.G3.2b multistep_counts; v1.40 SC3) | KELP `run_tracking` with oracle/golden_kelp.py's config (Fdrift3D, rk4, nemo_cgrid, temporal_interp, dt 1200 s, output_freq 12, n_steps 720, stop, the derived mesh, the W10 crop; mesh setup by run_tracking itself) and the delayed-release inicloud (KELP `read_seeds_with_release`, release_step = round(offset / dt), tracking.py:3093-3100). Release design on the Peru crop, record of the release day d, float64, one `numpy.random.default_rng(20131101)` drawn in the order day, group, particle: per day d = 0..4 (offset 86400·d s) 400 particles: edge_S, edge_N, edge_W 40 each: wet KELP elements in the two element rows / columns next to that open edge (S: j ∈ {1, 2}; N: j ∈ {ny − 2, ny − 1}; W: i ∈ {1, 2}) at a depth drawn from {10, 100, 300} m among the element's wet levels, where KELP's normal velocity at the edge face of that level is outward (> 0 outward) in record d; an (edge, depth) without such an element is skipped and recorded in info["skipped"]; coast 100: wet elements with a dry-ring neighbour (v1.1 H5), z = 5 m; bottom 80: wet columns whose bottom cell is partial (e3t_0[nlev − 1] < e3t_1d[nlev − 1]) at z = H − 1 m (true floor, v1.5 W6); surface 60: wet elements at z = 0.5 m; interior 40: wet elements ≥ 24 cells from every edge and from land with H > 350 m, z = 300 m (control). Position inside a drawn element: element fractions (a, b) uniform in [0.05, 0.95]², corners and formula as F-E's S3 sweep (v1.28). Excluded everywhere: the rule-4 columns and their neighbours (F-E S5's exclusion set). | (1) ≥ 50 ALIVE → OUTSIDE transitions in total, on ≥ 3 different days, ≥ 1 in each of edge_S, edge_N, edge_W and coast (a group without one is reported, the conductor decides; no case is faked); the number of (3, 2) transitions is recorded, none is required (R-009); (2) at every time T: count of status 4 == the number of particles with t_release ≥ T; (3) lon, lat, z in kelp_traj.nc finite at every (particle, record) whose status is not 4 (KELP writes NaN lon, lat, z for NOT_RELEASED rows; clarification (D-054), D-077, written 2026-11-28, P3-T1f; was "no non-finite lon, lat, z in kelp_traj.nc"); (4) a second identical KELP run gives lon, lat, z, status, failure_reason bit-identical by bit pattern (SC6 (3)), NaN included (clarification (D-054), D-077, 2026-11-28, P3-T1f; was "bit-identical", coded as np.array_equal, which fails on equal NaN); (5) only the five pairs of v1.12 occur; (6) every interior particle stays (1, 0); info: per day and group the transition counts and the skipped (edge, depth) list |
| F-A | analytic_sphere (P3.G3.2b analytic_interior; v1.40 SC4, SC5; OPEN-44 (a); amended by D-078, OPEN-47 option (2), 2026-11-28, P3-T1f) | Synthetic NEMO mesh in the derived-mesh schema of section 4 (variables, dims, dtypes as tools/make_kelp_mesh.py writes them; mbathy_raw = mbathy; no rule-4 cells, empty R list): ny = 30, nx = 60, Δ = 1/12 degree, glamf[j, i] = −92.0 + i·Δ, gphif[j, i] = −14.5 + j·Δ, glamt = glamf − Δ/2, gphit = gphif − Δ/2 (T(j, i) is the centre of element (j, i), v1.1), all float64; scale factors on the sphere with NEMO's ra = 6371229 m: e1 = ra·cos(φ·DEG2RAD)·Δ·DEG2RAD, e2 = ra·Δ·DEG2RAD at each point's own latitude (t, u, v, f). Vertical layout (amended 2026-11-28, P3-T1f, reason D-078, OPEN-47 option (2); was K = 5 with mbathy = K, a layout NEMO never produces, which ended stock's depthw axis at 40 m so stock deleted the 12 z0 = 43 m ids with code 60 at t = 0, P3-T1e F4): K = 6 levels (dim z = 6), e3t_1d = 10 m per level, mbathy = 5 in every column (mbathy_raw = mbathy, bottom_level = 5), so level 5 is land everywhere, as NEMO's level jpk (section 4 "Deepest wet level"): tmask = 1 at k = 0..4 and 0 at k = 5 in every column; the section 4 schema has no umask / vmask variables, and the face levels min(mbathy, mbathy) = 5 make every U and V face at k = 5 land, i.e. umask = vmask = 0 there; e3t_ps = 6.0 m (level 4, the last wet level, is partial), so e3t_0 = (10, 10, 10, 10, 6, 10) (section 4: e3t_1d at every level except e3t_ps at mbathy − 1), e3u_0 = e3v_0 = e3t_0 (all columns equal), H = 46 m everywhere, hdept = 43 m, hdepw = 46 m, e3w_ps = 8 m (unchanged); gdept_1d = 5, 15, ..., 55 m, gdepw_1d = 0, 10, ..., 50 m, e3w_1d = e3t_1d (6 values each); hdept / hdepw / gdept / gdepw consistent with them. Forcing (float32, CF time_counter daily from 2013-10-01T12:00, 11 records, identical; depth axes deptht = 5..55 m and depthw = 0..50 m, 6 values each, float32): vozocrtx = u0 = float32(0.1) m/s at every face of levels 0-4 (frame faces included; uniform in depth, SC5) and "the fill value" at level 5, which is the real grid_U files' land encoding, float32 NaN (v1.7 L1); vovecrtz = 0 at interfaces 0-4 and at interface 5 the real grid_W files' land encoding, float32 9.96921e36 (= float32(NC_FILL_FLOAT), equal to the variable's `_FillValue` attribute, v1.7 L2; stock's xarray read masks it to NaN, then fillna(0.0)); vomecrty 0, votemper 15, vosaline 35 at every level (unchanged; finite raw values at a derived land level are allowed and masked, v1.7 L3). Release: 60 particles, φ0 = gphif[j0 − 1, 0] + 0.37·Δ for j0 ∈ {10, 15, 20}, λ0 = glamf[0, 9] + f·Δ for f ∈ {0.13, 0.41, 0.66, 0.89}, z0 = 5, 15, 25, 35, 43 m (mid-depths of the wet levels 0-4, SC5; none in the land level 5), in the order j0, f, k. Runs: stock Parcels as oracle/golden_parcels.py with the F-A paths (nemo_to_sgrid with glamf / gphif, fillna(0.0), from_sgrid_conventions, pclass `get_default_particle(np.float64)` imported from `parcels._core.particle` as in F-O (D-076 (2); float64 x, y, z; was the default Particle, changed 2026-11-28, P3-T1f, reason D-078), [AdvectionRK4_3D, DeleteOnError], dt 1200 s, 10 days, outputdt 14400 s); stock's depthw axis now reaches 50 m, so z0 = 43 m lies inside stock's last cell [40, 50] m (stock models no partial cell), and F-A does not exercise RISKS R-011; KELP as oracle/golden_kelp.py with the F-A mesh and files (continuity + residual). closed_form.npz by SC5: lon = λ(t) with fac, lon_m = λ_M(t), fac = (ra·DEG2RAD)/M, each in SC5's evaluation order (lon_m and fac added 2026-11-28, P3-T1f, reason D-078). | (1) KELP's run equals SC5's λ(t) with fac (closed_form.npz lon, lat, z) within SC4 (2)'s thresholds (h ≤ 1e-5 m, v ≤ 1e-6 m) at every output time ("with fac" added 2026-11-28, P3-T1f, reason D-078); (2) the stock run has 0 deletions and 60 rows at each of the 61 writes; (3) KELP loads the mesh without refusal (zps checks pass, as P0.G0.5 mesh_kelp_load), e3u_0, e3v_0 equal the NEMO min rule, and level 5 is land (tmask[5] == 0 in every column, KELP's level count is 5 at every element; added 2026-11-28, P3-T1f, reason D-078); (4) KELP's reader gives continuity W == 0.0 at every interface of record 0 (bitwise) and u == u0 at every wet face; (5) every particle stays ≥ 8 cells from every edge over the 10 days (closed form); (6) the stock run's float64 x, y, z equal λ_M(t) (closed_form.npz lon_m, lat, z) within h max ≤ 1e-5 m and v max ≤ 1e-6 m at each of the 61 writes, median, p95 and max of h and v recorded in info; test data under D-010 and the non-KELP check of SC5's M·cos φ part (audit A7-1); on failure the oracle-keeper stops and reports (added 2026-11-28, P3-T1f, reason D-078; replaces "stock positions vs the closed form reported in info") |
| F-O | parcels_schema (P3.G3.2a output_schema; v1.39 O11) | Stock run of oracle/p3_parcels_schema.py = oracle/golden_parcels.py with pclass = `get_default_particle(np.float64).add_variable(parcels.Variable("age", dtype=np.float32, initial=0, attrs={"long_name": "particle age", "units": "s"}))`, with `get_default_particle` imported as `from parcels._core.particle import get_default_particle` (not a top-level name in stock 6befcc70; the fork's one-token copy imports it the same way; clarification (D-054), D-076 (2), written 2026-11-28, P3-T1f; was `parcels.get_default_particle`), passed to ParticleSet and kernels [AdvectionRK4_3D, Age, DeleteOnError] (Age: `particles.age += particles.dt`), the first 100 particles of ~/data/golden/p0/parcels/short_1k_1d/release_set.txt, 1 day, outputdt 14400 s, mode "w". The test-engineer writes its one-token copy for the fork at the freeze (v1.29 D2 rule: only `AdvectionRK4_3D` → `AdvectionRK4_3D_KELP`). | (1) schema fields t, z, y, x (double), particle_id (int64), age (float) in this order, age's field metadata as given; (2) 7 row groups; (3) PROVENANCE names the stock commit 6befcc70 |

### v1.44 Test names, gate map, suites and BUILD split

Written 2026-11-22 (P3-T1b), approved 2026-11-22 (D-073); the marker's deferred items "test names /
prefixes for every v1.33, v1.34, v1.35 and v1.37 row and their gate", "gates.yaml `suites`" and "tolerances.yaml P3".
New suites (tests/contract/<suite>/, gates.yaml `suites`, both **heavy: true**, v1.37 MP1: they load the Peru mesh and
run `ParticleSet.execute`): **runloop** (G3.1, G3.3: slots, releases, step grid, checkpoint / restart) and **output**
(G3.2a, G3.2b: the file, status counts, R31). Expected ids: tests/contract/expected_ids/runloop.json and output.json
(test-engineer, at the freeze); the P3a files join kelpstep.json, conversion.json and harness.json. Test-file naming
as gates.yaml ("test_g<gate digits>[a|b]_<topic>.py"). All gpu false.

| Gate | Test file | Rows | Tolerance entry | Code under test (owner) | Inputs |
|---|---|---|---|---|---|
| G3.1 | runloop/test_g31_slot_states.py | SL1, SL3, SL4, SL11 | P3.G3.1 release_write | SoA functions, `free_retired`, K5 (0) order (integration) | synthetic SoA; short W10 executes |
| G3.1 | runloop/test_g31_releases.py | SL2, SL5, SL7 | P3.G3.1 release_write | release queue, `resolve_capacity`, capacity refusal (integration) | synthetic; W10 |
| G3.1 | runloop/test_g31_add_ids.py | SL6 (v1.14 I1, I2 before / after the first execute) | P3.G3.1 add_ids | `ParticleSet.add` on the KELP path (integration) | synthetic; W10 |
| G3.1 | runloop/test_g31_no_move.py | SL8, SL9 | P3.G3.1 slot_stability | the whole run path (integration) | W10, the SL8 scenario |
| G3.1 | runloop/test_g31_slot_independence.py | SL10 | P3.G3.1 slot_independence | run path, writer (integration) | W10, the SL8 scenario at capacity 350 and 700 |
| G3.1 | runloop/test_g31_user_codes.py | SL12 | P3.G3.1 user_codes | K5 (6)-(8) (integration) | W10, 10 steps |
| G3.1 | runloop/test_g31_step_grid.py | R30 | P3.G3.1 step_grid | `check_step_grid`, K3 (5a), O6 (1) (integration) | synthetic file_times; W10 |
| G3.2a | output/test_g32a_schema.py | O1, O2, O7, O8, O9, O11, O12 | P3.G3.2a output_schema | `ParticleFile` on the KELP path, `kelp_output_metadata`, `parcels_fork_commit` (integration) | p0 parcels short_1k_1d, p3 parcels_schema (F-O); G2.3 script copy and the F-O script copy |
| G3.2a | output/test_g32a_stock_reader.py | O10 | P3.G3.2a stock_reader | the file (integration); stock reader in the oracle env | a fork file written by the test |
| G3.2a | output/test_g32a_rows.py | O3, O4, O5, O6, O13 | P3.G3.2a output_rows | writer, `kelp_output_codes`, setup order (integration) | W10; F-E S2 start |
| G3.2b | output/test_g32b_edge_counts.py | SC1, SC2 (AU3) | P3.G3.2b edge_counts_execute | whole KELP path + writer (both) | p2/kelp_edge (F-E) |
| G3.2b | output/test_g32b_multistep_counts.py | SC1, SC3, SC6 | P3.G3.2b multistep_counts | whole KELP path + writer (both) | p3/kelp_multistep (F-M) |
| G3.2b | output/test_g32b_analytic.py | SC4, SC5, SC6 | P3.G3.2b analytic_interior | whole KELP path (both) | p3/analytic_sphere (F-A) |
| G3.2b | output/test_g32b_nonfinite.py | R31, SC7 | P3.G3.2b nonfinite_start | `kelp_rk4_step` (numerics); run path (integration) | synthetic; W10; F-E start states |
| G3.2c (kind R) | — (report orchestra/reports/P3-G3.2c-reported.md, conductor) | SC3 (4)-(5), SC4 reported items, MP4 peaks | P3.G3.2c reported (reporting precision only) | — | the G3.2b results records |
| G3.3 | runloop/test_g33_checkpoint_file.py | CK1-CK6, CK9, CK10 | P3.G3.3 checkpoint_roundtrip, checkpoint_refusals | `write_checkpoint`, `read_checkpoint` (integration) | W10, short runs |
| G3.3 | runloop/test_g33_resume.py | CK7, CK11 | P3.G3.3 checkpoint_refusals | `resume_from_checkpoint` (integration) | W10; scratch copies (mesh with one byte changed, other fieldset times) |
| G3.3 | runloop/test_g33_continuation.py | CK8, CK12 (scope), CK13 cases (i)-(iii), O13 | P3.G3.3 restart_continuation | the whole run path across processes (integration) | W10 10k release set; the SL8 scenario |
| G3.3 | runloop/test_g33_restart_keys.py | CK4, CK5, CK13 case (iv) | P3.G3.3 restart_keys | clock and ids across a restart (integration) | synthetic; W10 |
| P3a G0.1a | harness/test_g01a_evidence.py | v1.37 E1-E5 (E4 rows) | P3a.G0.1a evidence_rules | tests/check.py, tests/contract/conftest.py (test-engineer) | scratch suites, planted result records |
| P3a G0.6a | harness/test_g06a_heavy_lock.py | v1.37 MP1-MP4, MP6 (MP3 static check) | P3a.G0.6a heavy_lock | tests/check.py (test-engineer) | scratch suites, a scratch `suites` table |
| P3a G1.1b | conversion/test_g11b_tsw_frame.py | AU7, AU8 | P3a.G1.1b tsw_frame_and_messages | `read_tsw` (integration) | W10 grid_T / grid_W scratch copies; test-built mesh |
| P3a G2.1a | kelpstep/test_g21a_math_mode.py | AU1 (v1.45 PA1-PA4, TC1-TC4; added 2026-11-28, P3-T1i, reason D-091) | P3a.G2.1a cpu_math_mode, thread_count (thread_count added 2026-11-28, P3-T1i, reason D-091) | parcels.gpu.step, parcels.kelp.run, parcels.kelp.io (both); thread_count: `build_step_mesh`, `kelp_rk4_step` and the five allow-listed loops (numerics) | source files; thread_count: p2/kelp_step start_h000 (F-P), the peru W10 records of its payload (idx_vel, idx_vel_next) |
| P3a G2.1a | kelpstep/test_g21a_forcing_setup.py | AU4, AU6 | P3a.G2.1a record_builds, w_file_time_axis | record cache, `_check_w_file` (integration) | W10; scratch grid_W copy |
| P3a G2.2a | kelpstep/test_g22a_step_pins.py | AU5 | P3a.G2.2a step_pins | `kelp_rk4_step`, `find_elements` (numerics) | p2/kelp_step start_h000 |
| P3a G2.3a | kelpstep/test_g23a_kernel_plugin.py | AU2 | P3a.G2.3a kernel_plugin | front end (integration) | W10, 10 particles |

Rows without a test of their own: SL9 and CK12 (scope statements, read by the tests above); MP5 (brief rule, audited);
E6 (scope); O14 (amends I4; I4's idea is part of test_g32a_rows). The E5 tool (`check.py stub-failures`) is run at
the freeze of every P3 / P3a file (v1.37 E5); a freeze with any failure of class "other" is refused.

Phase 3 gate: `check.py gates P3` and `check.py gates P3a` both PASS (OPEN-45 (a)) and the G3.2c report is judged
by the conductor and the human (kind R; it holds the reported, not gated numbers so they are read before the
gate closes); P3a G0.1a and G0.6a are judged first, because every later gate decision relies on the evidence rules
and the heavy lock.

BUILD split (proposed; the conductor writes the briefs; every agent's heavy scratch run uses the exclusive machine
lock, v1.37 MP5):
- **P3-T2 test-engineer (first Phase 3 task; depends on the human's approval only)**: tests/check.py and
  tests/contract/conftest.py: v1.37 MP1-MP4, MP6 (heavy suites exclusive, `peak_rss_mb`, `heavy`), E1-E6 (A6-1, A6-3,
  A9-1: reject_reason on fresh runs, one run per suite per invocation, incomplete runs rejected, evidence file and
  exitstatus per row, `check.py stub-failures`); tests harness/test_g01a_evidence.py and test_g06a_heavy_lock.py;
  re-freeze ids and the tests manifest. Done when `check.py gates P3a` passes G0.1a and G0.6a. Parallel with P3-T3.
- **P3-T3 oracle-keeper (after approval; parallel with P3-T2)**: fixtures F-M, F-A, F-O of v1.43 with their
  scripts, self-checks and PROVENANCE; golden manifest. Conductor sanity check as D-043 (test data, D-010).
- **P3-T4 test-engineer (after P3-T2 and P3-T3)**: suites runloop and output (every file of the table), the P3a files
  in kelpstep and conversion, the F-O one-token script copy (tests/contract/output/scripts/p3_parcels_schema_kelp.py;
  G3.2a reuses tests/contract/kelpstep/scripts/golden_parcels_kelp.py), expected ids; `check.py stub-failures` per
  suite (classes stub / assert / code, none "other"); freeze.
- **P3-B1 numerics-engineer (after P3-T4; parallel with P3-B2a)**: src/parcels/gpu/step/_cpu.py (and the search
  module): v1.35 R31 (finiteness mask before the search, no exception, codes (3, 1)). Tests: output/test_g32b_nonfinite.py
  (function part), kelpstep/test_g22a_step_pins.py, test_g21a_math_mode.py (expected to pass on the merged code; a
  "code" failure there is this task's).
- **P3-B2a integration-engineer (after P3-T4; parallel with P3-B1)**: src/parcels/kelp/io/_io.py with all 15 names
  (checkpoint functions may raise NotImplementedError until P3-B2b); src/parcels/kelp/run/_run.py: K3 (5a) R30, K3 (8)
  SL5, K5 (0) release write / queue / lazy sweep (SL2-SL4, SL11), SL12, the record-build accessor (AU4), AU6, AU7;
  AU8 in the T/S/W reader path; front end: src/parcels/_core/particleset.py (SL6 `add`, O6, O12),
  src/parcels/_core/particlefile.py (O2 (2), O3, O7 (2), O9 (2); stock path unchanged). Tests: runloop G3.1 files,
  output G3.2a files, P3a G1.1b, G2.1a forcing_setup, G2.3a.
- **P3-B2b integration-engineer (after P3-B2a is merged)**: checkpoint and restart v1.34 CK1-CK13 in _io.py and the
  resumed-set path in _run.py / particleset.py. Tests: runloop G3.3 files.
- **P3-B3 integration-engineer (after P3-B1, P3-B2a, P3-B2b are merged; spawned only if these still fail, as D-065)**:
  end to end: output G3.2b files (edge_counts, multistep, analytic), runloop test_g33_continuation case (iii) (needs
  R31) and test_g31_slot_independence.
- Gates: the conductor runs `check.py gates P3a`, then `check.py gates P3` (each heavy suite once per invocation, E2).

Record of the part-A marker (written 2026-11-22 by P3-T1a, replaced by the rows above on 2026-11-22 by P3-T1b; kept so
the deferred list stays traceable). Part B continues the numbering at v1.38 and the OPEN numbering after OPEN-39, and
writes, per the brief orchestra/briefs/P3-T1a-architect-phase3-rows.md items (5)-(9):
- (5) output (G3.2a): format (Parquet vs the zarr wording of v1.14 I4, ORCHESTRA G3.2a / G5.3: OPEN item), columns and
  dtypes incl. kelp_status / failure_reason int8 and the parcels_fork_commit metadata (v1.18 PK4), which slot states
  and queued particles get rows at which times (v1.33 SL2, SL9: queued particles are in Parcels' data with t =
  t_release), row order, metadata (incl. the resolved W pair and mesh_source, v1.25 C6), "opens with stock Parcels
  tooling"; amend v1.14 I4. The output names go into src/parcels/kelp/io/interfaces.py (same file and tuple as
  v1.36) and must keep CK13 (4) well defined (B starts with the record at tc).
- (6) status counts (G3.2b): KELP edge cases (F-E or a new multi-step execute-level case, audit A4-1) incl. the
  R31 case and queued particles counted NOT_RELEASED (v1.33 SL2); the interior analytic case vs stock Parcels with
  tolerances from the interpolation scheme (R-006); NaN handling in comparisons (A4-2).
- (7) carried test rows A1-1, A2-4, A4-3, A2-1 / A2-2 / A3-1.
- (8) tolerances.yaml P3 (transcribe the proposals of v1.33 and v1.34; R30 / R31 entries; gate assignment of R30 (G3.1
  proposed) and R31 (G3.2b proposed)), gates.yaml P3 (G3.1, G3.2a, G3.2b, G3.3: kind, suites, test prefixes, gpu
  false) and a gates group for the v1.37 harness tests (proposed: P3a, G0.1a evidence rules E1-E5, G0.6a heavy lock
  MP1-MP3), new suite names with their `heavy` flags under gates.yaml `suites`, the gate map table and the BUILD
  split.
- (9) oracle fixtures (stock schema reference, KELP multi-step status counts, analytic-case runs) with build rules.

Deferred by part A to part B (list added 2026-11-22, P3-T1a resumed session, reason: the conductor's completeness
check of the marker):
- the output row set per output time (which of ACTIVE ALIVE / ACTIVE OUTSIDE / PENDING / queued / RETIRED particles
  get rows), because v1.33 SL7 ("not written at later output times"), SL10 ("output files equal row set by row
  set") and v1.34 CK13 (4) ("the row set per time as part B defines it") point to it; the rule must keep CK13 (4)
  true for a split at tc (B's first record at tc equals U's record at tc);
- test names / prefixes for every v1.33, v1.34, v1.35 and v1.37 row (SL1-SL12, CK1-CK13, R30, R31, MP1-MP4, E1-E5)
  and their gate (R30 proposed G3.1, R31 proposed G3.2b, MP / E rows proposed P3a G0.1a / G0.6a), incl. the static
  check of MP3 and the planted-record cases of E3;
- tolerances.yaml P3: the v1.33 entries slot_stability, release_write, slot_independence, add_ids, user_codes and
  the v1.34 entries restart_continuation, checkpoint_roundtrip, checkpoint_refusals, restart_keys, plus entries for
  R30 (step_grid, exact) and R31 (nonfinite_start, bitwise), each with abs, rel, horizon, metric and reason;
- gates.yaml `suites`: the flag (heavy true expected) of each new Phase 3 suite, and the note that MP1 lists every
  contract suite;
- v1.24 K7: a pointer that the Phase 3 accessors `kelp_run_clock` and `kelp_release_queue` (v1.36) are test
  accessors too, if any kelpstep test uses them (K7 says `kelp_state` / `kelp_run_config` are the only ones);
- DECISIONS: D-072 (pending) for part B; OPEN items after OPEN-39.
Not part B (left to later contract steps, stated so nobody assumes them): B6 auto-sizing and user variables in the
device SoA (Phase 4, v1.33 SL5, OPEN-35); a GPU restart case in G4.2 (Phase 4, v1.34 CK12); the "no pending output
transfer" condition of SL4 (Phase 5); RNG seed / realization_id in the checkpoint (diffusion contract step, CK8 (3)).

### v1.45 AU1 amendment: allow-listed parallel loops and the thread-count check

Written 2026-11-28 (P3-T1i architect), contract version v1.45, reason D-091 (the human decided OPEN-48 as options
(c1) + (c2); an approved contract change, D-048). Sources (read only; working tree at b3377a8e):
src/parcels/gpu/step/_cgrid.py:208-225 and src/parcels/gpu/step/_search.py:282-360, :590-615, :1619-1650, :1884-1902
(the five `@njit(parallel=True, cache=True)` functions, verbatim copies of KELP 1.1.0 e72e3b76 nemo_cgrid.py:217,
mesh.py:383, :712, :1862, :2266); src/parcels/gpu/step/_cpu.py:180-251 (`build_step_mesh` runs
`apply_grid_hash_cell_rule(mesh, "occupancy")`), :419 (`kelp_rk4_step`); DECISIONS OPEN-48 (facts, options) and
D-091; tests/contract/kelpstep/test_g21a_math_mode.py (P3-T4b version, read only). v1.17 M1-M8 are unchanged: M5's
text ("No parallel reduction or scan over floating-point values on the parity path ... one thread per particle for a
step. Atomics only on integers") is the rule v1.41 AU1 now tests on the CPU build; the GPU side of M5 stays with
Phase 4 (v1.17 M5 test idea, G4.2). PA1-PA4 are AU1 item (1), TC1-TC4 are AU1 item (3); tolerances.yaml P3a.G2.1a
cpu_math_mode and thread_count; gate P3a G2.1a; test file tests/contract/kelpstep/test_g21a_math_mode.py (one file,
already listed in gates.yaml P3a G2.1a; the test-engineer adds the tests and re-freezes, P3-T4c resume, D-091).

| # | Convention | Statement (types, units) | Cell-level test idea |
|---|---|---|---|
| PA1 | Allow-list of `parallel=True` (OPEN-48 (c1)) | Exactly five (file, function) pairs may carry `parallel=True`, keyed by the path relative to the repository root and the name of the `def`: (1) src/parcels/gpu/step/_cgrid.py `_loop_interp_nemo_cgrid` (prange over the particles of an RK4 stage; parity path, every stage of `kelp_rk4_step`); (2) src/parcels/gpu/step/_search.py `_gh_sample_stats` (prange over sampled element centres; setup, the grid-hash cell choice of `build_step_mesh`); (3) _search.py `_node_xyz_fill` (prange over mesh nodes; setup, `build_grid_hash`); (4) _search.py `_grid_hash_nearest_batch` (prange over query points; parity path, nearest node at the start, every stage and the end point); (5) _search.py `_loop_find_containing_elements` (prange over query points; parity path, containing element). A sixth site needs a contract amendment (D-048) before it is merged. A listed name that no longer exists as a `def` in its file is reported (the list is stale and needs a contract line). A listed function without `parallel=True` is not reported (serial evaluation always satisfies M5) but the scan records which listed functions carry it (record_property); D-091's rule that P3-B1 neither adds nor removes `parallel=True` is a brief rule, audited. Units: none (source text). | on the merged code the scan reports nothing and records 5 of 5 listed functions with `parallel=True`; a scratch copy of _search.py with `_node_xyz_fill` renamed, scanned under the original path, reports the stale name |
| PA2 | Where `parallel` may appear (scope as AU1 (1)) | In every scanned module (the three packages and the src/parcels modules they import, AU1 (1)): a `parallel` keyword on a numba `njit` / `jit` / `vectorize` / `guvectorize` / `cfunc` call (any import alias) is accepted iff it is absent, the literal `False`, or the literal `True` on a decorator placed directly on the `def` of a PA1 function. Reported: `parallel=True` on any other function; `parallel=True` in a call form (`njit(parallel=True)(f)`), whose target the scan does not resolve; `parallel=` any non-literal value or an options dict; `**kwargs` on a numba compiler call (it hides fastmath / parallel, as before). The allow-list match uses the module's path relative to the repository root as passed to the scan, so a scratch copy is scanned under the path of the module it copies. | `parallel=True` planted on `_node_xyz_selfcheck` (an unlisted `@njit` function of _search.py) in a scratch copy: reported; `njit(parallel=True)(f)` in a scratch module: reported; `parallel=False` and a bare `@njit`: accepted |
| PA3 | Body scan of a PA1 function (M5) | A prange loop is a `for` statement whose iterator is a call of numba `prange` (any alias: `prange`, `numba.prange`, `nb.prange`). For each prange loop of a PA1 function, with v = the loop variable and B = the names bound in the function before the loop statement (parameters, assignments, for targets, with-as names), the scan reports, anywhere in the loop body (nested blocks included): (i) accumulator across iterations: an augmented assignment (`+=`, `-=`, `*=`, `/=`, `//=`, `%=`, `**=`, bitwise ops) whose target is a name in B, or an assignment `x = e` with x in B and e a binary operation with the name x as its direct left or right operand (`x = x op y`, `x = y op x`); and an assignment of either shape to an element `a[idx]` of an array a in B whose index expression contains no name v (one element updated by several iterations). A name first bound inside the body is a per-iteration local, not an accumulator (e.g. `di = cin - ci` then `di = nx - di` in the merged `_gh_sample_stats`). (ii) reduction or scan call: a call whose callee's last dotted part is one of sum, nansum, prod, nanprod, mean, nanmean, average, std, nanstd, var, nanvar, median, nanmedian, percentile, nanpercentile, quantile, nanquantile, cumsum, nancumsum, cumprod, nancumprod, dot, vdot, inner, matmul, einsum, tensordot, trace, norm, amin, amax, nanmin, nanmax, argmin, argmax, ptp, as `np.f(...)`, `numpy.f(...)` or a method `x.f(...)`; also `np.min` / `np.max` and the methods `.min()` / `.max()`; the builtins `sum`, `min`, `max` called with one argument (an iterable; `min(a, b)` with two scalars is not a reduction); and the `@` operator. min / max / argmin / argmax are reported although they round nothing: their NaN and signed-zero results can depend on the combining order, and Numba turns them into parallel reductions. (iii) atomic: a call whose dotted callee has a part named `atomic` or starting with `atomic_` (e.g. `numba.cuda.atomic.add`). The scan cannot see dtypes, so every atomic in a PA1 body is reported (stricter than M5, which allows integer atomics; the five bodies have none). Limits (OPEN-48 (b)): calls to other functions are not followed; they compile serially unless they are themselves `parallel=True`, and then PA2 reports them (unlisted) or PA3 scans them (listed); a reduction reached through a runtime alias is not recognised; TC1-TC4 measure what the scan reads. | the merged five: no report; in a scratch copy of `_node_xyz_fill` (scanned under its original path), `acc = 0.0` before the prange loop and `acc += out[n, 0]` in its body: reported (i); `out[0, 0] += 1.0` in its body: reported (i); `s = np.sum(out[n])` in its body: reported (ii); `t = 0.0` and `t = t + 1.0` both inside the body: not reported |
| PA4 | Self-test of the scan | On scratch copies only (tmp_path; src is never edited): (a) `fastmath=True` planted in a copy of one module: reported (unchanged); (b) the accumulator of the PA3 test idea planted in a copy of one PA1 function: reported, while the unplanted copy reports nothing; (c) `parallel=True` planted on a numba function outside the allow-list: reported; (d) an `fma` call planted: reported (unchanged). All four are required; the alias cases of the P3-T4b test stay. | as stated |
| TC1 | Thread-count check: subset and inputs (OPEN-48 (c2)) | P2.G2.1 per_step mechanics (tolerances.yaml P2.G2.1 per_step note; v1.28 F-P) on one starting state: ~/data/golden/p2/kelp_step/start_h000.npz (t = 0 s; P = 10,000 particles, the golden release set, all ALIVE / NONE; the main, edge_surface and edge_bottom sets are all in it); its payload idx_vel, idx_vel_next, dt_to_next; RecordVelocity of those W10 records from the Phase 1 interfaces with `w_at_seam(CONTINUITY, RESIDUAL)` (v1.5 W8); dt = 1200.0 s, time_dir = 1.0; lon, lat (degrees), z (m, positive down) float64, kelp_status and failure_reason int8, elem int32 = −1 for every slot (the v1.13 ST7 variant of per_step, so every particle runs the start nearest-node and containing-element searches). Each child builds the step mesh itself (`convert_mesh`, `build_step_mesh`), so the setup sites `_gh_sample_stats` and `_node_xyz_fill` run at that child's thread count; their results (the grid-hash cell, the node xyz table) feed the searches of sites (4) and (5). Why one state: it runs all five PA1 loops, three of them over 10,000 particles, which is enough work for Numba to split across the default pool; the other starting states run the same code shapes; the cost is two mesh builds and two steps. (The brief's "F-S fixture" is F-P: F-S is the static mesh fixture, F-P the per-step start states; noted 2026-11-28, P3-T1i.) | as stated |
| TC2 | Thread-count check: processes | Two child processes of the test's interpreter (`sys.executable`), started from the test one after the other, never concurrently (kelpstep is heavy, v1.37 MP1, and its run already holds the exclusive machine lock, MP2: peak memory is the parent plus one child); no child starts check.py (MP3). Child A: the test's environment with NUMBA_NUM_THREADS = "1". Child B: the same environment with NUMBA_NUM_THREADS removed (Numba's default, the number of CPUs; 6 on the G0.3 machine). In both, NUMBA_DISABLE_JIT is removed if present; every other variable (NUMBA_THREADING_LAYER, NUMBA_CACHE_DIR, ...) is the same in both. The variable is set in the child's environment before Python starts; `numba.set_num_threads` inside one process does not meet D-091 ("separate processes"). Numba's on-disk cache (cache=True) holds compiled code, not results, and is the same for any thread count. Each child writes one npz to tmp_path: lon, lat, z, kelp_status, failure_reason, elem after the step (updated in place) and u, v, w (returned, m/s), plus `numba.config.NUMBA_NUM_THREADS`, `numba.get_num_threads()` and `numba.threading_layer()` read after the step. A child that exits non-zero fails the test with its stderr. | child A records 1 thread, child B at least 2 (TC3 (1)) |
| TC3 | Thread-count check: gated comparison | (1) child A's `get_num_threads()` == 1 and child B's ≥ 2, else the test fails (it would compare a run with itself); (2) every array of TC2 has the same dtype and shape in A and B and is bitwise equal: float64 by bit pattern viewed as unsigned integers (SC6 (3)), integers by value; (3) every compared position (lon, lat, z) is finite in both (SC6 (1); the F-P KELP outputs have no NaN, F-P self-check (3)). Reported, not gated (user_properties): both thread counts, the threading layer, the number of ALIVE slots before and after the step, each child's wall time. Not compared here: equality with F-P out_* (P2.G2.1 per_step gates it at the default thread count; with TC3 it then holds at one thread as well). Tolerance: tolerances.yaml P3a.G2.1a thread_count (abs 0, rel 0, metric exact, horizon one step). | a scratch copy of child B's npz with one lon changed by one ulp fails (2); with one elem changed fails (2) |
| TC4 | Thread-count check: meaning and limits | TC3 passing shows that for this input the result does not depend on the thread count, which is what M5's "no parallel reduction or scan over floating-point values" ensures. It is a measurement on one input, not a proof; PA1-PA3 read the code shape for every input; together they close OPEN-48's "read, not measured". A difference is a determinism defect (a value crossing iterations, a race), not rounding, so no tolerance applies. | — |
