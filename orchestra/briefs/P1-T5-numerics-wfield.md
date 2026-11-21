# P1-T5 Continuity W and surface fix (G1.4) — numerics-engineer (sonnet, high), worktree
Goal: implement the Phase 1 W side of contract v1 (MERGE_SPEC v1.3, v1.5, v1.8, v1.9) as CPU NumPy references so that
suite `wfield` passes 29/29. Implementation module: src/parcels/gpu/_wfield.py (parcels.gpu._wfield) (MERGE_SPEC v1.8, P1-T1e); it provides every name that
src/parcels/gpu/interfaces.py binds (stub signatures/docstrings are the contract). Add src/parcels/gpu/__init__.py
(empty, or importing only .interfaces; never the implementation module, never `kelp`). The implementation must not import parcels.gpu.interfaces; define all 12 contract names with exactly the stub signatures (WSource/WSurface identical members and values; KelpReaderFixture frozen, same fields), or the v1.8 binding raises ImportError. No T/W wet-point refusal in Phase 1 (v1.7 L3).
Rules you must follow exactly: w_from_continuity in KELP's operation order, sum first then one division by area
(bit-exact vs fixture w_cont); w = 0 at k >= nlev (true floor, partial cell: column_depth = zw[nlev-1] + e3b,
interface_depth d[nlev] == H); surface_fix linear in d, exact 0 at surface and floor, ValueError per D-044; w_at_seam for
all four WSource x WSurface (file W: decode, negate, w[50] = 0, mask k >= nlev); Fix_W reproduction AS WRITTEN (D-045):
fixw_depthw_ps (cells 4-5), fixw_h_bottom (sequential sum), fixw_reproduce (cells 7, 10, 12-14, 18; NaN below floor and on
land as the notebook); KelpReaderFixture / load_kelp_reader_fixture per v1.9 (ValueError on missing key, dtype, shape).
No fastmath; plain NumPy float64 (Phase 1 is CPU only; GPU math mode v1.17 applies from Phase 4).
Iterate: `orchestra/bin/run python tests/check.py suite wfield --task P1-T5 --budget 8`. Use literal absolute paths of
your worktree in Bash commands that write files.
Files to read: orchestra/briefs/_common.md; orchestra/contracts/MERGE_SPEC.md v1.0, v1.3, v1.5, v1.7 (L2, L4), v1.8,
v1.9; tolerances.yaml P1.G1.4; src/parcels/gpu/interfaces.py; tests/contract/wfield/*.py and tests/contract/p1lib.py (read
only); E/kelp/readers/nemo/_vertical.py:74-151 (reimplement, do not import; keep KELP's licence header on copied logic);
oracle/fixw_mesh.py (formulas of cells 4-6; read only); /home/danliba/data/golden/p1/fixw/PROVENANCE.json (cell sources).
Files you may write: src/parcels/gpu/** except interfaces.py. Not tests/, not orchestra/, not src/parcels/kelp/.
Tests that must pass: wfield 29/29 (expected ids tests/contract/expected_ids/wfield.json); suite time under 60 s (report).
Attempt budget: 8 per failure signature (numerics). Dependencies: step-3 bundle committed on main (8c2db46e). Parallel
with P1-T4 (conversion, src/parcels/kelp/). The W task reads fixtures only, not the conversion layer.
Out of scope: GPU kernels; G1.3 report; conversion layer. Contract gap: stop and report.
Report path: final message -> orchestra/reports/P1-T5-numerics-engineer.md (section 8 template; not on disk). Commit on
your worktree branch; include branch name and commit hashes.
