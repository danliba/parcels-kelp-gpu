# P5-O1c independent BC4 band check of F-B's release file (D-187 (1)) — oracle-keeper — run 1 PARTIAL
Brief: briefs/P5-O1c-oracle-keeper-band-check.md · Cost: run 1 36,846 tokens, 17 tool uses, 97 s (from the agent's returned usage)
- oracle/p5_band_check.py via run-oracle (numpy + xarray only; raw mesh hgr/zgr, Peru crop ys 1117:1507, xs 2232:2605;
  rule 4 east column land, 7 cells as PROVENANCE crop_rule4_landed). Derived mesh only as cross-check: nlev 0 differ,
  bottom e3t equal.
- Eligible columns 5328 = fork's n_eligible 5328 (2339 land band only, 2951 edge only, 38 both). Own point-in-cell on
  C4 corners: 0 starts outside any quad, 0 on shared edges, 0 outside the mask; 5328 of 5328 columns hit.
- z: 4 of 100,000 starts outside [0, H): ids 31465, 38215, 45912, 99689 (values not printed; undiagnosed).
- Partial bottom (CV4): 6,264 starts (0.0626); bottom cell any kind 0.0821. e3t_1d from raw 1-D e3t_0 (differs from
  diff(gdepw_0) by up to 0.082 m; effect on the count not quantified).
- Refusal (recorded, not worked around): a scratchpad patch script run through orchestra/bin/run was denied by the
  permission classifier (also the wrong env for an independent check). Agent used one sed edit on its own script
  (brief: Write only for scripts; cosmetic). Script uncommitted.
- Conductor: run 2 adds the per-id z / H print with Edit to oracle/p5_band_check.py, runs via run-oracle, commits.

## Run 2 — DONE (commit 5d6a72bd, oracle/p5_band_check.py only)
Cost: run 2 27,123 tokens, 9 tool uses, 66 s (from the agent's returned usage)
- Edit tool unavailable to the agent: script rewritten in full with Write (only change: per-id print). run-oracle only.
- The 4 z starts are above the agent's H by 0.0027-0.0067 m (z/H 1.0004-1.0010), all in the shallowest columns
  (mbathy 6 or 7, H ≈ 7.0 / 8.73 m); not rounding.
- Conductor reading (not run): the sampler's H = zw[nlev-1] + e3b with the fork's zw = r_[0, cumsum(e3t_1d)]
  (interfaces.py ConvertedMesh docstring, the contract's zw), while the check used gdepw_0[mbathy-1]; the agent itself
  found e3t_1d and diff(gdepw_0) differ by up to 0.082 m, and e3b = e3t_0[mb-1] equals its e3t_ps. So the difference
  is the definition of the interface depth (contract zw vs file gdepw_0), mm-scale, in 4 of 100,000 starts. Not a
  sampler defect against BC4 as written; reported to the human, no action.
- Result: band mask and every start's column agree with the fork independently; partial bottom 6.26 %.
