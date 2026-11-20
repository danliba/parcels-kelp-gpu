# Orchestra bootstrap bundle (v0.3)

Copy the bundle into the root of the fork's main checkout, keeping the folder layout:

```
ORCHESTRA.md
.claude/settings.json
.claude/agents/{conductor,architect,oracle-keeper,test-engineer,integration-engineer,
                numerics-engineer,gate-auditor,perf-runner,data-clerk}.md
orchestra/bin/{bootstrap.sh,guard.py,verify_manifests.py,lock.py,run,run-oracle,
               pytest_results.py,make_report.py}
tests/check.py
```

Then, in a plain terminal (not inside Claude Code):

1. `pixi install`. The default environment needs the fork's dependencies plus pytest and pyyaml, and
   must not install the fork itself. Add an `oracle` environment with stock Parcels (6befcc70), KELP
   (PR #6 commit) and OceanTracker for reference runs.
2. `bash orchestra/bin/bootstrap.sh`
3. Open `claude` once in the folder and accept the trust prompt.
4. `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=1 claude --agent conductor`

Quick checks you can run yourself at any time:

```
python3 -I orchestra/bin/guard.py --selftest
python3 -I orchestra/bin/verify_manifests.py check
```
