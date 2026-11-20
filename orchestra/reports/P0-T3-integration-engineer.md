# P0-T3 Crop scripts and mesh adapter — integration-engineer (sonnet, medium)
Brief: briefs/P0-T3-integration-crop-mesh-adapter.md · Worktree branch: worktree-agent-a249d608b22f8da81 · Commits: 1bee2761 (merged into main as 9be2dd8b)
Cost (conductor, from agent usage): 95,125 tokens · 31 tool uses · 536 s · model sonnet, effort medium

## Result
PASS — tools/ scripts produce the MERGE_SPEC section 6 layout; data 33/35 (2 golden skips) and mesh 13/13 on a scratch copy.

## What changed
- tools/p0_common.py: slice rules, hashes, netCDF copy, no-overwrite writes (.part then rename).
- tools/make_kelp_mesh.py: mesh adapter (slice from raw hgr, rule 4, derivation on the extended slice, attributes).
- tools/crop_glorys.py: M31 + W10 forcing crops; slice taken from the written mesh file (one slice for all).
- tools/make_piece.py: G0.1 piece; tools/p0_provenance.py: PROVENANCE.json + MANIFEST.sha256.
- Every script: --out <derived root>, optional --raw (default ~/data/raw); refuses to overwrite. loop_day.py not written.

## Tests
- Worktree, scratch copy (ORCHESTRA_DERIVED=<scratchpad>/q/p0): data 33 passed / 2 skipped (G0.2 parcels, kelp golden absent),
  mesh 13 passed. ~/.orchestra-results/data/20261120T211808611508Z-1bee2761a2-worktree-agent-a249d608b22f8da81.json,
  ~/.orchestra-results/mesh/20261120T212012285138Z-1bee2761a2-worktree-agent-a249d608b22f8da81.json
- Conductor, merged main 9be2dd8b, same scratch copy: data 33/35 (same 2 skips) in 83 s
  (~/.orchestra-results/data/20261120T212137486035Z-9be2dd8b0c-main.json); mesh 13/13 in 29 s
  (~/.orchestra-results/mesh/20261120T212302345325Z-9be2dd8b0c-main.json).
- Merge checks: verify_manifests branch -> 5 files, 0 outside engineering paths; verify_manifests check -> OK.

### Crop found (from raw hgr)
rows ys=1117..ye=1506 (1-based 1118..1507), columns xs=2232..xe=2604 (1-based 2233..2605); j0=1494, i0=2245 (0-based);
(ny, nx) = (390, 373). R: |R| = 7 at j_1based 1229..1235, i_1based 2605 (computed from raw zgr).
Piece: crop-local rows 217..248, columns 267..298 (global 0-based ys=1334, xs=2499; jc=232, ie=298); no R cell.
Sizes/times: mesh 30 MB 8 s; forcing ~5.8 GB (m31 ~4.3, w10 ~1.5) 20 s; piece 3.4 MB 3 s; provenance + manifest 21 s.

## Attempts
1 per suite, no failures.

## Contract issues
none

## Out of scope, noticed
- Raw hgr glam*/gphi* are float32 (brief said float64); stored as float64 (exact cast) as the schema requires.
- Raw forcing land is _FillValue 9.96921e+36, not NaN; crops copy it unchanged; tests decode it. Mesh files have no _FillValue.
- Piece mesh: crop_rule4_* copied from the Peru mesh plus crop_rule4_scope and piece_* attributes (contract silent) -> D-017.
- Only hgr/zgr are re-hashed against ~/data/raw/README.md; the five forcing hashes are copied from the README -> T5 re-hashes (D-017).
- tool_git_commit gets "-dirty" if tools/ is uncommitted at run time.
- (conductor) The worktree started at upstream 6befcc70, not local main; the engineer fast-forwarded to c187fa5b. G0.4/v0.4 finding.
- (agent) rm of a stale 30 MB scratch mesh was denied by permissions; left in the scratchpad.
