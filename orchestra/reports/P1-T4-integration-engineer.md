# P1-T4 Conversion layer (G1.1) — integration-engineer (sonnet, medium)
Brief: briefs/P1-T4-integration-conversion.md · Worktree branch: worktree-agent-ad34b771bf7ad2f14 · Commits: 4f9b2f40;
merged e3e5b076
Cost: 85,430 tokens, 16 tool uses, 172 s (conductor, from agent usage)
## Result
PASS — conversion 87/87 (worktree 13.2 s; on merged main e3e5b076 17.4 s), data 35/35 (G1.2).
## What changed
- src/parcels/kelp/__init__.py (empty); src/parcels/kelp/_conversion.py (275 lines): all 11 contract names, bound by
  the v1.8 binding; no import of interfaces or kelp. convert_mesh reads only the derived mesh (netCDF4, masking off);
  zw = r_[0, cumsum(e3t_1d)]; nlev = mbathy at element cells, 0 on the frame; face levels per H6; e3b/e3t/e3u/e3v per
  v1.6 P6 (1e-4 relative partial-level test). detect_layout refuses Iperio/Jperio/NFold != 0 (NotImplementedError naming
  the attribute); KelpLayout refuses periodic/fold. decode_land per L1-L3; face_velocities and
  face_velocities_from_sgrid share one routine (ValueError names variable, record, k, j, i; north-edge NaN -> 0.0 per
  D-046). Fluxes (u*e2u)*e3u, (v*e1v)*e3v; volume area*e3t.
## Tests
Worktree: ~/.orchestra-results/conversion/20261121T215944369267Z-fc562275a2-worktree-agent-ad34b771bf7ad2f14.json 87/87;
data 35/35 (51.1 s). Merge (conductor): conversion/20261121T220117921052Z-e3e5b07672-main.json 87/87,
data/20261121T220135860370Z-e3e5b07672-main.json 35/35; branch check 2 files, 0 outside engineering paths; manifests OK.
## Attempts
1 of 5 (first run passed).
## Contract issues
- face_velocities_from_sgrid assumes the SGRID time dim is `time` and dims (depth_center, y_center, x) for U and
  (depth_center, y, x_center) for V, as nemo_to_sgrid produces (confirmed by tests, not stated in the contract) -> note
  for the Phase 2 contract step.
## Out of scope, noticed
- north_edge_nan_to_zero count not returned (signature unchanged; tests compute it).
- KELP sources not opened (coded from the contract; fixtures match bit for bit).
- One Bash file write was denied by the auto-mode classifier; files written with the Write tool; no permission change.
