# P5-P0b WY GPU (comparison) on case 2 — perf-runner — DONE (report only, not gated)
Brief: briefs/P5-P0b-perf-runner-wy-case2.md · Cost: 77,074 tokens, 22 tool uses, 797 s (from the agent's returned usage)
- Precheck: mem available 8962 MB; disk 869 G free (estimate 1M ≈ 5.0 GB, 2M ≈ 10 GB, 28 B/row).
- 1M layout (a), release sha256 70aecef3…07e4: status ok; execute 613.40 s; wall_total 756.73 s; 1,116,007,200
  released particle-steps -> 549.6 ns per released particle-step (fork_gpu same basis 268.2; not like-for-like);
  peak RSS tree 6.20 GB; max_memory_reserved 4,930,404,352 B (allocated 3.55 GB); output 1.36 GB on disk, 92.8 M rows;
  n_deleted 19,556 (R-011, not analysed); fork bc714add.
- 2M: NOT RUN — 1M max_memory_reserved 4.93e9 B > 4.5e9 B gate (WF3 as extended).
- Appended: orchestra/perf/P5-G5.6-bench-case2.md section 12 "Wyatt Sieminski's fork (comparison candidate, not
  gated)"; .json key wyatt_comparison (parses). Agent edited the JSON with sed / heredoc (Edit tool unavailable).
- Conductor finding: the run executed from the P5-W1 worktree (bench_commit 6654bd48, NUMBA_CACHE_DIR under
  .claude/worktrees/agent-ad9acc0bcb612cb49): the agent's shell inherited my session cwd, which an earlier
  `cd` of mine had left in that worktree. Impact none: `git diff 6654bd48 ec130610 -- bench src` is empty (same code
  as main). Worktree kept (not removed) so the recorded path stays valid. Lesson: spawn agents with my cwd at main.
