# P5X-W1 integration-engineer report: stock RecordGridEdge fix (bench only)

Brief: orchestra/briefs/P5X-W1-integration-engineer-stock-gridedge.md (addendum 1). Saved by the conductor from the
agent's hand-back.

Cost: attempt 1 24,054 tokens, 10 tool uses, 70 s (stopped: harness refused a compound heredoc + run-oracle command;
no change); attempt 2 27,240 tokens, 19 tool uses, 72 s. Total 51,294 tokens.

## Result
Branch worktree-agent-a82e8dc5b98a75642 @ 4051e641, merged into main at fd871ca8 (conductor: branch check 3 files, 0
outside engineering paths; manifests OK; bench 76 passed on the branch).
- bench/case2.py: module-level `make_record_grid_edge(edge)`; the kernel reads `particles.t` (stock's float64 s; the
  dead timedelta64 branch removed); records particle_id, t, x, y, z for state 52; worker_stock uses the factory.
- bench/stock_gridedge_check.py (new, oracle env): a real stock ParticleSet (sgrid ds_2d_padded_none, U/V renamed,
  FieldSet.from_sgrid_conventions), particle 1 forced to state 52 at t 7.0, x 1.25, y 1.5, z 3.0; prints the record.
- bench/test_case2_stock.py: test_record_grid_edge_on_real_stock_pset (subprocess via run-oracle; skips only if the
  oracle env is absent): record == [{"particle_id": 1, "t": 7.0, "x": 1.25, "y": 1.5, "z": 3.0}]. Ran, not skipped.
Note: the kernel is called directly on a ParticleSetView, not through execute. No smoke / month run.
