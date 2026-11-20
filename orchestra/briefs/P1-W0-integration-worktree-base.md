# P1-W0 Worktree base probe — integration-engineer (sonnet, medium), worktree
Goal: confirm that a new engineering worktree branches from the committed local `main` (P-2, fixed by the human after
the repo move to /home/danliba/parcels-gpu), not from upstream 6befcc70. Read-only task: change no file, make no commit.
Commands (in your worktree, in this order; print the full output of each):
1. `pwd` and `git rev-parse --show-toplevel`
2. `git rev-parse HEAD` and `git log --oneline -3`
3. `git rev-parse main` and `git merge-base HEAD main`
4. `git branch --show-current` and `git status --short`
5. `git log --oneline -1 -- orchestra/briefs/P1-W0-integration-worktree-base.md` (this brief must be in your history)
6. `orchestra/bin/run python -c "import parcels; print(parcels.__file__)"` (must lie under your worktree's src/)
Files to read: this brief only. Files you may write: none.
Contract sections: none. Tests that must pass: none (no check.py run).
Attempt budget: 1 (no retries; if a command fails, report its output).
Dependencies: main at the commit that adds this brief.
Out of scope: everything else; do not fast-forward, merge, rebase or reset anything, even if HEAD differs from main.
Report path: final message -> orchestra/reports/P1-W0-integration-engineer.md (conductor saves). Result line: PASS if
HEAD == main == merge-base and step 5 prints a commit and step 6 is under the worktree's src/; otherwise FAIL with which.
