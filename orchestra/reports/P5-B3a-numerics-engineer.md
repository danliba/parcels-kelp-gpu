# P5-B3a PW5 per-cell precomputation — numerics-engineer (opus, D-198)
Brief: briefs/P5-B3a-numerics-pw5-per-cell.md

## Attempt 1 — STOPPED (refused command), no code
Cost: 161,328 tokens, 38 tool uses, 398 s (from the agent's returned usage).
- Refused: one chained Bash call (mkdir + heredoc script into its scratchpad + echo) by the worktree-isolation check;
  the agent stopped as briefed (its own one-command rule broken; recorded, not worked around).
- Step-1 list (from reading, _nemo.py): #1 node sin/cos of latitude in _cap_extents (≥ 5 evaluations / particle-step);
  #2 _element_contains bounding box per element; #3 _polygon_contains frame (lon0, lat0, cos_lat0, xs, ys); #4
  _bary_inside denominators; #5 _interp face ratios (4 div per stage; dense table ≈ 233-291 MB); #6 mesh scalars; #7
  level thickness. Not allowed (OPEN-93): stage-latitude cos, cosl, _unit_xyz, particle terms, bilinear inversion,
  face blends. Noted: _cap_extents evaluated twice with the same arguments in _nearest_node (not PW5).
- Plan: node_sc (n_nodes × 2 f64), elem_geom (n_elem × 22 f64), elem_n (int32), built by _nemo kernels calling the moved
  lines as device functions, in kernel_signatures(), ledger "static", outside StepMesh.search (FK5 test).
- Conductor answers (brief addendum 1): #1-#4 only; #5 out; check function pw5_table_mismatches in _probes, contract
  test by a test-engineer (P5-T4i) after the commit; mesh stats via Write + separate run call.
