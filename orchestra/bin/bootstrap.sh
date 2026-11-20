#!/usr/bin/env bash
# Phase -1: bootstrap, run ONCE by the human from the root of the fork's main checkout,
# in a plain terminal (not inside Claude Code), before the first conductor session.
#
#   bash orchestra/bin/bootstrap.sh
#
# It creates the workspace, checks the environment, protects raw data, self-tests the guard,
# freezes the infrastructure manifest and commits the orchestra files.
set -euo pipefail
ROOT="$(git rev-parse --show-toplevel)"
cd "$ROOT"
[ "$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")" = "$ROOT" ] \
  || { echo "run this in the main checkout, not in a worktree"; exit 1; }
say() { printf '\n== %s\n' "$*"; }

say "1. Workspace"
mkdir -p orchestra/{contracts,briefs,reports,perf} tests/{contract,golden} \
         "$HOME/.orchestra-results" "$HOME/.orchestra-locks" "$HOME/data/raw" "$HOME/data/derived" "$HOME/data/golden"
[ -f orchestra/STATUS.md ] || cat > orchestra/STATUS.md <<'EOF'
# STATUS (source of truth; conductor updates after every step)
Phase: P0 · Step: 1 PLAN · Updated: (date)
## Open tasks
## Blockers
## Next action
Write Phase 0 briefs (ORCHESTRA.md section 7, Phase 0).
EOF
[ -f orchestra/DECISIONS.md ] || printf '# DECISIONS\n\nFormat: ## D-NNN YYYY-MM-DD title · context · decision · consequences · approved by\n' > orchestra/DECISIONS.md
[ -f orchestra/RISKS.md ] || printf '# RISKS\n\n| Id | Risk | Kind (incl. common-mode) | Owner | Mitigation | Status |\n|---|---|---|---|---|---|\n' > orchestra/RISKS.md
touch .gitignore
for p in .numba_cache/ .numba_cache_oracle/ .pixi/ .claude/worktrees/ __pycache__/; do
  grep -qxF "$p" .gitignore || echo "$p" >> .gitignore
done
chmod +x orchestra/bin/run orchestra/bin/*.py

say "2. Environment"
ENV_DIR="$ROOT/.pixi/envs/default"
if [ ! -x "$ENV_DIR/bin/python" ]; then
  echo "No pixi environment at $ENV_DIR. Run 'pixi install' first, then rerun this script."; exit 1
fi
if (cd /tmp && PYTHONPATH= "$ENV_DIR/bin/python" -c "import parcels" 2>/dev/null); then
  echo "ERROR: the environment contains an installed copy of parcels."
  echo "Remove it (no editable install of the fork in pixi.toml); the fork must come from src/ only."
  exit 1
fi
"$ENV_DIR/bin/python" -c "import pytest, yaml" 2>/dev/null \
  || { echo "ERROR: pytest and pyyaml must be in the pixi environment"; exit 1; }
echo "environment OK: $ENV_DIR (fork imported from src/ via orchestra/bin/run)"

say "3. Raw data read-only"
read -r -p "Make $HOME/data/raw read-only (chmod -R a-w)? [y/N] " ans
if [ "${ans:-n}" = "y" ]; then chmod -R a-w "$HOME/data/raw"; echo "done"; else echo "skipped (do it before Phase 0)"; fi

say "4. Guard self-test"
python3 -I orchestra/bin/guard.py --selftest | tail -1

say "5. Freeze infrastructure manifest and commit"
python3 -I orchestra/bin/verify_manifests.py freeze infra
git add ORCHESTRA.md .claude/settings.json .claude/agents orchestra tests/check.py .gitignore
git commit -m "orchestra: bootstrap (Phase -1)" || echo "(nothing to commit)"

say "Next steps (by hand)"
cat <<EOF
- Start 'claude' once interactively in $ROOT and accept the folder trust prompt
  (hooks in project agent files are skipped in untrusted folders).
- Start Phase 0 with:   CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=1 claude --agent conductor
- During Phase 0, gate G0.4 checks the guard identity mode. Set ORCHESTRA_GUARD_LOG=1 for that
  session; the log in ~/.orchestra-locks/guard.log shows whether hook input carries agent_type.
- After approving golden outputs:  sudo chattr +i -R ~/data/golden/<set>
- Any later change to orchestra/bin, .claude or ORCHESTRA.md is yours: edit, then rerun
  'python3 -I orchestra/bin/verify_manifests.py freeze infra' and commit.
EOF
