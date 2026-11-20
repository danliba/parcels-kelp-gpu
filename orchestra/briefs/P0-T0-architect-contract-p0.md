# P0-T0 Minimal Phase 0 contract — architect (opus, high)   [D-001 approved 2026-11-20]
Goal: Phase 0 has no contract step, but `check.py gates P0` reads orchestra/contracts/gates.yaml and G0.5/G0.5b need
tolerances. Write only what Phase 0 needs: (a) gates.yaml section P0 (G0.1–G0.7, suites, test-id prefixes, kind P/R; G0.3 = CPU baselines of stock Parcels 1 core and KELP all cores
only, per D-004 — OceanTracker removed; fork builds are benchmarked at G4.6 and at the end);
(b) tolerances.yaml entries for G0.5 (crop vs KELP reader on sampled cells) and G0.5b (adapter vs Fix_W e3t_full,
H_bottom), and the G0.1 timing limit; (c) MERGE_SPEC.md section "Derived mesh for KELP (Phase 0)": the schema of the
adapter output file (variable names, dims, dtypes, 0/1-based indices, how e3u_0/e3v_0/tmask/bottom_level derive from
mbathy + e3t_ps + e3t_0) and the crop bounds rule for the Peru box (margin, halo, face rows/columns kept); the time windows of D-002
(10 real days = records 0-10, 2013-10-01..10-11 12:00, for golden/tests/case 1; full month for case 2 and Phase 5; looped day only for
frozen-field tests) and the definition of the small G0.1 test piece.
Files to read: orchestra/briefs/_common.md; orchestra/DECISIONS.md (D-002, D-004); ORCHESTRA.md sections 6, 7 (Phase 0), 9; tests/check.py (gates.yaml format);
E/kelp/readers/nemo/reader.py:313-520; E/kelp/readers/nemo/_vertical.py:13-118; E/kelp/readers/nemo/_mesh.py:16-230;
E/kelp/readers/nemo/_layout.py:200-430; ~/data/raw/Fix_W.ipynb (frozen copy, sha256 in ~/data/raw/README.md) (cells 4-6).
Files you may write: orchestra/contracts/{gates.yaml,tolerances.yaml,MERGE_SPEC.md}; orchestra/DECISIONS.md (append).
Contract sections: new; all marked "contract v0 (Phase 0)"; full contract v1 is Phase 1.
Tests that must pass: none (no Bash). `check.py gates P0` must parse your gates.yaml.
Attempt budget: n/a; maxTurns 40.  Dependencies: none.
Out of scope: anything for Phases 1+ (units, W, status codes, GPU math mode).
Report path: orchestra/reports/P0-T0-architect.md. Human approval checkpoint follows.
