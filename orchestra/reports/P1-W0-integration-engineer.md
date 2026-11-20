# P1-W0 Worktree base probe — integration-engineer (sonnet, medium)
Brief: briefs/P1-W0-integration-worktree-base.md · Worktree branch: worktree-agent-a22342ad (auto-removed, unchanged) · Commits: none
Cost: 9,444 tokens, 2 tool uses, 12 s (conductor, from agent usage)
## Result
FAIL (step 6 only). Worktree base is correct (P-2 fixed), but orchestra/bin/run is not executable in a new worktree.
## What changed
Nothing (read-only probe).
## Tests
None run (brief: no check.py run).
1-2. worktree /home/danliba/parcels-gpu/.claude/worktrees/agent-a22342ad...; HEAD a27563c2 (log: a27563c2, 2389eb90, 60829d4c)
3. main = merge-base = HEAD = a27563c2
4. branch worktree-agent-a22342ad..., status clean
5. brief present in history (a27563c2)
6. `orchestra/bin/run python -c ...` -> "/bin/bash: orchestra/bin/run: Permission denied" (exit 126)
## Attempts
1 of 1.
## Contract issues
none
## Out of scope, noticed
Conductor follow-up: `git ls-files -s orchestra/bin/` shows every script committed as 100644; core.fileMode = false (set on
the NTFS mount /mnt/t, where every file showed as 777). The main checkout's copies are 777 on disk (copied in the move), so
`run` works in main; fresh worktrees on ext4 get 644. Fix is infra (human only): mark run, run-oracle (and the .py
scripts, bootstrap.sh) executable in git and commit; consider core.fileMode = true now that the repo is on ext4.

## Rerun after 7561a5eb (human: exec bits, core.fileMode=true) — PASS
Cost: 9,206 tokens, 3 tool uses, 9 s (conductor, from agent usage). Steps 2, 3, 4, 6 + `ls -l` + status count.
HEAD = main = merge-base = 7561a5eb; branch worktree-agent-aae23911...; status clean (0 lines);
run and run-oracle -rwxr-xr-x; step 6: /home/danliba/parcels-gpu/.claude/worktrees/agent-aae23911.../src/parcels/__init__.py.
P-2 and P-6 closed: worktrees branch from local main and test their own src/.
