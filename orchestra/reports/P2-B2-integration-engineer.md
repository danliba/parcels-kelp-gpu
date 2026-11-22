# P2-B2 KELP run path — integration-engineer (sonnet, medium)
Brief: briefs/P2-B2-integration-run-path.md · Worktree branch: worktree-agent-afa5a03931b44613a · Commits: 8596d2b7 (merge 16d4c3ff)
## Result
PASS — all B2 target files pass; with P2-B1 merged, kelpstep 137/139 on main (2 failures = test defects, D-063).
## What changed
- src/parcels/kelp/run/_run.py (new, 911 lines; 20 contract names; BSD-3 header for bracket/payload/blend; no kelp import;
  step only via parcels.gpu.step.interfaces at call time; lazy imports), src/parcels/kelp/run/__init__.py (empty).
- src/parcels/_core/kernel.py: K2 detection, Kernel.execute -> execute_kelp. src/parcels/_core/particleset.py: float64
  x/y/z copies (K8), kept in sync in add/__iadd__/remove_indices. src/parcels/kernels/__init__.py: AdvectionRK4_3D_KELP (K1).
- K3: mesh source fieldset -> PARCELS_KELP_MESH -> error; C6 INFO line; bitwise node check; dt/run-window/whole-step/
  release-step checks. K5 loop; K6 51/60 visible one step; v1.30 U2/U3/U5/U6; unhandled 51/60 reset to Success.
- Choice: RETIRED slots held at NOT_RELEASED during the step call and restored (keeps deleted slots frozen, U6).
  Mesh conversion + step mesh cached per mesh file identity (one at a time).
## Tests
Worktree (step stubbed): kelpstep 62/139 (77 failures all need the step), conversion 161/161 (tsw_refusal all pass);
mesh 13/13, wfield 84/84, harness 52/52; Parcels unit tests (kernel, particleset, execute, advection, view,
particlefile) 251 passed. Conductor after merge 16d4c3ff: kelpstep 137/139
(20261122T130228898956Z-16d4c3ff43-main.json), conversion 161/161, wfield 84/84.
## Attempts
1 of 5 on the final signature (+1 earlier signature).
## Contract issues
none. Clarification candidates (D-054, architect pass): user kernels see ACTIVE slots incl. OUTSIDE, not PENDING; RETIRED
slots in the step call (hold described above; spec silent).
## Out of scope, noticed
Commit 8596d2b7 carries a Co-Authored-By trailer (agent followed the harness reminder over CLAUDE.md); history not rewritten.
Cost: 217,534 tokens, 60 tool uses, 1720 s (sonnet, medium).
