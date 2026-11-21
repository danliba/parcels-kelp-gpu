# P1-T1a Contract v1 part A (Phase 1) — architect (opus, high), main checkout   [D-026]
Replaces P1-T1 (hit maxTurns 40 while reading; nothing written). Part B (P1-T1b) follows and reads your output.

TURN PLAN (hard; you have 40 turns): turns 1-14 read ONLY the files listed below (excerpts as given; do not explore
further). By turn 16 write the skeletons (MERGE_SPEC "Contract v1" part with every subsection heading and "draft" marks;
tolerances.yaml and gates.yaml P1 keys; interfaces.py files with signatures). Then fill one subsection per edit. Leave
the last 3 turns for your report. If anything remains, stop at a consistent state and list it.

Goal: the contract Phase 1 needs (conversion layer and W). Write:
(a) MERGE_SPEC.md new part "Contract v1 (Phase 1 rows)": subsections for these ORCHESTRA.md section 6 rows only:
    1 horizontal grid (exact index mapping Parcels SGRID f-point nodes/padding <-> KELP layout: pad_cols, pad_row, c0, ni,
      open raster edges, dry ring; element (j,i) = T cell with F corners SW=F(j-1,i-1) .. NE=F(j,i));
    2 velocity location (u east face, v north face of T(j,i) vs SGRID face offsets; mapping table);
    3 vertical (s = k + zeta, metres positive down, which side owns s);
    4 velocity units at the kernel boundary (m/s vs degrees/s);
    5 W (w_source: file | continuity; w_surface: options incl. the Fix_W surface fix; defaults; sign. KELP continuity W is
      positive down on K+1 interfaces, w[K] = 0 at the floor, surface value = residual; GLORYS file W is positive up;
      stock Parcels flips W in convert.py:321. The G1.3 choice is the human's after the report: give the options);
    6 partial cells (fork uses e3t_0/e3u_0/e3v_0 of the derived mesh; state whether a fork-side adapter in src/ exists or
      the fork reads the ~/data/derived mesh file, D-003; R-001 common mode);
    plus "Land decoding" (I1-1: fill 9.97e36 in T/S/W, NaN in U/V; how the conversion decodes each) and the I1-3 text fix
    ("1897" -> 1882 at MERGE_SPEC:155 and tolerances.yaml:311, :339; text only).
(b) tolerances.yaml P1: G1.1 (face fluxes and cell volumes vs KELP's reader, exact on sampled cells; which MERGE_SPEC
    section 8 subsets incl. halo, padding, coast, partial bottom); G1.2 (or "already gated by G0.5/G0.5b" with reasons);
    G1.4 (W = 0 at surface and floor; correction linear in depth; reproduces Fix_W.ipynb to float32 rounding: give the
    number and metric; state which W the fix applies to: Fix_W applies it to GLORYS file W — if applying it to continuity
    W is a real alternative, make it OPEN); G1.3 and G1.5 report contents (G1.5: Mercator regularity yes/no + max
    deviation, metric defined). Plan item 5 (ORCHESTRA.md section 6): one day for G1.4 now, one month before Phase 5 —
    propose as a DECISIONS entry.
(c) gates.yaml P1: G1.1-G1.5, kind, suites (propose names, e.g. conversion, wfield), test-file prefixes per the header's
    naming rule, gpu false. check.py (P1-T0) freezes expected node ids per suite in tests/contract/expected_ids/<suite>.json
    and filters them by the `tests` prefixes; a gate's prefixes must therefore name files, as in P0.
(d) Interface stubs, Phase 1 only: src/parcels/kelp/interfaces.py (or a path you justify) for the conversion layer
    (integration-engineer: FieldSet/SGRID or derived files -> KELP-layout face fluxes, cell volumes, layout) and
    src/parcels/gpu/interfaces.py for continuity W + surface fix (numerics-engineer; input = oracle KELP-reader fixture
    arrays; define that fixture format). Typed signatures, shapes, dtypes, units, docstrings, `raise NotImplementedError`.
(e) Phase 1 fixture list for the oracle-keeper (~/data/golden/p1/...): KELP-reader arrays on the sampled cells (u, v face
    fluxes, volumes, continuity W) and the Fix_W.ipynb surface-fix output for one day; format, variables, path.
New DECISIONS.md entries from D-027 on, each "Approved by: pending (human)". Contract questions you cannot settle from
the sources: OPEN-n items with a recommended option; never decide them silently. Change-log line in every file you edit.

Files to read (only these):
1. orchestra/briefs/_common.md (E = KELP site-packages path)
2. ORCHESTRA.md lines 160-228 (section 6, Phase 1 gates)
3. orchestra/contracts/MERGE_SPEC.md (all, 230 lines); gates.yaml lines 1-40 (header); tolerances.yaml lines 1-70
4. E/kelp/readers/nemo/_layout.py lines 31-110 and 168-232
5. E/kelp/readers/nemo/_mesh.py lines 16-140 and 200-258
6. E/kelp/readers/nemo/_vertical.py lines 74-160 (thickness :91, w_from_continuity :118)
7. E/kelp/readers/nemo/reader.py lines 700-760 (_read_nemo_cgrid_3d)
8. E/kelp/numerics/nemo_cgrid.py lines 1-60 (s coordinate) and 170-216 (flux orientation)
9. src/parcels/convert.py lines 296-420 (_flip_w_to_positive_down :321, nemo_to_sgrid :328)
10. src/parcels/_sgrid/core.py lines 36-80 and 360-420 (Padding, FaceNodePadding)
11. src/parcels/interpolators/_xinterpolators.py lines 194-260 (CGrid_Velocity)
12. tests/contract/kelp_dump.py (all); tests/contract/p0lib.py lines 270-370 (sample_points, decode_fill)
13. Fix_W surface fix (from the conductor's read of /home/danliba/data/raw/Fix_W.ipynb; do not open the notebook unless
    a formula below is insufficient): cell 10 deta_dt = vovecrtz.isel(depthw=0); cell 12 W_merc = vovecrtz.fillna(0);
    cell 13 W_eta = (z + H)/H * deta_dt (z up, negative below surface; H = H_bottom = e3t_full.sum over z, positive);
    cell 14 W_fixed = W_merc - W_eta; cells 18-19 cast to float32, write W_YYYY-MMfc.nc. Mesh side: oracle/fixw_mesh.py.
Files you may write: orchestra/contracts/{MERGE_SPEC.md,tolerances.yaml,gates.yaml}; src/parcels/kelp/interfaces.py,
src/parcels/gpu/interfaces.py (new; no __init__.py: the guard allows you interfaces.py only, and the directories import
as namespace subpackages; engineers add __init__.py in BUILD); orchestra/DECISIONS.md (new entries).
Tests that must pass: none (no Bash); keep YAML valid. Attempt budget: one session.
Dependencies: P1-T0 committed (81897762). Out of scope (part B): status codes, storage, identity, RNG, time, package
identity, memory budget, GPU math mode, plan items 3, 4, 6, G2.1 metrics. Do not change Phase 0 gates/tolerances except
the I1-3 text.
Report path: final message -> orchestra/reports/P1-T1a-architect.md (conductor saves): OPEN items first (each with a
recommendation), then files/sections changed, proposed decisions, fixture list, inputs for the test-engineer and
oracle-keeper briefs, and anything left for part B.
