# P2-B1 KELP RK4 3-D step on CPU (G2.1 step_mesh, per_step) — numerics-engineer (sonnet, high), worktree
Goal: implement parcels.gpu.step._cpu (src/parcels/gpu/step/_cpu.py, plus an empty src/parcels/gpu/step/__init__.py if
the binding needs it; never importing the implementation or kelp from __init__) providing every contract name that
src/parcels/gpu/step/interfaces.py binds (RecordVelocity, StepMesh, build_step_mesh, find_elements, kelp_rk4_step; stub
signatures/docstrings are the contract; v1.27 binding rules), so that tests/contract/kelpstep/test_g21_step_mesh.py and
test_g21_per_step.py pass. This is a port of KELP's nemo_cgrid3d_step RK4 path (cell search, exact Delandmeter-van
Sebille C-grid interpolation with partial cells, s-coordinate RK4, OUTSIDE/failure reasons) to Numba @njit on CPU.
Rules: MERGE_SPEC v1.24 K4, K5, K10 (fastmath off, no FMA contraction, KELP's operation order, cos from the same
implementation KELP uses at each call site), v1.17 M1-M5, v1.12 (codes), v1.16 (payload: interpolated bracket uses the
blended step velocity passed as a RecordVelocity, D-055), v1.13 SoA in place, v1.31 TR1 (containment test, z->s and
local-coordinate code as separate helpers, not only inlined; TR2 no dependence on the exact SoA field list). Mesh setup as
the golden (exact nearest node, grid-hash occupancy rule) where the contract says so. Per-step agreement: positions
within abs 1e-6 m of KELP (tolerances P2.G2.1 per_step), codes exact; aim for bit-identical (report counts).
Reimplement, do not import kelp (PK rules, v1.18); keep KELP's BSD-3 notice on ported logic.
Iterate: `orchestra/bin/run python tests/check.py suite kelpstep --task P2-B1 --budget 8` (other kelpstep tests stay
failing until P2-B2/B3; report the two files' counts). Report Numba compile time separately. Literal absolute worktree
paths in Bash commands that write files.
Files to read: orchestra/briefs/_common.md; MERGE_SPEC.md v1.3, v1.12, v1.13, v1.16, v1.17, v1.24, v1.27, v1.28 (F-S,
F-P), v1.31; tolerances.yaml P2.G2.1 (step_mesh, per_step); src/parcels/gpu/step/interfaces.py; src/parcels/kelp/run/
interfaces.py (KelpParticleSoA only); tests/contract/kelpstep/test_g21_step_mesh.py, test_g21_per_step.py, p2lib.py
(read only); /home/danliba/data/golden/p2/kelp_step/PROVENANCE.json; E/kelp/numerics/nemo_cgrid.py (all),
E/kelp/numerics/integrators.py :5600-5640, :5750-5800, :6005-6035; E/kelp/core/particles.py; E/kelp/core/geometry.py;
E/kelp/core/io.py :40-100 (LazyLerpField); KELP mesh search (find_containing_elements, set_exact_nearest,
apply_grid_hash_cell_rule: grep E/kelp).
Files you may write: src/parcels/gpu/step/** except interfaces.py. Not tests/, orchestra/, src/parcels/kelp/.
Tests that must pass: test_g21_step_mesh.py and test_g21_per_step.py all; wfield unchanged.
Attempt budget: 8 per failure signature; on exhaustion write a diagnosis and stop (conductor escalates to opus).
Dependencies: step-3 bundle on main; P2-A2 merged. Parallel with P2-B2 (src/parcels/kelp/run/, _core/).
Out of scope: run loop, ParticleSet wiring, status derivation (P2-B2/B3), GPU. Contract gap: stop and report
(D-054 pure clarifications: list and continue).
Report: final message (section 8 template; not on disk) with branch, commits, bit-identical counts, compile time.
