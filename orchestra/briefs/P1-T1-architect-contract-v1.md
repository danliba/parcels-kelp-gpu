# P1-T1 Contract v1 — architect (opus, high), main checkout
Goal: extend contract v0 to contract v1 for Phase 1 (conversion layer and W) and fix the seam conventions that Phases 2-3
build on. Write:
(a) MERGE_SPEC.md: a "Contract v1" part with the ORCHESTRA.md section 6 table filled in, one subsection per row: horizontal
    grid (exact index mapping Parcels SGRID f-point nodes/padding <-> KELP layout incl. pad_cols/pad_row/c0, halo, open
    raster edges, dry ring), velocity location, vertical (`s = k + zeta`, metres positive down, who owns s at the seam),
    velocity units at the kernel boundary, W (`w_source` options file/continuity, `w_surface` options, defaults, sign;
    the G1.3 choice itself is the human's after the report), partial cells (fork-side use of e3t_0/e3u_0/e3v_0 from the
    derived mesh; say whether a fork-side adapter in src/ exists or the fork reads ~/data/derived mesh, D-003), status
    codes (one table StatusCode <-> ParticleStatus/FailureReason, incl. the exact-grid-edge case of R-007), particle
    storage (device SoA layout, slot states, dtypes), particle identity (stable id, RNG keyed on id), RNG (KELP's keyed
    SplitMix64, unchanged), time (clock owner; float seconds <-> record index + fraction; how a golden without a t = 0
    record is matched, I6-1), package identity, memory budget (2.0 M peak + margin). GPU math mode may be stated as
    "decided before Phase 4 tests are frozen" with the options listed, if you judge it premature; say so explicitly.
    Land decoding (I1-1): fill 9.97e36 in T/S/W, NaN in U/V; state how the conversion decodes each.
    Text fix I1-3: "1897" -> 1882 mbathy = 49 columns in MERGE_SPEC section 4 and the two tolerances.yaml notes (the
    conductor measured 1882 on the final crop; P0 report "Numbers"). Text only.
(b) Plan inconsistencies 3, 4, 5, 6 (ORCHESTRA.md section 6): one proposed resolution each, recorded as a DECISIONS.md
    entry with "Approved by: pending (human)". Item 6 becomes concrete G2.1 metrics (median, p95, max per horizon, main
    set) in tolerances.yaml, incl. the edge-case sets of D-020/D-021 (edge_surface, edge_bottom: report-only or gated
    with what metric; P0 numbers KELP vs stock Parcels day 10: edge_bottom 2.1 km median / 12.6 km p95 are a different
    W, not the fork vs KELP). Item 5: one day now for G1.4, one month before Phase 5.
(c) tolerances.yaml P1: G1.1 (exact on sampled cells: which subsets of MERGE_SPEC section 8 incl. halo, padding, coast,
    partial bottom), G1.2 (or "already gated by G0.5/G0.5b", with reasons), G1.4 (surface fix: W = 0 at surface and floor,
    linear correction in depth, reproduces Fix_W.ipynb cells 9-14 output to float32 rounding: give the number), G1.3 and
    G1.5 report contents (G1.5 Mercator regularity: yes/no + max deviation, metric defined). State for G1.4 which W the
    fix applies to (GLORYS file W as in Fix_W, or continuity W) — if this is a genuine choice, make it an OPEN item.
(d) gates.yaml P1: G1.1-G1.5 with kind, suite names (propose; e.g. `conversion`, `wfield`), test-file prefixes per the
    naming rule in the gates.yaml header, gpu false. Check tests/check.py (after P1-T0) for how expected test ids are
    frozen per gate and keep gates.yaml consistent with it.
(e) Interface stubs `src/**/interfaces.py` for the Phase 1 code only: the conversion layer (integration-engineer:
    Parcels FieldSet/SGRID -> KELP-layout face fluxes, cell volumes, layout) and the W computation + surface fix
    (numerics-engineer, under src/parcels/gpu/; the W task starts from oracle KELP-reader fixtures, so give the fixture
    format it consumes). Typed signatures, dtypes, shapes, units, docstrings; bodies `raise NotImplementedError`. Tests
    must be writable against them alone.
(f) Fixtures the oracle-keeper must produce for Phase 1 (list with format and path under ~/data/golden/p1/): KELP-reader
    arrays on the sampled cells (face fluxes, volumes, continuity W) and the Fix_W.ipynb surface-fix output for one day.
Anything you cannot decide from the sources is an OPEN-n item at the top of your report with a recommended option; do not
decide contract questions silently. Every change marked with date and reason in each file's change log.

Files to read: orchestra/briefs/_common.md (E = KELP site-packages); ORCHESTRA.md sections 6, 7 (Phases 1-3); orchestra/
DECISIONS.md (D-002..D-025); orchestra/RISKS.md (R-001, R-006, R-007); orchestra/reports/PHASE-P0.md ("Issues carried
forward"); orchestra/reports/P0-AUDIT.md (I1-1, I1-3, I6-1 only); orchestra/contracts/* (all); tests/check.py (gates
mechanics; read after P1-T0).
KELP (E/kelp/): readers/nemo/reader.py:312-760 (NemoReader, _read_nemo_cgrid_3d :720, open_dataset W refusal :527);
readers/nemo/_layout.py:31-295; readers/nemo/_mesh.py:16-258; readers/nemo/_vertical.py:13-140 (w_from_continuity :118);
numerics/nemo_cgrid.py:1-60 (s coordinate docstring), :77-216, :371-495 (nemo_cgrid3d_step); core/particles.py:18-200,
:384-420; numerics/diffusion.py:150-260 (RNG); tracking.py:2661-2720, :2907; core/io.py:50-80, :180-300.
Parcels fork (src/parcels/): convert.py:39-60, :191-330 (_flip_w_to_positive_down :321, nemo_to_sgrid :328), :718;
_sgrid/core.py:36-80, :207, :360, :475; _core/fieldset.py:38, :310; _core/xgrid.py:113-140, :340-400, :578;
_core/index_search.py:103-180; interpolators/_xinterpolators.py:194-340; _core/statuscodes.py; _core/particle.py:123-200;
_core/particleset.py:31-230, :343; kernels/_advection.py:25-80; _core/kernel.py:40, :179; _core/utils/time.py.
Fixtures/oracle: tests/contract/kelp_dump.py, tests/contract/p0lib.py (:279 sample_points, :360 decode_fill),
oracle/fixw_mesh.py, oracle/golden_kelp.py; /home/danliba/data/raw/Fix_W.ipynb cells 9-14 (surface fix).
Files you may write: orchestra/contracts/{MERGE_SPEC.md,tolerances.yaml,gates.yaml}, src/**/interfaces.py (new),
orchestra/DECISIONS.md (new entries D-026.., approval pending), your report is your final message.
Contract sections: all of ORCHESTRA.md section 6; section 7 Phase 1 gates; Phase 2 G2.1/G2.2 tolerances only as far as
items 6 and R-007 need.
Tests that must pass: none (no Bash). Keep YAML valid and the gates.yaml format readable by tests/check.py.
Attempt budget: one pass; on human feedback a revision round (r2).
Dependencies: P1-T0 committed (check.py evidence rules, re-frozen tests manifest).
Out of scope: Phase 4 kernel details beyond the math-mode options; Phase 3+ storage tolerances (R-006: note only);
writing tests, golden or code bodies; any change to Phase 0 gates or tolerances except the I1-3 text fix.
Report path: final message -> orchestra/reports/P1-T1-architect.md (conductor saves): OPEN items first, then files and
sections changed, decisions proposed, fixtures list, and the brief inputs the test-engineer and oracle-keeper need.
