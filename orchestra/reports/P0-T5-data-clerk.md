# P0-T5 Produce derived data — data-clerk (haiku, low)
Brief: briefs/P0-T5-data-clerk-derive.md · Worktree branch: none · Commits: none (tools at main 9be2dd8b / 53914fba)
Cost (conductor, from agent usage): 15,921 tokens · 8 tool uses · 94 s · model haiku, effort low

## Result
PASS — /home/danliba/data/derived/p0/ produced (5.8 GB, 15 data files + PROVENANCE.json + MANIFEST.sha256); all raw hashes match.

## What changed
New files only under /home/danliba/data/derived/p0/ (sizes in bytes):
MANIFEST.sha256 1736 · PROVENANCE.json 4506 · mesh/PSY4V3R1_peru_mesh_mask.nc 30953540 ·
forcing/m31/..._20131001_20131031_grid_{T,U,V,W}.nc 1809923358 / 905558918 / 905558918 / 905558918 ·
forcing/w10/..._20131001_20131011_grid_{T,U,V,W}.nc 643014110 / 322104294 / 322104294 / 322104294 ·
piece/PSY4V3R1_piece_1d_20131001_20131003_grid_{T,U,V,W}.nc 1279632 / 658346 / 658346 / 658346 ·
piece/PSY4V3R1_piece_mesh_mask.nc 273839.

## Tests
| Step | Command | Exit | Wall time |
|---|---|---|---|
| 0a | ls -la /home/danliba/data/derived/ (empty, no p0/) | 0 | instant |
| 0b | git status --short tools/ (clean) | 0 | instant |
| 1 | sha256sum raw/*.nc raw/Fix_W.ipynb vs README.md: 8/8 MATCH | 0 | n/t |
| 2 | tools/make_kelp_mesh.py --out /home/danliba/data/derived/p0 | 0 | 7.5 s |
| 3 | tools/crop_glorys.py --out ... | 0 | 17.4 s |
| 4 | tools/make_piece.py --out ... | 0 | 1.1 s |
| 5 | tools/p0_provenance.py --out ... | 0 | 22.4 s |
| 6 | find/ls, du -sh (5.8G) | 0 | n/t |
Conductor gate evidence on main 53914fba against the real derived data (no override):
data 33/35, 2 skips = G0.2 golden kelp/parcels absent (~/.orchestra-results/data/20261120T212559959026Z-53914fbaa3-main.json);
mesh 13/13 (~/.orchestra-results/mesh/20261120T212727998741Z-53914fbaa3-main.json); verify_manifests check OK.

## Attempts
1 run per command, no failures.

## Contract issues
none

## Out of scope, noticed
- (agent) Per-file <name>.provenance.md files from its standing instructions were not created; provenance is
  PROVENANCE.json + MANIFEST.sha256 as MERGE_SPEC section 6 specifies (conductor: accepted, contract layout wins).
- (agent) Did not write this report file itself (writes limited to derived/p0); conductor saved it.
