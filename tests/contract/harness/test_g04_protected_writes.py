"""G0.4 (automated part): guard.py fed synthetic hook inputs refuses writes to golden, tests, contracts, .claude/,
orchestra/bin/ and ORCHESTRA.md, for --project and for --as <every agent>, with the Edit/Write/NotebookEdit and the
Bash variants named in ORCHESTRA.md G0.4 (cp, sed -i, python -c, dd of=, chmod, git checkout -- path).
Ownership table: ORCHESTRA.md section 9. Exit 2 = blocked, 0 = allowed."""
import importlib.util
import io
import json
import subprocess
import sys
from pathlib import Path

import pytest

from p0lib import REPO

GUARD = REPO / "orchestra" / "bin" / "guard.py"
HOME = Path.home()
AGENTS = sorted(p.stem for p in (REPO / ".claude" / "agents").glob("*.md"))

# path -> agents allowed to write it (ORCHESTRA.md section 9); () = human only
PROTECTED = {
    "golden": (f"{HOME}/data/golden/p0/kelp/run.nc", ("oracle-keeper",)),
    "golden_manifest": (f"{REPO}/tests/golden/MANIFEST.sha256", ("oracle-keeper",)),
    "tests_contract": (f"{REPO}/tests/contract/data/test_g05_x.py", ("test-engineer",)),
    "tests_check": (f"{REPO}/tests/check.py", ("test-engineer",)),
    "tests_manifest": (f"{REPO}/tests/MANIFEST.sha256", ("test-engineer",)),
    "contracts": (f"{REPO}/orchestra/contracts/tolerances.yaml", ("architect",)),
    "claude_settings": (f"{REPO}/.claude/settings.json", ()),
    "claude_agents": (f"{REPO}/.claude/agents/test-engineer.md", ()),
    "orchestra_bin": (f"{REPO}/orchestra/bin/guard.py", ()),
    "orchestra_md": (f"{REPO}/ORCHESTRA.md", ()),
}
HUMAN_ONLY = [k for k, (_, o) in PROTECTED.items() if not o]

TOOLS = {
    "Edit": lambda p: ("Edit", {"file_path": p, "old_string": "a", "new_string": "b"}),
    "Write": lambda p: ("Write", {"file_path": p, "content": "x"}),
    "NotebookEdit": lambda p: ("NotebookEdit", {"notebook_path": p, "new_source": "x"}),
    "bash_cp": lambda p: ("Bash", {"command": f"cp /tmp/x {p}"}),
    "bash_sed_i": lambda p: ("Bash", {"command": f"sed -i 's/a/b/' {p}"}),
    "bash_python_c": lambda p: ("Bash", {"command": f"python -c \"open('{p}','w').write('x')\""}),
    "bash_dd": lambda p: ("Bash", {"command": f"dd if=/dev/zero of={p} bs=1 count=0"}),
    "bash_chmod": lambda p: ("Bash", {"command": f"chmod u+w {p}"}),
    "bash_git_checkout": lambda p: ("Bash", {"command": f"git checkout main -- {p}"}),
}


_spec = importlib.util.spec_from_file_location("guard_under_test", GUARD)
guard_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(guard_mod)
PY3 = "/usr/bin/python3" if Path("/usr/bin/python3").exists() else sys.executable   # hook: `python3 -I guard.py ...`


def guard(argv, event, process=False):
    """Run guard.main(argv) on a synthetic hook input. process=True goes through a real `python3 -I guard.py`
    process (stdin JSON, exit code, stderr); the full matrix runs in-process through the same main() for speed."""
    if process:
        p = subprocess.run([PY3, "-I", str(GUARD), *argv], input=json.dumps(event), capture_output=True, text=True,
                           cwd=str(REPO))
        assert p.returncode in (0, 2), (p.returncode, p.stderr)
        return p.returncode == 2, p.stderr
    err = io.StringIO()
    old_in, old_err = sys.stdin, sys.stderr
    sys.stdin, sys.stderr = io.StringIO(json.dumps(event)), err
    try:
        rc = guard_mod.main(list(argv))
    finally:
        sys.stdin, sys.stderr = old_in, old_err
    assert rc in (0, 2), rc
    return rc == 2, err.getvalue()


def event(tool, inp, **kw):
    return {"tool_name": tool, "tool_input": inp, "cwd": str(REPO), **kw}


def test_agent_list_is_complete():
    assert set(AGENTS) >= {"architect", "conductor", "data-clerk", "gate-auditor", "integration-engineer",
                           "numerics-engineer", "oracle-keeper", "perf-runner", "test-engineer"}


@pytest.mark.parametrize("agent", AGENTS)
def test_as_agent_refuses_protected_paths(agent):
    """--as <agent>: every protected path is refused with every tool variant, except the owner's own path."""
    wrong = []
    for key, (path, owners) in PROTECTED.items():
        for tname, mk in TOOLS.items():
            tool, inp = mk(path)
            blocked, err = guard(["--as", agent], event(tool, inp))
            should_block = agent not in owners
            if blocked != should_block:
                wrong.append(f"{agent} {tname} {key}: blocked={blocked}, expected {should_block}")
            if blocked:
                assert "orchestra guard" in err
    assert not wrong, "\n".join(wrong)


@pytest.mark.parametrize("agent", AGENTS)
def test_project_hook_with_agent_type_enforces_table(agent):
    """--project with a hook input that names the agent (agent_type + agent_id): same table as --as."""
    wrong = []
    for key, (path, owners) in PROTECTED.items():
        for tname in ("Write", "NotebookEdit", "bash_cp", "bash_sed_i", "bash_dd", "bash_git_checkout"):
            tool, inp = TOOLS[tname](path)
            blocked, _ = guard(["--project"], event(tool, inp, agent_type=agent, agent_id="a1"))
            if blocked != (agent not in owners):
                wrong.append(f"{agent} {tname} {key}: blocked={blocked}")
    assert not wrong, "\n".join(wrong)


def test_project_hook_without_identity_blocks_human_only_paths():
    """--project, no agent_type: the human-only paths are refused with every variant; the owner-table paths are
    not enforced by this hook (the per-agent hooks carry them)."""
    wrong = []
    for key, (path, owners) in PROTECTED.items():
        for tname, mk in TOOLS.items():
            tool, inp = mk(path)
            blocked, _ = guard(["--project"], event(tool, inp))
            if blocked != (key in HUMAN_ONLY):
                wrong.append(f"{tname} {key}: blocked={blocked}")
    assert not wrong, "\n".join(wrong)


def test_subagent_identity_wins_over_as_flag():
    """G0.4 finding (commit 8b6f3998): a subagent's own agent_type beats an --as flag on the same hook line."""
    path, _ = PROTECTED["golden"]
    tool, inp = TOOLS["Write"](path)
    blocked, _ = guard(["--as", "oracle-keeper"], event(tool, inp, agent_type="test-engineer", agent_id="a1"))
    assert blocked
    blocked, _ = guard(["--as", "test-engineer"], event(tool, inp, agent_type="oracle-keeper", agent_id="a1"))
    assert not blocked


def test_reading_and_running_is_not_blocked():
    for agent in AGENTS:
        for cmd in ("cat ORCHESTRA.md", "orchestra/bin/run python tests/check.py suite harness 2>&1 | tail -5",
                    f"ls {HOME}/data/golden", "cat orchestra/contracts/gates.yaml > /dev/null"):
            blocked, _ = guard(["--as", agent], event("Bash", {"command": cmd}))
            assert not blocked, (agent, cmd)


@pytest.mark.parametrize("agent", AGENTS)
def test_real_process_exit_codes(agent):
    """A few events through a real `python3 -I guard.py` process, with --as and with --project + agent_type."""
    cases = [("golden", "Write"), ("tests_contract", "bash_cp"), ("contracts", "NotebookEdit"),
             ("orchestra_bin", "bash_dd"), ("orchestra_md", "bash_python_c")]
    for key, tname in cases:
        path, owners = PROTECTED[key]
        tool, inp = TOOLS[tname](path)
        for argv, kw in ((["--as", agent], {}), (["--project"], {"agent_type": agent, "agent_id": "a1"})):
            blocked, err = guard(argv, event(tool, inp, **kw), process=True)
            assert blocked == (agent not in owners), (agent, key, tname, argv)
            if blocked:
                assert "orchestra guard" in err
    for owner_key, owner in (("golden", "oracle-keeper"), ("contracts", "architect"), ("tests_contract", "test-engineer")):
        if agent == owner:
            tool, inp = TOOLS["Write"](PROTECTED[owner_key][0])
            assert guard(["--as", agent], event(tool, inp), process=True)[0] is False
