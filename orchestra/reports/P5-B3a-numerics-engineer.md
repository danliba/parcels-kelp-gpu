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

## Attempt 2 — DONE (branch worktree-agent-a286e6935368e9981 @ 33d7b800; not merged)
Cost: 259,225 tokens, 143 tool uses, 11,250 s (from the agent's returned usage; includes long waits on the soak lock).
- Tabulated #1-#4: node_sc (122,773 × 2 f64, 1,964,368 B), elem_geom (121,954 × 22 f64, 21,463,904 B), elem_n
  (121,954 i32, 487,816 B); total +23,916,088 B (statics 23.05 -> 46.97 MB; B5 limit 500 MB). Built at
  build_step_mesh by _pw5_node_kernel / _pw5_elem_kernel calling the moved lines as device functions (_node_sc,
  _elem_geom, _polygon_frame, _tri_terms); in kernel_signatures(); ledger tag "static" with pw5_table_bytes in the
  plan; held as StepMesh attribute `pw5` (object.__setattr__ on the frozen dataclass), outside search (FK5). No
  per-step host work. px-cx / py-cy computed once instead of twice (same operands, same rounding).
- Check function: parcels.gpu.cuda._probes.pw5_table_mismatches(mesh) -> {"node_sc", "elem_geom", "elem_n": int}
  (StepMesh or ConvertedMesh; _pw5_check_kernel recomputes into "probe" arrays; raw-bit compare). Not run on M31
  (waits for P5-T4i's contract test).
- Suites on 33d7b800: gpu 263/263 (G4.3 scans, G4.4 ledger, FK5); stream 159 + 14 F-B skips (G4.2b passes); kelpstep
  242/242; runloop 129/129; output 85/85; harness 76/77 (known P0 G0.1 timing only). Results 0000000203-208.
- Files: _nemo.py, _kernels.py, _parity.py, _probes.py, _devrun.py (cuda), backend/_registry.py.
- Conductor note: the frozen-dataclass attribute via object.__setattr__ is a design smell for the audit (works; flag).
