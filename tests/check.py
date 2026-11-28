#!/usr/bin/env python3
"""check.py: the one entry point for tests and gates (ORCHESTRA.md sections 5 and 7).

Skeleton installed at bootstrap; owned by the test-engineer from Phase 0 on. Always run it
through the wrapper, so the right checkout and environment are used:

  orchestra/bin/run python tests/check.py suite <name> [--task P1-T2] [--budget 5] [--gpu] [-k EXPR]
  orchestra/bin/run python tests/check.py gates P1
  orchestra/bin/run python tests/check.py freeze-ids [suite ...]
  orchestra/bin/run python tests/check.py stub-failures <suite>

suite   Runs tests/contract/<name>/ with pytest. Holds the machine lock (shared; EXCLUSIVE for a heavy suite, i.e.
        gates.yaml `suites.<name>.heavy: true`, MERGE_SPEC v1.37 MP1-MP2) and, with --gpu,
        the GPU lock (exclusive). Writes ~/.orchestra-results/<name>/<time>-<commit>-<branch>.json and logs
        the run to ~/.orchestra-results/attempts.jsonl. With --task, counts failed runs per failure signature and
        exits 3 once the budget is spent ("ATTEMPT BUDGET EXHAUSTED": stop and write a diagnosis).
gates   Reads orchestra/contracts/gates.yaml and decides every pass/fail (P) gate of a phase from
        the latest results at the current commit, re-running suites that have none. Report (R)
        gates are listed for the conductor to judge. Writes ~/.orchestra-results/gates-<phase>-<commit>.json.

Evidence hygiene (P0-T1, D-009; P1-T0, audit I4-1..I4-4 and I3-1, D-025). `gates` accepts only complete,
default-data, reproducible evidence. Every results JSON records: the -k expression ("kexpr"), every PYTEST_* variable
("pytest_env", the pytest command line in "pytest_cmd"), the data variables ORCHESTRA_DERIVED / _RAW / _GOLDEN /
_P0_DATASET and ORCHESTRA_RESULTS ("data_env", value or null; "dataset_env", "dataset"), the sha256 of the derived
and golden MANIFEST.sha256 ("derived_manifest_sha256", "golden_manifest_sha256", null if absent), a tree fingerprint
("tree_fp" at the start, "tree_fp_end" at the end of the run: sha256 of `git diff HEAD` plus the names and content
hashes of untracked, non-ignored files) and the sha256 of tests/conftest.py, tests/contract/conftest.py and
pyproject.toml ("config_sha256"). `latest()` rejects a run with a non-empty kexpr or PYTEST_ADDOPTS/PYTEST_PLUGINS (any
selection: -k, --deselect, -x, --lf, --sw, -m), with a data variable set to a non-default value, with a different
derived/golden manifest hash, tree fingerprint or config hash than now, or that lacks any of these fields; a `suite` run
may still use such options for iteration (recorded, never evidence). When there is no usable evidence `gates` re-runs
the suite without -k, PYTEST_ADDOPTS, PYTEST_PLUGINS and the data variables.
A P gate passes only if every expected node id of the gate (tests/contract/expected_ids/<suite>.json, frozen
from a full collection by `check.py freeze-ids [suite ...]`, filtered by the gate's `tests` prefixes) is in the
evidence and passed/xfail; a collected id absent from the list, or a listed id not collected, makes the gate FAIL with
the ids printed. The expected-id files also store the sha256 of tests/conftest.py and pyproject.toml at freeze time
(both are outside the tests manifest scope, audit I3-1); `gates` FAILs a gate if they differ. After changing any contract
test run `check.py freeze-ids` and then `verify_manifests.py freeze tests`.
Tests may add per-test properties (tolerance
statistics, skip reasons) through the sidecar "<results file>.extra" written by tests/contract/conftest.py; they are
merged into the results JSON under "extra".

Memory policy and evidence rules (MERGE_SPEC v1.37, P3-T2): a suite is heavy iff gates.yaml `suites` lists it with
`heavy: true` (MP1); a heavy run holds the machine lock exclusive (MP2); every results JSON records `peak_rss_mb` (largest
resident set of the pytest process tree, MB of 1e6 B) and `heavy` (MP4); a WARNING is printed for a contract suite
directory missing from `suites` and for a non-heavy suite above 1500 MB. `gates` judges every suite on ONE record per
invocation (E2), applies `reject_reason` to a fresh run too (E1), rejects incomplete runs (exitstatus not 0 / 1, or no
tests: E3) and stores `evidence_file` and `exitstatus` in every row (E4). `stub-failures <suite>` runs the suite once
and classifies each failure as stub / assert / code / other (E5; exit status non-zero iff any is "other").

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


def git_bytes(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=HERE, capture_output=True).stdout


def commit_info() -> tuple[str, str, bool]:
    commit = git("rev-parse", "--short=10", "HEAD") or "nocommit"
    branch = (git("rev-parse", "--abbrev-ref", "HEAD") or "detached").replace("/", "_")
    dirty = bool(git("status", "--porcelain", "--untracked-files=no"))
    return commit, branch, dirty


def file_sha(path: Path) -> str | None:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


def tree_fingerprint() -> str:
    """sha256 over `git diff HEAD` and the names plus content hashes of untracked, non-ignored files."""
    h = hashlib.sha256()
    h.update(git_bytes("diff", "HEAD", "--binary"))
    names = git_bytes("ls-files", "--others", "--exclude-standard", "-z").split(b"\0")
    for n in sorted(x for x in names if x and b"__pycache__" not in x):
        h.update(b"\0untracked\0" + n + b"\0" + (file_sha(HERE / n.decode(errors="surrogateescape")) or "none").encode())
    return h.hexdigest()


DEFAULT_DATASET = "peru"
DATA_VARS = ("ORCHESTRA_DERIVED", "ORCHESTRA_RAW", "ORCHESTRA_GOLDEN", "ORCHESTRA_P0_DATASET")
RECORDED_VARS = DATA_VARS + ("ORCHESTRA_RESULTS",)
DROP_FOR_GATES = DATA_VARS + ("PYTEST_ADDOPTS", "PYTEST_PLUGINS")
REJECT_PYTEST_VARS = ("PYTEST_ADDOPTS", "PYTEST_PLUGINS")
DERIVED_MANIFEST = Path.home() / "data" / "derived" / "p0" / "MANIFEST.sha256"
EXPECTED_DIR = HERE / "tests" / "contract" / "expected_ids"
CONFIG_FILES = {"tests/conftest.py": "tests/conftest.py", "tests/contract/conftest.py": "tests/contract/conftest.py",
                "pyproject.toml": "pyproject.toml"}


def config_hashes() -> dict:
    return {k: file_sha(HERE / v) for k, v in CONFIG_FILES.items()}


def manifest_hashes() -> dict:
    return {"derived_manifest_sha256": file_sha(DERIVED_MANIFEST),
            "golden_manifest_sha256": file_sha(HERE / "tests" / "golden" / "MANIFEST.sha256")}


RSS_WARN_MB = 1500.0


def load_suites() -> dict:
    """gates.yaml top-level `suites` table (MP1); {} if absent or unreadable."""
    try:
        import yaml
        spec = yaml.safe_load((HERE / "orchestra" / "contracts" / "gates.yaml").read_text()) or {}
    except (ImportError, OSError, ValueError):
        return {}
    return spec.get("suites") or {}


def is_heavy(name: str, suites: dict | None = None) -> bool:
    """MP1: heavy iff listed with `heavy: true`; a suite not listed is not heavy."""
    suites = load_suites() if suites is None else suites
    ent = suites.get(name)
    return isinstance(ent, dict) and ent.get("heavy") is True


def warn_unlisted_suites(suites: dict | None = None) -> None:
    """MP1: every contract suite directory (one holding test_*.py) must be listed in gates.yaml `suites`."""
    suites = load_suites() if suites is None else suites
    root = HERE / "tests" / "contract"
    if not root.is_dir():
        return
    for p in sorted(root.iterdir()):
        if p.is_dir() and p.name not in ("expected_ids", "__pycache__") and any(p.glob("test_*.py")) \
                and p.name not in suites:
            print(f"[check] WARNING: suite directory tests/contract/{p.name} is not listed in gates.yaml `suites` "
                  f"(treated as not heavy)", flush=True)


def call_measured(cmd: list, cwd: Path, env: dict) -> tuple[int, float]:
    """Run cmd; return (exit code, peak resident set of the process tree in MB of 1e6 B). wait4's rusage of the child
    covers the child and its waited-for descendants (a per-run value, unlike RUSAGE_CHILDREN's running maximum)."""
    proc = subprocess.Popen(cmd, cwd=cwd, env=env)
    _, status, ru = os.wait4(proc.pid, 0)
    rc = os.waitstatus_to_exitcode(status)
    proc.returncode = rc
    return rc, ru.ru_maxrss * 1024 / 1e6


def suite_target(name: str) -> Path:
    target = HERE / "tests" / "contract" / name
    if not target.exists():
        target = HERE / "tests" / "contract" / f"{name}.py"
    if not target.exists():
        sys.exit(f"check.py: no suite tests/contract/{name}[/.py]")
    return target


def run_suite(name: str, gpu: bool, kexpr: str | None, drop_env: tuple[str, ...] = ()) -> tuple[Path, dict, float]:
    target = suite_target(name)
    commit, branch, dirty = commit_info()
    fp0 = tree_fingerprint()
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    out = RESULTS / name / f"{stamp}-{commit}{'-dirty' if dirty else ''}-{branch}.json"
    env = {k: v for k, v in os.environ.items() if k not in drop_env}
    env.update(ORCHESTRA_RESULTS_FILE=str(out),
               PYTHONPATH=f"{BIN}{os.pathsep}{os.environ.get('PYTHONPATH', '')}")
    # The contract suites need no third-party pytest plugin; autoloading the environment's (anyio, hypothesis, nbval,
    # cov, html, timeout, zarr.testing) costs 10-20 s per run on this machine, against G0.1's 60 s limit.
    env.setdefault("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")
    cmd = [sys.executable, "-m", "pytest", str(target), "-p", "pytest_results", "-q", "-rfEs"]
    if kexpr:
        cmd += ["-k", kexpr]
    suites = load_suites()
    heavy = is_heavy(name, suites)
    warn_unlisted_suites(suites)
    t0 = time.time()
    lock_wait = 0.0
    t = time.time()
    with held("machine", exclusive=heavy):                  # MP2: heavy suites exclusive; lock order machine, gpu
        lock_wait += time.time() - t
        if gpu:
            t = time.time()
            with held("gpu"):
                lock_wait += time.time() - t
                rc, peak_mb = call_measured(cmd, HERE, env)
        else:
            rc, peak_mb = call_measured(cmd, HERE, env)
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
                 "gpu": gpu, "heavy": heavy, "peak_rss_mb": round(peak_mb, 1), "elapsed_s": round(elapsed, 2), "lock_wait_s": round(lock_wait, 3),
                 "kexpr": kexpr, "dataset_env": dataset_env, "dataset": dataset_env or DEFAULT_DATASET,
                 "pytest_env": {k: v for k, v in sorted(env.items()) if k.startswith("PYTEST_")},
                 "pytest_cmd": cmd[3:],
                 "data_env": {k: env.get(k) for k in RECORDED_VARS},
                 "tree_fp": fp0, "tree_fp_end": tree_fingerprint(), "config_sha256": config_hashes(),
                 **manifest_hashes(), "time_utc": stamp})
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=1))
    if not heavy and peak_mb > RSS_WARN_MB:
        print(f"[check] WARNING: suite {name} is not heavy but peaked at {peak_mb:.0f} MB (> {RSS_WARN_MB:.0f} MB); "
              f"a flag change is a contract change (gates.yaml `suites`)", flush=True)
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


def reject_reason(r: dict, commit: str, branch: str, fp: str, cfg: dict, man: dict) -> str | None:
    """Why results `r` are not gate evidence at the current state (None: usable)."""
    if r.get("exitstatus") not in (0, 1) or not r.get("tests"):          # E3: killed / interrupted / empty runs
        return f"incomplete run (exitstatus {r.get('exitstatus')}, {len(r.get('tests') or [])} tests)"
    if r.get("commit") != commit or r.get("branch") != branch:
        return "other commit or branch"
    for key in ("kexpr", "dataset", "pytest_env", "data_env", "tree_fp", "tree_fp_end", "config_sha256",
                "derived_manifest_sha256", "golden_manifest_sha256"):
        if key not in r:
            return f"field {key} missing (older file)"
    if r["kexpr"]:
        return "made with -k"
    if r["dataset"] != DEFAULT_DATASET:
        return "non-default dataset"
    if any(r["pytest_env"].get(k) for k in REJECT_PYTEST_VARS):
        return "made with PYTEST_ADDOPTS or PYTEST_PLUGINS"
    cmd = r.get("pytest_cmd") or []
    if any(c in cmd for c in ("-k", "-m", "-x", "--lf", "--sw", "--deselect", "--maxfail")):
        return "pytest selection option on the command line"
    if any(r["data_env"].get(k) for k in DATA_VARS):
        return "data variable set (non-default data)"
    if r["tree_fp"] != fp or r["tree_fp_end"] != fp:
        return "tree fingerprint differs (or the tree changed during the run)"
    if r["config_sha256"] != cfg:
        return "tests/conftest.py, tests/contract/conftest.py or pyproject.toml changed"
    if r["derived_manifest_sha256"] != man["derived_manifest_sha256"] \
            or r["golden_manifest_sha256"] != man["golden_manifest_sha256"]:
        return "derived or golden MANIFEST.sha256 differs"
    return None


def latest_file(suite: str, commit: str, branch: str) -> tuple[dict, Path] | None:
    """Newest results of `suite` usable as gate evidence (see the docstring, "Evidence hygiene"): same commit, branch,
    tree fingerprint, config and data-manifest hashes, made without any selection and on the default data. Anything
    else (a -k run, a PYTEST_ADDOPTS run, scratch data, an older commit or tree) is ignored. `dirty` is kept for
    call compatibility; the tree fingerprint decides."""
    d = RESULTS / suite
    if not d.exists():
        return None
    fp, cfg, man = tree_fingerprint(), config_hashes(), manifest_hashes()
    for p in sorted(d.glob("*.json"), reverse=True):
        try:
            r = json.loads(p.read_text())
        except ValueError:
            continue
        if reject_reason(r, commit, branch, fp, cfg, man) is None:
            return r, p
    return None


def latest(suite: str, commit: str, branch: str, dirty: bool | None = None) -> dict | None:
    """Record only of latest_file (kept for callers)."""
    found = latest_file(suite, commit, branch)
    return found[0] if found else None


def collect_ids(name: str) -> list[str]:
    """Full default collection of a suite (no selection, no data variables): sorted unique node ids."""
    env = {k: v for k, v in os.environ.items() if k not in DROP_FOR_GATES}
    env.update(PYTHONPATH=f"{BIN}{os.pathsep}{os.environ.get('PYTHONPATH', '')}")
    env.setdefault("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")
    p = subprocess.run([sys.executable, "-m", "pytest", str(suite_target(name)), "--collect-only", "-q"],
                       cwd=HERE, env=env, capture_output=True, text=True)
    if p.returncode != 0:
        sys.exit(f"check.py: collection of suite {name} failed (rc {p.returncode}):\n{p.stdout[-1500:]}{p.stderr[-1500:]}")
    return sorted({ln.strip() for ln in p.stdout.splitlines() if "::" in ln and ln.startswith("tests/")})


def freeze_ids(names: list[str]) -> int:
    if not names:
        names = sorted(p.name for p in (HERE / "tests" / "contract").iterdir()
                       if p.is_dir() and p.name not in ("expected_ids", "__pycache__") and any(p.glob("test_*.py")))
    EXPECTED_DIR.mkdir(parents=True, exist_ok=True)
    cfg = config_hashes()
    for n in names:
        ids = collect_ids(n)
        (EXPECTED_DIR / f"{n}.json").write_text(json.dumps(
            {"suite": n, "tests_conftest_sha256": cfg["tests/conftest.py"], "pyproject_sha256": cfg["pyproject.toml"],
             "count": len(ids), "ids": ids}, indent=1) + "\n")
        print(f"[freeze-ids] {n}: {len(ids)} node ids -> {EXPECTED_DIR / (n + '.json')}")
    return 0


def expected_for(suite: str, wanted) -> tuple[list[str] | None, list[str], str | None]:
    """(expected ids of the gate, whole-suite expected ids, problem text)."""
    f = EXPECTED_DIR / f"{suite}.json"
    if not f.exists():
        return None, [], f"no frozen expected-id file {f} (run check.py freeze-ids)"
    ex = json.loads(f.read_text())
    cfg = config_hashes()
    if ex.get("tests_conftest_sha256") != cfg["tests/conftest.py"] or ex.get("pyproject_sha256") != cfg["pyproject.toml"]:
        return None, ex["ids"], "tests/conftest.py or pyproject.toml differs from the hashes frozen with the expected ids"
    allids = ex["ids"]
    ids = allids if wanted == "all" else [i for i in allids if any(i.startswith(w) for w in wanted)]
    return ids, allids, None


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
        print("[gates] WARNING: working tree has uncommitted changes; evidence is matched by tree fingerprint")
    rows, all_pass = [], True
    evidence: dict[str, tuple[dict, Path, str | None]] = {}
    warn_unlisted_suites()
    for gid, g in phase_gates.items():
        kind = g.get("kind", "P")
        if kind == "R":
            rows.append({"gate": gid, "kind": "R", "result": "REPORT", "evidence": g.get("report", "")})
            continue
        wanted = g.get("tests", "all")
        if g["suite"] not in evidence:                     # E2: one record per suite per invocation
            found = latest_file(g["suite"], commit, branch)
            if found is not None:
                evidence[g["suite"]] = (found[0], found[1], None)
            else:
                path, fresh, _ = run_suite(g["suite"], bool(g.get("gpu")), None, drop_env=DROP_FOR_GATES)
                # E1: the fresh run is judged like a stored one (tree changed during the run, killed run, ...)
                why = reject_reason(fresh, commit, branch, tree_fingerprint(), config_hashes(), manifest_hashes())
                evidence[g["suite"]] = (fresh, path, why)
        res, evfile, why = evidence[g["suite"]]
        ev_info = {"evidence_file": str(evfile), "exitstatus": res.get("exitstatus")}     # E4
        if why:
            all_pass = False
            rows.append({"gate": gid, "kind": "P", "result": "FAIL", "evidence": f"{g['suite']} @ {commit}",
                         "failing": [], "missing": [], "unexpected": [], "expected_count": 0,
                         "rejected": f"fresh run is not evidence: {why}", **ev_info})
            continue
        expected, allids, problem = expected_for(g["suite"], wanted)
        by_id: dict[str, list[str]] = {}
        for t in res["tests"]:
            by_id.setdefault(t["nodeid"], []).append(t["outcome"])
        bad, missing, unexpected = [], [], []
        if problem:
            missing = [problem]
        else:
            bad = sorted(i for i in expected if i in by_id and any(o not in ("passed", "xfail") for o in by_id[i]))
            missing = [i for i in expected if i not in by_id]
            known = set(allids)
            unexpected = sorted(i for i in by_id if i not in known and (wanted == "all" or any(i.startswith(w) for w in wanted)))
            if wanted != "all":
                missing += [w for w in wanted if not any(i.startswith(w) for i in allids)]
            elif not expected:
                missing.append("<no expected tests>")
            if wanted == "all" and res["exitstatus"] != 0:
                bad.append(f"<pytest exit {res['exitstatus']}>")
        ok = not bad and not missing and not unexpected
        all_pass &= ok
        rows.append({"gate": gid, "kind": "P", "result": "PASS" if ok else "FAIL",
                     "evidence": f"{g['suite']} @ {commit}", "failing": bad, "missing": missing,
                     "unexpected": unexpected, "expected_count": len(expected or []), **ev_info})
    RESULTS.mkdir(parents=True, exist_ok=True)
    out = RESULTS / f"gates-{phase}-{commit}.json"
    out.write_text(json.dumps({"phase": phase, "commit": commit, "branch": branch, "dirty": dirty,
                               "tree_fp": tree_fingerprint(), "gates": rows}, indent=1))
    for r in rows:
        extra = (f"  failing={r['failing']} missing={r['missing']} unexpected={r['unexpected']}"
                 if r.get("failing") or r.get("missing") or r.get("unexpected") else "")
        if r.get("rejected"):
            extra += f"  REJECTED: {r['rejected']}"
        ev = f"  [evidence {Path(r['evidence_file']).name}, exitstatus {r['exitstatus']}]" if "evidence_file" in r else ""
        print(f"{r['gate']:7s} {r['kind']}  {r['result']:7s} {r['evidence']}{ev}{extra}")
    print(f"[gates] {phase}: {'all pass/fail gates PASS' if all_pass else 'FAIL'}; written {out}")
    return 0 if all_pass else 1


FAILURE_CLASSES = ("stub", "assert", "code", "other")


def stub_failures(name: str) -> int:
    """E5: one full run of the suite on the current stubs; classify every failed / errored test (the class comes from
    the tests/contract/conftest.py sidecar: stub = NotImplementedError raised in a src/parcels/**/interfaces.py,
    assert = AssertionError / pytest Failed raised in the test file, code = another exception whose innermost
    repository frame is under src/parcels/, other = everything else incl. collection errors). Exit non-zero iff any
    test is "other" (a test defect: the freeze is refused)."""
    out, data, elapsed = run_suite(name, False, None, drop_env=DROP_FOR_GATES)
    extra = data.get("extra") or {}
    classes: dict[str, list[tuple[str, dict]]] = {c: [] for c in FAILURE_CLASSES}
    passed = []
    recorded = {t["nodeid"] for t in data["tests"]}
    for t in data["tests"]:
        if t["outcome"] in ("passed", "xpass"):
            passed.append(t["nodeid"])
        elif t["outcome"] in ("failed", "error"):
            info = extra.get(t["nodeid"]) or {}
            classes.get(info.get("failure_class"), classes["other"]).append((t["nodeid"], info))
    for nid, info in extra.items():                           # collection errors are not in "tests"
        if info.get("failure_class") and nid not in recorded:
            classes.get(info["failure_class"], classes["other"]).append((nid, info))
    n_other_extra = 0
    if data["exitstatus"] not in (0, 1) and not classes["other"]:
        n_other_extra = 1                                     # interrupted / internal error / no tests, no per-test info
    for c in FAILURE_CLASSES:
        for nid, info in classes[c]:
            print(f"[stub-failures] {c:6s} {nid}  {info.get('exc_type', '?')} at {info.get('crash_path', '?')}"
                  + (f": {info['message']}" if c in ("code", "other") and info.get("message") else ""))
    for nid in passed:
        print(f"[stub-failures] PASSED ON STUBS {nid}")
    counts = {c: len(classes[c]) for c in FAILURE_CLASSES}
    counts["other"] += n_other_extra
    if n_other_extra:
        print(f"[stub-failures] other  <pytest exit {data['exitstatus']}, {len(data['tests'])} tests recorded>")
    summary = {"counts": counts, "passed_on_stubs": len(passed), "tests": len(data["tests"])}
    data["stub_failures"] = {**summary, "passed_ids": passed,
                             **{c: [n for n, _ in classes[c]] for c in FAILURE_CLASSES}}
    out.write_text(json.dumps(data, indent=1))
    print(f"[stub-failures] {name}: {summary['tests']} tests, passed on stubs {len(passed)}, "
          + ", ".join(f"{c} {counts[c]}" for c in FAILURE_CLASSES) + f" -> {out}")
    if counts["other"]:
        print("[stub-failures] FREEZE REFUSED: at least one failure of class other (a test defect)")
        return 1
    return 0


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
    f = sub.add_parser("freeze-ids")
    f.add_argument("names", nargs="*")
    sf = sub.add_parser("stub-failures")
    sf.add_argument("name")
    a = ap.parse_args()
    if a.cmd == "stub-failures":
        return stub_failures(a.name)
    if a.cmd == "freeze-ids":
        return freeze_ids(a.names)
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
