# P1-T5 Continuity W and surface fix (G1.4) — numerics-engineer (sonnet, high)
Brief: briefs/P1-T5-numerics-wfield.md · Worktree branch: worktree-agent-a6518753d94fcadc5 · Commits: 8895f8dc;
merged 6232a473
Cost: 84,859 tokens, 19 tool uses, 226 s (conductor, from agent usage)
## Result
PASS on merge — wfield 29/29 on main 6232a473 (12.7 s). In the worktree 22/29: the 7 fixw tests call
parcels.kelp.interfaces.decode_land (P1-T4, not yet merged then); confirmed with a scratch stand-in outside the repo.
## What changed
- src/parcels/gpu/__init__.py (empty); src/parcels/gpu/_wfield.py: all 12 contract names (enums, frozen dataclass as
  stubs); no import of interfaces or kelp; plain NumPy float64, no fastmath. w_from_continuity in KELP order (sum, one
  division, w[K] = 0); column_depth zw[nlev-1] + e3b; interface_depth zw[k] for k < nlev, H at/below the floor;
  surface_fix ((H-d)/H)*w[0] for k <= nlev, ValueError on d[nlev] != H, d[0] != 0, H <= 0 (D-044); fixw_h_bottom
  sequential; fixw_depthw_ps cells 4-5; fixw_reproduce cells 7, 10, 12-14, 18 (NaN as written); w_at_seam 4 combinations;
  load_kelp_reader_fixture ValueError on key/dtype/shape/record mismatch. KELP BSD-3 header (kelp-tracker 1.1.0, e72e3b76,
  _vertical.py:74-151).
## Tests
Worktree: wfield 22/29 (signature 6ec1772aedd5, 1/8; cause decode_land stub). Merge (conductor):
wfield/20261121T220240454209Z-6232a47366-main.json 29/29; conversion/20261121T220253229993Z-6232a47366-main.json 87/87;
branch check 2 files, 0 outside; manifests OK.
## Attempts
1 of 8.
## Contract issues
none blocking. Choices not spelled out: w_at_seam also masks k >= nlev for CONTINUITY (identical on the fixture);
w_at_seam/fixw_reproduce raise ValueError on wrong dtypes (w_file_up f4; depthw_ps, h_bottom f8).
## Out of scope, noticed
Dependency not in the brief: wfield tests use parcels.kelp.interfaces.decode_land, so G1.4 needs P1-T4 merged (conductor
merged T4 first).
