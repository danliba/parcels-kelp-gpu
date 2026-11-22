# P2-B1 KELP RK4 3-D step on CPU — numerics-engineer (sonnet, high)
Brief: briefs/P2-B1-numerics-kelp-step-cpu.md · Worktree branch: worktree-agent-a6ad426dec234b947 · Commits: 88be519f
## Result
PASS pending test fix — step_mesh + per_step 42/43; the 1 failure is a test defect (D-062, P2-T3c); per_step bit-identical
for 110,000/110,000 particles.
## What changed (all new, src/parcels/gpu/step/)
- __init__.py empty; _cpu.py: RecordVelocity, StepMesh, build_step_mesh, find_elements, kelp_rk4_step, NumPy step driver,
  z->s / s->z helpers (_level_coord, _cell_thickness), _stage_vels (TR1 separate helpers); _search.py: KELP grid-hash exact
  nearest node, occupancy rule, 1-ring/2-ring containment, build_node_to_elems, find_nonconvex_quads (verbatim Numba port);
  _cgrid.py: _interp_nemo_cgrid_core + particle loop (verbatim). BSD-3 notice (kelp-tracker 1.1.0, e72e3b76) in all three.
- No fastmath; elem neither read nor written; ALIVE slots compacted, others bit-unchanged (diagnostics 0.0); occupancy
  cell 0.1768223745202788 = golden; partial faces from ConvertedMesh.e3u/e3v.
## Tests
- step_mesh + per_step: 42 pass, 1 fail (test_build_step_mesh_is_deterministic_and_refuses_other_layouts: test cannot
  construct a periodic KelpLayout, D-062). per_step 11 states: 110,000/110,000 bit-identical lon/lat/z, 0 code mismatches,
  max h, v 0.0 m in all subsets. step_mesh: elem_ji, n_wet, corners bitwise; all starts/probes/R-007/edge points match.
- wfield 84/84; kelpstep whole 52/139 (rest P2-B2/B3). Extra (not gated): 108 F-E cases replayed 3 steps with blends,
  all bitwise equal to the fixture.
- Numba compile: build_step_mesh cold 9.1 s / warm 1.8 s; kelp_rk4_step (10k) cold 5.5 s / warm 0.16 s; ~12.5 s cold total.
## Attempts
1 of 8 per signature (a8d5978b7e75, ede494a6d332).
## Contract issues
- Test defect above (D-062).
- Judgment calls (pending architect clarification pass, D-054 candidates): (1) failure_reason of a failing ALIVE particle
  written unconditionally as KELP, vs stub docstring "sticky (set only where it is NONE)"; differs only for ALIVE with a
  non-zero reason (impossible in v1). (2) time_dir other than +-1.0 -> ValueError. (3) dt_to_next ignored when vel_next
  is None. (4) find_elements -1 for non-finite points.
## Transcendentals (K10 / v1.17 M4)
np.cos on stage-latitude array in _z0 (NumPy, as KELP); cos in _interp_nemo_cgrid_core (Numba/libm); nearest-node
cos/sin/arccos/arcsin (Numba); np.cos in _project_to_local_xy (Numba); mesh build only: deg2rad/cos/sin/norm in
find_nonconvex_quads (NumPy); wrap_lon NumPy %, clamp_lat np.clip.
## Out of scope, noticed
Scratch scripts in its scratchpad only.
Cost: 241,378 tokens, 73 tool uses, 1225 s (sonnet, high).
