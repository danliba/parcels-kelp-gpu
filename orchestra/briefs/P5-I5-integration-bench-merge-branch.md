# P5-I5 — integration-engineer — one bench integration branch from four bench-only branches (no new code)

**Goal.** In your own worktree (base = main; src/bench/tests = 4e8eb57e), merge these four branches in this order with
`git merge --no-ff` (they are local branches of this repository; merging them is a git operation in YOUR worktree):
1. worktree-agent-a6a25b3d75aa22886 (P5-I2 G5.9 tool, 07b3a125)
2. worktree-agent-a6888478978d89ae2 (P5-W2 stock adapter, 17fc9469)
3. worktree-agent-ae8b5a7be2a025338 (P5-I3s soak driver, 9046825d)
4. worktree-agent-ae4be1ef1b9828e74 (P5-I4 identity tool + probe fix, 338efa77)
A dry run (conductor, git merge-tree) shows conflicts ONLY in bench/README.md (each branch appends a section at the
end) for merges 3 and 4; bench/case2.py auto-merges. Resolve README by keeping every section in full, in merge order,
no text changed; use the Edit tool to remove the conflict markers (no sed / heredoc / patch scripts). If any other file
conflicts, STOP and report (do not resolve code conflicts).
**Then.** `orchestra/bin/run python -m pytest bench -q` (all pass; expected about 23 + 10 + 8 + 24 + 7 tests, report the
count); `git diff 4e8eb57e -- src tests` empty; commit the merges. No GPU runs.
**Files you may write.** bench/README.md (conflict markers only). **Attempt budget.** 2.
**Rules.** One command per Bash call; Python only via orchestra/bin/run; never run git in another worktree (the four
branches are referenced by name from your own); a refused command: stop and report. No co-author trailers.
**Report.** Final message = section 8 report (branch, head commit, merge commits, test count); saved as
orchestra/reports/P5-I5-integration-engineer.md.
