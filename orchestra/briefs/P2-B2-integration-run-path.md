# P2-B2 KELP run path: config, SoA, bracket, forcing, status, T/S/W reader — integration-engineer (sonnet, medium), worktree
Goal: implement parcels.kelp.run._run (src/parcels/kelp/run/_run.py, plus an empty src/parcels/kelp/run/__init__.py if
needed) providing every contract name that src/parcels/kelp/run/interfaces.py binds (20 names; stub signatures and
docstrings are the contract; v1.27 binding rules), and the front-end hooks of MERGE_SPEC v1.24 K1-K3, K8: export
parcels.kernels.AdvectionRK4_3D_KELP (src/parcels/kernels/__init__.py and the kernel module you choose), detection in
src/parcels/_core/kernel.py / particleset.py (first in the list, once, no stock advection kernel alongside), ParticleSet
keeps float64 input positions. Target tests: kelpstep test_g21_bracket.py, test_g21_forcing.py, test_g21_soa.py (1)-(4),
test_g22_derivation.py, test_g23_run_config.py (resolver/load parts; execute parts may need P2-B3), and
conversion/test_g11a_tsw_refusal.py (read_tsw with v1.7 L3/L5 refusals).
Rules: v1.25 C1-C6 (PARCELS_KELP_CONFIG unset -> defaults; mesh source order fieldset source / PARCELS_KELP_MESH / error;
"" -> error; INFO line with mesh_source=), v1.26 F1-F5 (forcing per record from Phase 1 functions only:
face_velocities_from_sgrid -> face_fluxes -> w_from_continuity -> w_at_seam; cache per record), v1.16 T1-T5 (bracket;
idx_vel = idx_a; backward on-snapshot rule, D-059), v1.13 ST1-ST8 (SoA, slot states; TR2: no code depends on the exact
field list), v1.12 + derivation table (D-060 readings), v1.30 user writes only as far as B2's tests need. Do not touch the
step numerics (P2-B1 owns src/parcels/gpu/step/); call it only through parcels.gpu.step.interfaces.
Iterate: `orchestra/bin/run python tests/check.py suite kelpstep --task P2-B2 --budget 5` and `... suite conversion`.
Literal absolute worktree paths in Bash commands that write files.
Files to read: orchestra/briefs/_common.md; MERGE_SPEC.md v1.5 W8, v1.7 L3/L5, v1.12, v1.13, v1.16, v1.24-v1.27, v1.30;
tolerances.yaml P2 (time_bracket, record_forcing, soa_layout, state_derivation, run_config_resolver) and P2a.G1.1a
tsw_wet_point_refusal; src/parcels/kelp/run/interfaces.py, src/parcels/gpu/step/interfaces.py, src/parcels/{kelp,gpu}/
interfaces.py; src/parcels/_core/kernel.py, particleset.py, statuscodes.py, src/parcels/kernels/{__init__,_advection}.py;
the target tests and tests/contract/p2lib.py (read only); E/kelp/tracking.py :2690-2900 (bracket, payload),
E/kelp/core/particles.py.
Files you may write: src/parcels/kelp/run/** except interfaces.py; src/parcels/_core/kernel.py, particleset.py;
src/parcels/kernels/**. Not src/parcels/gpu/, tests/, orchestra/.
Tests that must pass: the target tests above (list any that need P2-B1/B3 and why); P1/P2a suites unchanged.
Attempt budget: 5 per failure signature. Dependencies: step-3 bundle on main; P2-A1, P2-A2 merged. Parallel with P2-B1.
Out of scope: end-to-end trajectory/status/user-script runs (P2-B3). Contract gap: stop and report (D-054 clarifications:
list and continue).
Report: final message (section 8 template; not on disk) with branch and commits.
