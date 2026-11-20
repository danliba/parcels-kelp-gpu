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
