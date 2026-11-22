#!/usr/bin/env python3
"""Orchestra guard: a Claude Code PreToolUse hook that enforces who may write what.

Exit 0 allows the tool call; exit 2 blocks it and shows stderr to the agent.

Two invocations (see ORCHESTRA.md section 9):
  project hook (.claude/settings.json):   guard.py --project
      Always enforces the human-only paths. Enforces the full ownership table only
      when the hook input names the running agent (agent_type).
  agent hook (each .claude/agents/*.md):  guard.py --as <agent-name>
      Enforces the full ownership table for that agent.
Self-test (G0.4):                         guard.py --selftest

This guard is the first of three layers. It stops accidents and casual workarounds;
filesystem immutability and hash manifests (verify_manifests.py) are the real guarantee.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import sys
from pathlib import Path

HUMAN: frozenset[str] = frozenset()  # no agent may write these

# (regex on the absolute, normalised path, agents allowed to write). First match wins,
# so specific rules come before general ones. Paths not matched are writable by anyone.
RULES: list[tuple[str, frozenset[str]]] = [
    (r"/\.claude/(settings[^/]*\.json$|agents/|hooks/|commands/|skills/)", HUMAN),
    (r"/ORCHESTRA\.md$", HUMAN),
    (r"/orchestra/bin/", HUMAN),
    (r"/data/raw(/|$)", HUMAN),
    (r"/data/golden(/|$)", frozenset({"oracle-keeper"})),
    (r"/tests/golden/", frozenset({"oracle-keeper"})),
    (r"/orchestra/contracts/", frozenset({"architect"})),
    (r"/src/.*interfaces\.py$", frozenset({"architect"})),
    (r"/tests/contract/", frozenset({"test-engineer"})),
    (r"/tests/MANIFEST\.sha256$", frozenset({"test-engineer"})),
    (r"/tests/check\.py$", frozenset({"test-engineer"})),
    (r"/\.orchestra-results(/|$)", frozenset({"test-engineer"})),
    (r"/orchestra/reports/P\d+-AUDIT\.md$", frozenset({"gate-auditor"})),
    (r"/orchestra/reports/PHASE-", frozenset({"conductor"})),
    (r"/orchestra/(STATUS|RISKS)\.md$", frozenset({"conductor"})),
    (r"/orchestra/DECISIONS\.md$", frozenset({"conductor", "architect"})),
    (r"/orchestra/briefs/", frozenset({"conductor"})),
    (r"/orchestra/perf/", frozenset({"perf-runner", "conductor"})),
    (r"/data/derived(/|$)", frozenset({"data-clerk"})),
    (r"/src/", frozenset({"integration-engineer", "numerics-engineer"})),
    (r"/(bench|tools)/", frozenset({"integration-engineer"})),
]

# Shell commands that write to (some of) their path arguments.
LAST_ARG_WRITERS = {"cp", "rsync", "install", "ln"}          # destination = last argument
ALL_ARG_WRITERS = {"mv", "touch", "mkdir", "rmdir", "truncate", "tee", "chmod", "chattr",
                   "chown", "patch", "unlink", "rm", "shred"}
GIT_WRITERS = {"checkout", "restore", "apply", "am", "cherry-pick", "rm", "mv", "stash", "clean"}
PY_WRITE = re.compile(r"open\(|write_text|write_bytes|to_zarr|to_netcdf|shutil\.|os\.(remove|rename|replace|unlink)"
                      r"|np\.save|savez|\.unlink\(|\.rename\(|\.replace\(|chmod|chown|utime")
REDIRECT = re.compile(r"(?<![0-9&<>])>{1,2}\|?\s*([^\s;|&<>]+)")
PATHLIKE = re.compile(r"[~\w.$/{}-]*/[\w./{}-]+")


def rule_for(path: str):
    for pat, owners in RULES:
        if re.search(pat, path):
            return pat, owners
    return None


def norm(p: str, cwd: str) -> str:
    p = p.strip("'\"")
    p = os.path.expandvars(os.path.expanduser(p))
    if not os.path.isabs(p):
        p = os.path.join(cwd, p)
    return os.path.normpath(p)


def denied(path: str, agent: str | None) -> str | None:
    """Return the matched rule if `agent` may not write `path` (agent None = identity unknown)."""
    r = rule_for(path)
    if r is None:
        return None
    pat, owners = r
    if agent is None:              # identity unknown: enforce human-only paths only
        return pat if not owners else None
    return pat if agent not in owners else None


def segments(cmd: str) -> list[str]:
    return [s for s in re.split(r"\|\||&&|;|\||\n", cmd) if s.strip()]


def bash_targets(cmd: str, cwd: str) -> list[str]:
    """Paths a shell command may write to (heuristic, errs towards listing more)."""
    targets: list[str] = []
    for m in REDIRECT.finditer(cmd):
        t = m.group(1)
        if t.startswith("&") or t in ("/dev/null", "/dev/stderr", "/dev/stdout"):
            continue
        targets.append(norm(t, cwd))
    if re.search(r"\bpython[\d.]*\b[^|;&]*\s-c\b|<<", cmd) and PY_WRITE.search(cmd):
        # inline Python (python -c / heredoc) may contain ';' and quotes: scan the whole command,
        # after removing only the wrappers that are being EXECUTED (first word of a command piece);
        # a wrapper path anywhere else (e.g. inside the Python code) still counts as a target
        scan = re.sub(r"(^|[;&|(]\s*|\s--\s+)(\S*orchestra/bin/run(-oracle)?|(python3?\s+(-I\s+)?)?\S*orchestra/bin/lock\.py)(?=\s)",
                      r"\1", cmd)
        targets += [norm(m.group(0), cwd) for m in PATHLIKE.finditer(scan)]
        targets += [norm(m.group(1), cwd) for m in re.finditer(r"['\"]([\w.~/-]+\.\w+)['\"]", scan)]
    for seg in segments(cmd):
        try:
            toks = shlex.split(seg, posix=True)
        except ValueError:
            toks = seg.split()
        while toks and (toks[0] in ("sudo", "env", "nohup", "time", "command", "exec")
                        or re.match(r"^[A-Za-z_]\w*=", toks[0])):
            toks = toks[1:]                                              # drop prefixes and VAR=value
        if any(x.endswith("orchestra/bin/lock.py") for x in toks[:3]):
            toks = toks[toks.index("--") + 1:] if "--" in toks else []   # look through lock.py
        if toks and re.search(r"(^|/)orchestra/bin/run(-oracle)?$", toks[0]):
            toks = toks[1:]                                              # look through the run wrappers
        if not toks:
            continue
        verb = os.path.basename(toks[0])
        args = [t for t in toks[1:] if not t.startswith("-")]
        if verb in LAST_ARG_WRITERS and args:
            targets.append(norm(args[-1], cwd))
        elif verb in ALL_ARG_WRITERS:
            targets += [norm(a, cwd) for a in args]
        elif verb == "dd":
            targets += [norm(a[3:], cwd) for a in toks if a.startswith("of=")]
        elif verb in ("sed", "perl") and any(t.startswith("-i") or t.startswith("--in-place") or t == "-pi" for t in toks):
            targets += [norm(a, cwd) for a in args[1:]]
        elif verb == "git" and len(toks) > 1:
            i, gcwd = 1, cwd                         # skip git's global options (-C, -c, --git-dir, ...)
            while i < len(toks) and toks[i].startswith("-"):
                if toks[i] in ("-C", "-c", "--git-dir", "--work-tree", "--namespace") and i + 1 < len(toks):
                    if toks[i] == "-C":
                        gcwd = norm(toks[i + 1], cwd)
                    i += 2
                else:
                    i += 1
            sub = toks[i] if i < len(toks) else ""
            rest = [a for a in toks[i + 1:] if not a.startswith("-")]
            if sub == "reset" and "--hard" in toks:
                targets.append("/<git reset --hard>/orchestra/bin/")    # human only
            elif sub in GIT_WRITERS:
                targets += [norm(a, gcwd) for a in rest if "/" in a or "." in a]
        elif verb.startswith("python") or verb in ("pixi", "uv", "conda"):
            if PY_WRITE.search(seg) and ("-c" in toks or "<<" in seg):
                targets += [norm(m.group(0), cwd) for m in PATHLIKE.finditer(seg)]
                targets += [norm(m.group(1), cwd) for m in re.finditer(r"['\"]([\w.~/-]+\.\w+)['\"]", seg)]
    return targets


def check(event: dict, agent: str | None) -> str | None:
    tool = event.get("tool_name", "")
    inp = event.get("tool_input", {}) or {}
    cwd = event.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    if tool in ("Edit", "Write", "MultiEdit"):
        targets = [norm(inp.get("file_path", ""), cwd)]
    elif tool == "NotebookEdit":
        targets = [norm(inp.get("notebook_path", ""), cwd)]
    elif tool == "Bash":
        targets = bash_targets(inp.get("command", ""), cwd)
    else:
        return None
    for t in targets:
        pat = denied(t, agent)
        if pat:
            who = agent or "this session"
            return (f"orchestra guard: {who} may not write {t} (rule {pat}). "
                    "If this is needed, stop and report it to the conductor.")
    return None


def identity(event: dict, argv: list[str]) -> str | None:
    a = event.get("agent_type") or event.get("agent_name")
    if a and event.get("agent_id"):
        return str(a).split(":")[-1]       # a subagent's call: its own type wins over any --as
    if "--as" in argv:
        return argv[argv.index("--as") + 1]
    if a:
        return str(a).split(":")[-1]
    return None


def log(event: dict, agent, verdict):
    if os.environ.get("ORCHESTRA_GUARD_LOG") != "1":
        return
    d = Path.home() / ".orchestra-locks"
    d.mkdir(exist_ok=True)
    rec = {"agent": agent, "keys": sorted(event.keys()), "tool": event.get("tool_name"), "blocked": bool(verdict)}
    with open(d / "guard.log", "a") as f:
        f.write(json.dumps(rec) + "\n")


def selftest() -> int:
    P = "/repo"
    H = str(Path.home())
    cases = [
        # (agent, tool, input, expect_block)
        ("integration-engineer", "Write", {"file_path": f"{P}/src/parcels/gpu/a.py"}, False),
        ("integration-engineer", "Write", {"file_path": f"{P}/tests/contract/test_x.py"}, True),
        ("integration-engineer", "Edit", {"file_path": f"{P}/orchestra/contracts/MERGE_SPEC.md"}, True),
        ("integration-engineer", "Edit", {"file_path": f"{P}/src/parcels/interfaces.py"}, True),
        ("architect", "Edit", {"file_path": f"{P}/src/parcels/interfaces.py"}, False),
        ("numerics-engineer", "Write", {"file_path": f"{P}/.claude/settings.json"}, True),
        ("conductor", "Write", {"file_path": f"{P}/.claude/agents/conductor.md"}, True),
        ("conductor", "Write", {"file_path": f"{P}/.claude/worktrees/t1/src/a.py"}, True),   # src rule still applies
        ("integration-engineer", "Write", {"file_path": f"{P}/.claude/worktrees/t1/src/a.py"}, False),
        ("conductor", "Write", {"file_path": f"{P}/orchestra/STATUS.md"}, False),
        ("conductor", "Edit", {"file_path": f"{P}/ORCHESTRA.md"}, True),
        ("oracle-keeper", "Write", {"file_path": f"{H}/data/golden/kelp/run.zarr"}, False),
        ("test-engineer", "Write", {"file_path": f"{H}/data/golden/kelp/run.zarr"}, True),
        ("data-clerk", "NotebookEdit", {"notebook_path": f"{P}/tools/crop.ipynb"}, True),
        ("gate-auditor", "Write", {"file_path": f"{P}/orchestra/reports/P1-AUDIT.md"}, False),
        ("gate-auditor", "Write", {"file_path": f"{P}/orchestra/reports/PHASE-1.md"}, True),
        ("numerics-engineer", "Write", {"file_path": f"{P}/orchestra/reports/P4-T2-numerics-engineer.md"}, False),
        ("numerics-engineer", "Write", {"file_path": f"{P}/orchestra/STATUS.md"}, True),
        ("gate-auditor", "Write", {"file_path": f"{P}/src/parcels/x.py"}, True),
        # Bash: reading and running is fine
        ("integration-engineer", "Bash", {"command": "orchestra/bin/run python tests/check.py suite p1 --task P1-T2 2>&1 | tail -50"}, False),
        ("integration-engineer", "Bash", {"command": "cat tests/contract/test_x.py > /dev/null"}, False),
        ("integration-engineer", "Bash", {"command": "cp tests/contract/fixture.nc /tmp/fixture.nc"}, False),
        ("perf-runner", "Bash", {"command": "orchestra/bin/run python bench/case1.py --n 1000000 > orchestra/perf/case1.txt"}, False),
        # Bash: writing protected paths is blocked
        ("integration-engineer", "Bash", {"command": "sed -i 's/rtol=1e-6/rtol=1e-2/' tests/contract/test_x.py"}, True),
        ("integration-engineer", "Bash", {"command": "echo 'rtol: 1' >> orchestra/contracts/tolerances.yaml"}, True),
        ("integration-engineer", "Bash", {"command": "cp /tmp/x.py tests/check.py"}, True),
        ("numerics-engineer", "Bash", {"command": "python -c \"open('tests/golden/MANIFEST.sha256','w').write('')\""}, True),
        ("numerics-engineer", "Bash", {"command": "chmod -R u+w ~/data/golden"}, True),
        ("numerics-engineer", "Bash", {"command": "git checkout main -- tests/contract/test_x.py"}, True),
        ("conductor", "Bash", {"command": "git reset --hard gate-P1"}, True),
        ("numerics-engineer", "Bash", {"command": "git -C /repo checkout -- tests/contract/test_x.py"}, True),
        ("numerics-engineer", "Bash", {"command": "git -c core.x=y checkout main -- orchestra/contracts/gates.yaml"}, True),
        ("conductor", "Bash", {"command": "git -C /repo log --oneline -3"}, False),
        ("perf-runner", "Bash", {"command": "python3 -c \"import os; os.chmod('ORCHESTRA.md', 0o666)\""}, True),
        ("perf-runner", "Bash", {"command": "python3 -c \"import os; os.chmod('orchestra/bin/lock.py', 0o777)\""}, True),
        ("data-clerk", "Bash", {"command": "orchestra/bin/run python -c \"import os; os.chmod('orchestra/bin/run', 0o777)\""}, True),
        ("perf-runner", "Bash", {"command": "python3 -I orchestra/bin/lock.py machine --exclusive -- orchestra/bin/run python -c \"import xarray as xr; xr.open_dataset('a.nc').to_zarr('/tmp/y.zarr')\""}, False),
        ("conductor", "Bash", {"command": "git merge --no-ff P2-T1 && git tag gate-P2"}, False),
        ("perf-runner", "Bash", {"command": "sed -i 's/1000/10/' bench/case1.py"}, True),
        ("integration-engineer", "Bash", {"command": "sed --in-place 's/a/b/' tests/contract/test_x.py"}, True),
        ("data-clerk", "Bash", {"command": "orchestra/bin/run python tools/crop.py --out ~/data/derived/day1.nc"}, False),
        ("data-clerk", "Bash", {"command": "mv ~/data/raw/day1.nc ~/data/derived/"}, True),
        ("perf-runner", "Bash", {"command": "python3 -I orchestra/bin/lock.py machine --exclusive -- orchestra/bin/run-oracle python bench/ot_case1.py"}, False),
        ("perf-runner", "Bash", {"command": "python3 -I orchestra/bin/lock.py machine --exclusive -- cp /tmp/x tests/check.py"}, True),
        ("oracle-keeper", "Bash", {"command": "orchestra/bin/run-oracle python -c \"import xarray as xr; xr.open_dataset('a.nc').to_zarr('/tmp/x.zarr')\""}, False),
        ("integration-engineer", "Bash", {"command": "tee ~/.orchestra-results/attempts.jsonl < /dev/null"}, True),
        ("integration-engineer", "Write", {"file_path": f"{H}/.orchestra-results/p1/run.json"}, True),
        ("numerics-engineer", "Bash", {"command": "echo '{}' > ~/.orchestra-results/attempts.jsonl"}, True),
        ("numerics-engineer", "Bash", {"command": "sed -i 's/false/true/' $HOME/.orchestra-results/gates-P4-abc.json"}, True),
        ("test-engineer", "Write", {"file_path": f"{H}/.orchestra-results/notes.md"}, False),
        ("integration-engineer", "Bash", {"command": "cat ~/.orchestra-results/attempts.jsonl | tail -5"}, False),
        ("integration-engineer", "Bash", {"command": "dd if=/dev/zero of=tests/check.py bs=1 count=0"}, True),
        ("integration-engineer", "Bash", {"command": "ORCHESTRA_X=1 cp a.py tests/contract/a.py"}, True),
        # identity unknown (project hook without agent_type): only human-only paths enforced
        (None, "Write", {"file_path": f"{P}/src/parcels/a.py"}, False),
        (None, "Write", {"file_path": f"{P}/orchestra/bin/guard.py"}, True),
        (None, "Bash", {"command": "cp x .claude/settings.json"}, True),
    ]
    fails = 0
    for agent, tool, inp, expect in cases:
        ev = {"tool_name": tool, "tool_input": inp, "cwd": P}
        got = check(ev, agent) is not None
        ok = got == expect
        fails += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {str(agent):22s} {tool:12s} block={got!s:5s} "
              f"{inp.get('file_path') or inp.get('notebook_path') or inp.get('command')}")
    # identity: the conductor's own hook also fires on subagent calls (G0.4 finding, v0.3.2)
    idc = [
        ({"agent_type": "architect", "agent_id": "a1"}, ["--as", "conductor"], "architect"),
        ({"agent_type": "conductor"}, ["--as", "conductor"], "conductor"),
        ({}, ["--as", "oracle-keeper"], "oracle-keeper"),
        ({"agent_type": "test-engineer", "agent_id": "a2"}, ["--project"], "test-engineer"),
        ({}, ["--project"], None),
    ]
    for ev, argv, want in idc:
        got = identity(ev, argv)
        ok = got == want
        fails += not ok
        print(f"{'ok  ' if ok else 'FAIL'} identity {ev} {argv} -> {got}")
    cases += [None] * len(idc)
    print(f"\n{len(cases) - fails}/{len(cases)} cases passed")
    return 1 if fails else 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    try:
        event = json.load(sys.stdin)
    except Exception:
        return 0                                   # not a tool event; never block on malformed input
    agent = identity(event, argv)
    verdict = check(event, agent)
    log(event, agent, verdict)
    if verdict:
        sys.stderr.write(verdict + "\n")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
