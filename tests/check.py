#!/usr/bin/env python3
"""check.py: the one entry point for tests and gates (ORCHESTRA.md sections 5 and 7).

Skeleton installed at bootstrap; owned by the test-engineer from Phase 0 on. Always run it
through the wrapper, so the right checkout and environment are used:

  orchestra/bin/run python tests/check.py suite <name> [--task P1-T2] [--budget 5] [--gpu] [-k EXPR]
  orchestra/bin/run python tests/check.py gates P1

suite   Runs tests/contract/<name>/ with pytest. Holds the machine lock (shared) and, with --gpu,
        the GPU lock (exclusive). Writes ~/.orchestra-results/<name>/<time>-<commit>-<branch>.json and logs
        the run to ~/.orchestra-results/attempts.jsonl. With --task, counts failed runs per failure signature and
        exits 3 once the budget is spent ("ATTEMPT BUDGET EXHAUSTED": stop and write a diagnosis).
gates   Reads orchestra/contracts/gates.yaml and decides every pass/fail (P) gate of a phase from
        the latest results at the current commit, re-running suites that have none. Report (R)
        gates are listed for the conductor to judge. Writes ~/.orchestra-results/gates-<phase>-<commit>.json.

Evidence hygiene (P0-T1, architect report r1 issue 8, D-009): every results JSON records the -k expression
("kexpr"), ORCHESTRA_P0_DATASET ("dataset_env", "dataset") and the lock wait ("lock_wait_s"). `gates` only accepts a
results file made without -k, with the default dataset (peru) and at the current commit/branch/dirty state; otherwise
it re-runs the suite (without -k and without ORCHESTRA_P0_DATASET). Tests may add per-test properties (tolerance
statistics, skip reasons) through the sidecar "<results file>.extra" written by tests/contract/conftest.py; they are
merged into the results JSON under "extra".

Results always go to ~/.orchestra-results/ (override: $ORCHESTRA_RESULTS), outside every checkout, so the
conductor sees runs from the main checkout and every worktree in one place.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(os.environ.get("ORCHESTRA_WORKTREE", Path(__file__).resolve().parents[1]))
MAIN = Path(os.environ.get("ORCHESTRA_MAIN", HERE))
RESULTS = Path(os.environ.get("ORCHESTRA_RESULTS", Path.home() / ".orchestra-results"))
BIN = HERE / "orchestra" / "bin"
sys.path.insert(0, str(BIN))
from lock import held  # noqa: E402


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=HERE, capture_output=True, text=True).stdout.strip()


def commit_info() -> tuple[str, str, bool]:
    commit = git("rev-parse", "--short=10", "HEAD") or "nocommit"
    branch = (git("rev-parse", "--abbrev-ref", "HEAD") or "detached").replace("/", "_")
    dirty = bool(git("status", "--porcelain", "--untracked-files=no"))
    return commit, branch, dirty


DEFAULT_DATASET = "peru"


def run_suite(name: str, gpu: bool, kexpr: str | None, drop_env: tuple[str, ...] = ()) -> tuple[Path, dict, float]:
    target = HERE / "tests" / "contract" / name
    if not target.exists():
        target = HERE / "tests" / "contract" / f"{name}.py"
    if not target.exists():
        sys.exit(f"check.py: no suite tests/contract/{name}[/.py]")
    commit, branch, dirty = commit_info()
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    out = RESULTS / name / f"{stamp}-{commit}{'-dirty' if dirty else ''}-{branch}.json"
    env = {k: v for k, v in os.environ.items() if k not in drop_env}
    env.update(ORCHESTRA_RESULTS_FILE=str(out),
               PYTHONPATH=f"{BIN}{os.pathsep}{os.environ.get('PYTHONPATH', '')}")
    # The contract suites need no third-party pytest plugin; autoloading the environment's (anyio, hypothesis, nbval,
    # cov, html, timeout, zarr.testing) costs 10-20 s per run on this machine (slow /mnt/t), against G0.1's 60 s limit.
    env.setdefault("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")
    cmd = [sys.executable, "-m", "pytest", str(target), "-p", "pytest_results", "-q", "-rfEs"]
    if kexpr:
        cmd += ["-k", kexpr]
    t0 = time.time()
    lock_wait = 0.0
    t = time.time()
    with held("machine", exclusive=False):
        lock_wait += time.time() - t
        if gpu:
            t = time.time()
            with held("gpu"):
                lock_wait += time.time() - t
                rc = subprocess.call(cmd, cwd=HERE, env=env)
        else:
            rc = subprocess.call(cmd, cwd=HERE, env=env)
    elapsed = time.time() - t0
    data = json.loads(out.read_text()) if out.exists() else {"exitstatus": rc, "tests": []}
    extra = Path(str(out) + ".extra")
    if extra.exists():
        try:
            data["extra"] = json.loads(extra.read_text())
        except ValueError:
            data["extra"] = {"<unreadable sidecar>": extra.read_text()[:2000]}
        extra.unlink()
    dataset_env = env.get("ORCHESTRA_P0_DATASET")
    data.update({"suite": name, "commit": commit, "branch": branch, "dirty": dirty,
                 "gpu": gpu, "elapsed_s": round(elapsed, 2), "lock_wait_s": round(lock_wait, 3),
                 "kexpr": kexpr, "dataset_env": dataset_env, "dataset": dataset_env or DEFAULT_DATASET,
                 "time_utc": stamp})
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=1))
    return out, data, elapsed


def log_attempt(task: str, suite: str, data: dict, budget: int) -> int:
    failing = sorted(t["nodeid"] for t in data["tests"] if t["outcome"] in ("failed", "error"))
    if data["exitstatus"] not in (0, 5) and not failing:
        failing = [f"<pytest exit {data['exitstatus']}>"]
    signature = hashlib.sha1("\n".join(failing).encode()).hexdigest()[:12] if failing else None
    RESULTS.mkdir(parents=True, exist_ok=True)
    log = RESULTS / "attempts.jsonl"
    rec = {"time_utc": data["time_utc"], "task": task, "suite": suite, "commit": data["commit"],
           "branch": data["branch"], "passed": not failing, "signature": signature, "failing": failing}
    with open(log, "a") as f:
        f.write(json.dumps(rec) + "\n")
    if not failing:
        return 0
    same = sum(1 for line in log.read_text().splitlines()
               if (r := json.loads(line))["task"] == task and r["signature"] == signature)
    print(f"[check] task {task}: failure signature {signature} seen {same}/{budget} times")
    if same >= budget:
        print("[check] ATTEMPT BUDGET EXHAUSTED: stop, write a diagnosis in your task report")
        return 3
    return 0


def latest(suite: str, commit: str, branch: str, dirty: bool | None = None) -> dict | None:
    """Newest results of `suite` usable as gate evidence: same commit, branch and dirty state, made without -k
    and with the default dataset. Anything else (a -k run, a test-piece run, an older commit) is ignored."""
    d = RESULTS / suite
    if not d.exists():
        return None
    for p in sorted(d.glob("*.json"), reverse=True):
        try:
            r = json.loads(p.read_text())
        except ValueError:
            continue
        if r.get("commit") != commit or r.get("branch") != branch:
            continue
        if dirty is not None and bool(r.get("dirty")) != dirty:
            continue
        if r.get("kexpr"):
            continue
        if "kexpr" not in r or "dataset" not in r or r["dataset"] != DEFAULT_DATASET:
            continue                                  # older files lack the fields: not trusted as evidence
        return r
    return None


def gates(phase: str) -> int:
    try:
        import yaml
    except ImportError:
        sys.exit("check.py gates needs pyyaml in the pixi environment")
    spec = yaml.safe_load((HERE / "orchestra" / "contracts" / "gates.yaml").read_text()) or {}
    phase_gates = spec.get(phase)
    if not phase_gates:
        sys.exit(f"check.py: no gates for {phase} in orchestra/contracts/gates.yaml")
    commit, branch, dirty = commit_info()
    if dirty:
        print("[gates] WARNING: working tree has uncommitted changes; gate results are not reproducible")
    rows, all_pass = [], True
    for gid, g in phase_gates.items():
        kind = g.get("kind", "P")
        if kind == "R":
            rows.append({"gate": gid, "kind": "R", "result": "REPORT", "evidence": g.get("report", "")})
            continue
        res = latest(g["suite"], commit, branch, dirty)
        if res is None:
            _, res, _ = run_suite(g["suite"], bool(g.get("gpu")), None, drop_env=("ORCHESTRA_P0_DATASET",))
        wanted = g.get("tests", "all")
        tests = res["tests"]
        if wanted != "all":
            tests = [t for t in tests if any(t["nodeid"].startswith(w) for w in wanted)]
            missing = [w for w in wanted if not any(t["nodeid"].startswith(w) for t in res["tests"])]
        else:
            missing = [] if tests else ["<no tests ran>"]
        bad = [t["nodeid"] for t in tests if t["outcome"] not in ("passed", "xfail")]
        ok = not bad and not missing and (wanted != "all" or res["exitstatus"] == 0)
        all_pass &= ok
        rows.append({"gate": gid, "kind": "P", "result": "PASS" if ok else "FAIL",
                     "evidence": f"{g['suite']} @ {commit}", "failing": bad, "missing": missing})
    RESULTS.mkdir(parents=True, exist_ok=True)
    out = RESULTS / f"gates-{phase}-{commit}.json"
    out.write_text(json.dumps({"phase": phase, "commit": commit, "branch": branch, "dirty": dirty,
                               "gates": rows}, indent=1))
    for r in rows:
        extra = f"  failing={r['failing']} missing={r['missing']}" if r.get("failing") or r.get("missing") else ""
        print(f"{r['gate']:7s} {r['kind']}  {r['result']:7s} {r['evidence']}{extra}")
    print(f"[gates] {phase}: {'all pass/fail gates PASS' if all_pass else 'FAIL'}; written {out}")
    return 0 if all_pass else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("suite")
    s.add_argument("name")
    s.add_argument("--task")
    s.add_argument("--budget", type=int, default=5)
    s.add_argument("--gpu", action="store_true")
    s.add_argument("-k", dest="kexpr")
    g = sub.add_parser("gates")
    g.add_argument("phase")
    a = ap.parse_args()
    if a.cmd == "gates":
        return gates(a.phase)
    out, data, elapsed = run_suite(a.name, a.gpu, a.kexpr)
    n = len(data["tests"])
    npass = sum(t["outcome"] == "passed" for t in data["tests"])
    print(f"[check] suite {a.name}: {npass}/{n} passed in {elapsed:.1f} s -> {out}")
    rc = 0 if data["exitstatus"] in (0, 5) else 1
    if a.task:
        budget_rc = log_attempt(a.task, a.name, data, a.budget)
        rc = budget_rc or rc
    return rc


if __name__ == "__main__":
    sys.exit(main())
