# P2-A2 Seam-W input dtype refusal (P2a G1.4a) — numerics-engineer (sonnet, high)
Brief: briefs/P2-A2-numerics-w-dtypes.md · Worktree branch: worktree-agent-aad000b0aa88dd216 · Commits: 965efcb6 (merge aba27c8f)
## Result
PASS — wfield 84/84.
## What changed
- src/parcels/gpu/_wfield.py: helpers _need_f64 / _need_int raise ValueError before arithmetic, no casting;
  w_from_continuity (flux_u, flux_v, area), surface_fix (w, d, H), column_depth / interface_depth (zw, e3b),
  w_at_seam (w_cont, d, H) float64; nlev integer dtype; w_file_up float32/float64 widened once (bit-identical);
  fixw_* unchanged; WSource/WSurface docstrings state production default continuity + fixw (D-048/D-052).
## Tests
wfield (worktree) 84/84: ~/.orchestra-results/wfield/20261122T122909009585Z-1c2137e414-dirty-worktree-agent-aad000b0aa88dd216.json.
Conductor after merge (aba27c8f): wfield 84/84 (20261122T123038183913Z-aba27c8ffb), conversion 113/161 unchanged.
## Attempts
1 of 8.
## Contract issues
none
## Out of scope, noticed
A first edit attempt via bare python3 heredoc was denied by the permission classifier (nothing written); redone with Edit.
Cost: 41,389 tokens, 17 tool uses, 91 s (sonnet, high).
