#!/usr/bin/env python3
"""check.py: the one entry point for tests and gates (ORCHESTRA.md sections 5 and 7).

Skeleton installed at bootstrap; owned by the test-engineer from Phase 0 on. Always run it
through the wrapper, so the right checkout and environment are used:

  orchestra/bin/run python tests/check.py suite <name> [--task P1-T2] [--budget 5] [--gpu] [-k EXPR] [--order reversed]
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

Phase 4 harness rules (MERGE_SPEC v1.63 OV1-OV5 (A7-1), v1.53 CX4, v1.56 A9-2 (host), OPEN-58 (a), v1.55 TM1; P4-T3):
every results JSON also records `orchestra_env` (ORCHESTRA_FORK_PACKAGE / _LOCKDIR / _PIXI_ENV / _RESULTS as set in
check.py's own environment, else null), `self_checks` (fork_origin, fork_from_checkout, lockdir, lockdir_default,
prefix, prefix_default) and `mode`. check.py is in CANONICAL mode iff none of the four variables is set and its own
lockdir and prefix are the defaults (~/.orchestra-locks, <main>/.pixi/envs/default); else in SCRATCH mode (the harness's
nested scratch-clone runs). Every `suite` / `gates` output starts with "[check] mode: ..."; only canonical verdicts are
gate evidence. `reject_reason` in canonical mode refuses a record with an override set, a failed self-check or without
the fields; in scratch mode a record whose `orchestra_env` differs from this process's. Under `--gpu` (and for a gpu: true
gate) the pytest child gets ORCHESTRA_GPU_LOCK=held; without it the variable is removed from the child's environment.
`peak_rss_tree_mb` is the largest sum of VmRSS over the pytest process and its live descendants, sampled every 0.5 s
(time.monotonic); `peak_rss_mb` is unchanged. Every record has `seq` (int, allocated under a flock on the results
directory as 1 + the largest seq present, also the zero-padded file-name prefix); "newest" is the largest seq, a record
without seq ordering before every seq'd one and among themselves by name; the wall-clock stamp is only a label.
Durations (`elapsed_s`, `lock_wait_s`) use time.perf_counter, never time.time (TM1).

Phase 5 harness rules (MERGE_SPEC v1.77 AC4, AC8, AC10; P5-T3): (AC8) a test outcome xfail / xfailed / xpass / xpassed
(the plugin writes xfail and xpass) makes a P gate FAIL, the row lists it under "xfail_outcomes" and the output says "xfail
not allowed in contract suites"; skipped keeps today's rule. (AC10) a run of a gpu: true suite (`suite --gpu`, a gpu gate)
records `gpu_name`, `driver_version`, `cuda_driver_version` from nvidia-smi (a --query-gpu call and the header of the
plain output; no CUDA context, CX3), each "unavailable" when the tool or the value is missing; gpu-false records hold none
of the keys. (AC4) `suite <name> --order reversed` runs the tests in reversed collection order (a plugin written to a
scratch directory); every record has `order` ("collection" or "reversed"); `reject_reason` refuses a reversed record, so
`gates` never takes it as evidence; a record without `order` counts as "collection". `gates` never reverses.
`--order reversed` is accepted in SCRATCH mode only (AC4, D-167 (2)); in canonical mode `suite` refuses it with an error
on stderr and exit status 2, before anything runs.

Results always go to ~/.orchestra-results/ (override: $ORCHESTRA_RESULTS), outside every checkout, so the
conductor sees runs from the main checkout and every worktree in one place.
"""
from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import hashlib
import json
import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

HERE = Path(os.environ.get("ORCHESTRA_WORKTREE", Path(__file__).resolve().parents[1]))
MAIN = Path(os.environ.get("ORCHESTRA_MAIN", HERE))
RESULTS = Path(os.environ.get("ORCHESTRA_RESULTS", Path.home() / ".orchestra-results"))
BIN = HERE / "orchestra" / "bin"
sys.path.insert(0, str(BIN))
import lock as lock_mod  # noqa: E402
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
XFAIL_OUTCOMES = ("xfail", "xfailed", "xpass", "xpassed")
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


def _proc_tree_rss_mb(root: int) -> float:
    """Sum of VmRSS (MB of 1e6 B) over process `root` and its live descendants, read from /proc."""
    children: dict[int, list[int]] = {}
    for d in os.listdir("/proc"):
        if not d.isdigit():
            continue
        try:
            with open(f"/proc/{d}/stat") as f:
                st = f.read()
            children.setdefault(int(st[st.rindex(")") + 2:].split()[1]), []).append(int(d))
        except (OSError, ValueError, IndexError):
            continue
    todo, total_kb = [root], 0
    while todo:
        pid = todo.pop()
        todo.extend(children.get(pid, ()))
        try:
            with open(f"/proc/{pid}/status") as f:
                for line in f:
                    if line.startswith("VmRSS:"):
                        total_kb += int(line.split()[1])
                        break
        except (OSError, ValueError):
            continue
    return total_kb * 1024 / 1e6


class TreeSampler(threading.Thread):
    """A9-2 (host): samples the process tree's summed VmRSS every `interval` s (paced by time.monotonic, TM1)."""

    def __init__(self, root: int, interval: float = 0.5):
        super().__init__(daemon=True)
        self.root, self.interval, self.peak = root, interval, 0.0
        self._stop_ev = threading.Event()

    def run(self):
        nxt = time.monotonic()
        while True:
            self.peak = max(self.peak, _proc_tree_rss_mb(self.root))
            nxt += self.interval
            if self._stop_ev.wait(max(0.0, nxt - time.monotonic())):
                return

    def finish(self) -> float:
        self._stop_ev.set()
        self.join(5)
        return self.peak


def call_measured(cmd: list, cwd: Path, env: dict) -> tuple[int, float, float]:
    """Run cmd; return (exit code, peak resident set of the largest single process of the tree in MB of 1e6 B, peak of
    the summed resident sets of the live tree in MB). wait4's rusage of the child covers the child and its waited-for
    descendants (a per-run value, unlike RUSAGE_CHILDREN's running maximum); the tree figure is sampled (A9-2)."""
    proc = subprocess.Popen(cmd, cwd=cwd, env=env)
    sampler = TreeSampler(proc.pid)
    sampler.start()
    _, status, ru = os.wait4(proc.pid, 0)
    tree_mb = sampler.finish()
    rc = os.waitstatus_to_exitcode(status)
    proc.returncode = rc
    return rc, ru.ru_maxrss * 1024 / 1e6, tree_mb


# ---------------------------------------------------------------- A7-1: overrides, canonical / scratch mode (OV1-OV5)

OVERRIDE_VARS = ("ORCHESTRA_FORK_PACKAGE", "ORCHESTRA_LOCKDIR", "ORCHESTRA_PIXI_ENV", "ORCHESTRA_RESULTS")


def orchestra_env(environ=None) -> dict:
    """OV1: the four override variables as set in check.py's own environment (value or None)."""
    environ = os.environ if environ is None else environ
    return {k: environ.get(k) for k in OVERRIDE_VARS}


def _resolved(p) -> Path:
    return Path(p).resolve()


def lockdir_default() -> bool:
    """OV1: lock.LOCKDIR (the attribute of the module this file imported, OV4) is ~/.orchestra-locks."""
    return _resolved(lock_mod.LOCKDIR) == _resolved(Path.home() / ".orchestra-locks")


def prefix_default() -> bool:
    """OV1: this interpreter's sys.prefix is <ORCHESTRA_MAIN>/.pixi/envs/default."""
    return _resolved(sys.prefix) == _resolved(MAIN / ".pixi" / "envs" / "default")


def fork_origin(env: dict) -> str:
    """OV1: where `parcels` would be imported from, by find_spec in a child of this interpreter with the suite's
    environment (find_spec locates a top-level package without executing it). "" if not found."""
    code = "import importlib.util as u; s = u.find_spec('parcels'); print(s.origin if s and s.origin else '')"
    try:
        p = subprocess.run([sys.executable, "-c", code], cwd=HERE, env=env, capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.SubprocessError):
        return ""
    lines = p.stdout.strip().splitlines()
    return lines[-1] if p.returncode == 0 and lines else ""


def self_checks(env: dict) -> dict:
    """OV1: the self-check block of a results JSON."""
    origin = fork_origin(env)
    src = _resolved(HERE / "src")
    return {"fork_origin": origin,
            "fork_from_checkout": bool(origin) and src in _resolved(origin).parents,
            "lockdir": str(lock_mod.LOCKDIR), "lockdir_default": lockdir_default(),
            "prefix": sys.prefix, "prefix_default": prefix_default()}


def current_mode() -> tuple[str, list[str]]:
    """OV2: ("canonical", []) or ("scratch", [why, ...]) for this process, evaluated at call time."""
    why = [f"{k} set" for k in OVERRIDE_VARS if os.environ.get(k) is not None]
    if not lockdir_default():
        why.append("lockdir_default false")
    if not prefix_default():
        why.append("prefix_default false")
    return ("scratch" if why else "canonical"), why


def mode_line() -> str:
    mode, why = current_mode()
    return "[check] mode: canonical" if mode == "canonical" \
        else f"[check] mode: SCRATCH (not gate evidence): {', '.join(why)}"


def suite_target(name: str) -> Path:
    target = HERE / "tests" / "contract" / name
    if not target.exists():
        target = HERE / "tests" / "contract" / f"{name}.py"
    if not target.exists():
        sys.exit(f"check.py: no suite tests/contract/{name}[/.py]")
    return target


def suite_present(name: str) -> bool:
    return (HERE / "tests" / "contract" / name).exists() or (HERE / "tests" / "contract" / f"{name}.py").exists()


SEQ_WIDTH = 10
SEQ_NAME = re.compile(r"^(\d{%d})-" % SEQ_WIDTH)


def next_seq(suite_dir: Path) -> int:
    """OPEN-58 (a): 1 + the largest seq present (the counter file $RESULTS/.seq and the file-name prefixes in
    `suite_dir`), allocated and stored under an exclusive flock on $RESULTS/.seq.lock, so concurrent writers get
    distinct values."""
    RESULTS.mkdir(parents=True, exist_ok=True)
    with open(RESULTS / ".seq.lock", "a+") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        try:
            top = 0
            try:
                top = int((RESULTS / ".seq").read_text().strip() or 0)
            except (OSError, ValueError):
                pass
            if suite_dir.is_dir():
                for p in suite_dir.iterdir():
                    m = SEQ_NAME.match(p.name)
                    if m:
                        top = max(top, int(m.group(1)))
            seq = top + 1
            (RESULTS / ".seq").write_text(f"{seq}\n")
            return seq
        finally:
            fcntl.flock(lf, fcntl.LOCK_UN)


def seq_of(r: dict) -> int | None:
    s = r.get("seq")
    return s if isinstance(s, int) and not isinstance(s, bool) else None


def evidence_order_key(r: dict, name: str) -> tuple:
    """Ascending order of results records: records without seq first (among themselves by name), then by seq (name
    breaks ties)."""
    s = seq_of(r)
    return (0, 0, name) if s is None else (1, s, name)


GPU_KEYS = ("gpu_name", "driver_version", "cuda_driver_version")
UNAVAILABLE = "unavailable"


def gpu_info() -> dict:
    """AC10: GPU name, driver version and CUDA driver version from nvidia-smi (two subprocess calls, no CUDA context,
    CX3). A value the tool does not give is "unavailable"."""
    info = dict.fromkeys(GPU_KEYS, UNAVAILABLE)

    def smi(*args: str) -> str:
        try:
            p = subprocess.run(["nvidia-smi", *args], capture_output=True, text=True, timeout=30)
        except (OSError, subprocess.SubprocessError):
            return ""
        return p.stdout if p.returncode == 0 else ""
    lines = [ln.strip() for ln in smi("--query-gpu=name,driver_version", "--format=csv,noheader").splitlines()
             if ln.strip()]
    if lines:
        name, _, drv = lines[0].rpartition(",")
        if name.strip():
            info["gpu_name"] = name.strip()
        if drv.strip():
            info["driver_version"] = drv.strip()
    m = re.search(r"CUDA (?:UMD )?Version:\s*([0-9][0-9.]*)", smi())
    if m:
        info["cuda_driver_version"] = m.group(1)
    return info


ORDERS = ("collection", "reversed")
REVERSE_PLUGIN = (
    "import pytest\n\n\n@pytest.hookimpl(trylast=True)\n"
    "def pytest_collection_modifyitems(session, config, items):\n    items.reverse()\n")


def run_suite(name: str, gpu: bool, kexpr: str | None, drop_env: tuple[str, ...] = (),
              order: str = "collection") -> tuple[Path, dict, float]:
    target = suite_target(name)
    commit, branch, dirty = commit_info()
    fp0 = tree_fingerprint()
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")        # a label only (TM4)
    seq = next_seq(RESULTS / name)
    out = RESULTS / name / f"{seq:0{SEQ_WIDTH}d}-{stamp}-{commit}{'-dirty' if dirty else ''}-{branch}.json"
    env = {k: v for k, v in os.environ.items() if k not in drop_env and k != "ORCHESTRA_GPU_LOCK"}
    env.update(ORCHESTRA_RESULTS_FILE=str(out),
               PYTHONPATH=f"{BIN}{os.pathsep}{os.environ.get('PYTHONPATH', '')}")
    # The contract suites need no third-party pytest plugin; autoloading the environment's (anyio, hypothesis, nbval,
    # cov, html, timeout, zarr.testing) costs 10-20 s per run on this machine, against G0.1's 60 s limit.
    env.setdefault("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")
    cmd = [sys.executable, "-m", "pytest", str(target), "-p", "pytest_results", "-q", "-rfEs"]
    if kexpr:
        cmd += ["-k", kexpr]
    plugin_dir = None
    if order == "reversed":                                 # AC4: scratch order run, recorded, never evidence
        import tempfile
        plugin_dir = tempfile.mkdtemp(prefix="orchestra-order-")
        (Path(plugin_dir) / "orchestra_reverse_order.py").write_text(REVERSE_PLUGIN)
        env["PYTHONPATH"] = f"{plugin_dir}{os.pathsep}{env['PYTHONPATH']}"
        cmd += ["-p", "orchestra_reverse_order"]
    suites = load_suites()
    heavy = is_heavy(name, suites)
    warn_unlisted_suites(suites)
    mode, mode_why = current_mode()
    checks = self_checks(env)
    t0 = time.perf_counter()                                # TM1: durations by perf_counter
    lock_wait = 0.0
    t = time.perf_counter()
    with held("machine", exclusive=heavy):                  # MP2: heavy suites exclusive; lock order machine, gpu
        lock_wait += time.perf_counter() - t
        if gpu:
            t = time.perf_counter()
            with held("gpu"):
                lock_wait += time.perf_counter() - t
                env["ORCHESTRA_GPU_LOCK"] = "held"          # CX4: only while the gpu lock is held
                rc, peak_mb, tree_mb = call_measured(cmd, HERE, env)
        else:
            rc, peak_mb, tree_mb = call_measured(cmd, HERE, env)
    elapsed = time.perf_counter() - t0
    if plugin_dir:
        import shutil
        shutil.rmtree(plugin_dir, ignore_errors=True)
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
                 "gpu": gpu, "heavy": heavy, "peak_rss_mb": round(peak_mb, 1), "peak_rss_tree_mb": round(tree_mb, 1),
                 "seq": seq, "order": order, "mode": mode, "mode_reasons": mode_why,
                 "orchestra_env": orchestra_env(), "self_checks": checks, "elapsed_s": round(elapsed, 2), "lock_wait_s": round(lock_wait, 3),
                 "kexpr": kexpr, "dataset_env": dataset_env, "dataset": dataset_env or DEFAULT_DATASET,
                 "pytest_env": {k: v for k, v in sorted(env.items()) if k.startswith("PYTEST_")},
                 "pytest_cmd": cmd[3:],
                 "data_env": {k: env.get(k) for k in RECORDED_VARS},
                 "tree_fp": fp0, "tree_fp_end": tree_fingerprint(), "config_sha256": config_hashes(),
                 **manifest_hashes(), "time_utc": stamp})
    if gpu:                                                 # AC10: only on records of gpu-true suites
        data.update(gpu_info())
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
                "derived_manifest_sha256", "golden_manifest_sha256", "orchestra_env", "self_checks"):
        if key not in r:
            return f"field {key} missing (older file)"
    oe, sc = r["orchestra_env"], r["self_checks"]
    if not isinstance(oe, dict) or not isinstance(sc, dict):
        return "orchestra_env or self_checks malformed"
    if current_mode()[0] == "canonical":                                 # OV3
        used = [k for k in OVERRIDE_VARS if oe.get(k) is not None]
        if used:
            return f"override variable set in the run: {', '.join(used)} (A7-1)"
        for item in ("fork_from_checkout", "lockdir_default", "prefix_default"):
            if sc.get(item) is not True:
                return f"self-check {item} is not true (A7-1)"
    elif oe != orchestra_env():
        return "other overrides (orchestra_env differs from this process's, A7-1)"
    if r.get("order", "collection") != "collection":
        return f"made with --order {r.get('order')} (a scratch order run, AC4)"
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
    recs = []
    for p in d.glob("*.json"):
        try:
            r = json.loads(p.read_text())
        except ValueError:
            continue
        if isinstance(r, dict):
            recs.append((evidence_order_key(r, p.name), r, p))
    for _, r, p in sorted(recs, key=lambda x: x[0], reverse=True):       # OPEN-58 (a): newest = largest seq
        if reject_reason(r, commit, branch, fp, cfg, man) is None:
            return r, p
    return None


def latest(suite: str, commit: str, branch: str, dirty: bool | None = None) -> dict | None:
    """Record only of latest_file (kept for callers)."""
    found = latest_file(suite, commit, branch)
    return found[0] if found else None


def suite_is_gpu(name: str) -> bool:
    """True iff a gate of gates.yaml on this suite has `gpu: true` (a GPU suite; its conftest checks CX4 at collection)."""
    try:
        import yaml
        spec = yaml.safe_load((HERE / "orchestra" / "contracts" / "gates.yaml").read_text()) or {}
    except (ImportError, OSError, ValueError):
        return False
    return any(isinstance(g, dict) and g.get("suite") == name and g.get("gpu") is True
               for ph, gs in spec.items() if isinstance(gs, dict) and ph != "suites" for g in gs.values())


def collect_ids(name: str) -> list[str]:
    """Full default collection of a suite (no selection, no data variables): sorted unique node ids."""
    env = {k: v for k, v in os.environ.items() if k not in DROP_FOR_GATES and k != "ORCHESTRA_GPU_LOCK"}
    env.update(PYTHONPATH=f"{BIN}{os.pathsep}{os.environ.get('PYTHONPATH', '')}")
    env.setdefault("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")
    cmd = [sys.executable, "-m", "pytest", str(suite_target(name)), "--collect-only", "-q"]
    if suite_is_gpu(name):
        # CX4 (D-114 (3)): a GPU suite's conftest fails at collection without ORCHESTRA_GPU_LOCK=held, so the gpu lock is
        # really taken around the collect-only child and the variable is set only inside it (any inherited value removed).
        with held("gpu"):
            env["ORCHESTRA_GPU_LOCK"] = "held"
            p = subprocess.run(cmd, cwd=HERE, env=env, capture_output=True, text=True)
    else:
        p = subprocess.run(cmd, cwd=HERE, env=env, capture_output=True, text=True)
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
    mode, mode_why = current_mode()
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
        if g["suite"] not in evidence and not suite_present(g["suite"]):
            # a gate on a suite not written yet (e.g. P5a's `stream` before its tests exist) is a FAIL row, not an abort
            all_pass = False
            rows.append({"gate": gid, "kind": "P", "result": "FAIL", "evidence": f"{g['suite']} @ {commit}",
                         "failing": [], "missing": [f"<suite tests/contract/{g['suite']} not present>"],
                         "unexpected": [], "expected_count": 0, "xfail_outcomes": {}})
            continue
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
        bad, missing, unexpected, xf_out = [], [], [], {}
        if problem:
            missing = [problem]
        else:
            bad = sorted(i for i in expected if i in by_id and any(o != "passed" for o in by_id[i]))   # AC8: no xfail
            xf_out = {i: sorted({o for o in by_id[i] if o in XFAIL_OUTCOMES}) for i in bad}
            xf_out = {i: o for i, o in xf_out.items() if o}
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
                     "unexpected": unexpected, "expected_count": len(expected or []),
                     "xfail_outcomes": xf_out, **ev_info})
    RESULTS.mkdir(parents=True, exist_ok=True)
    out = RESULTS / f"gates-{phase}-{commit}.json"
    out.write_text(json.dumps({"phase": phase, "commit": commit, "branch": branch, "dirty": dirty, "mode": mode,
                               "mode_reasons": mode_why,
                               "tree_fp": tree_fingerprint(), "gates": rows}, indent=1))
    for r in rows:
        extra = (f"  failing={r['failing']} missing={r['missing']} unexpected={r['unexpected']}"
                 if r.get("failing") or r.get("missing") or r.get("unexpected") else "")
        if r.get("xfail_outcomes"):                                         # AC8
            extra += ("  xfail not allowed in contract suites: "
                      + ", ".join(f"{i} [{'/'.join(o)}]" for i, o in sorted(r["xfail_outcomes"].items())))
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
    out, data, elapsed = run_suite(name, suite_is_gpu(name), None, drop_env=DROP_FOR_GATES)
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
    s.add_argument("--order", choices=ORDERS, default="collection")
    g = sub.add_parser("gates")
    g.add_argument("phase")
    f = sub.add_parser("freeze-ids")
    f.add_argument("names", nargs="*")
    sf = sub.add_parser("stub-failures")
    sf.add_argument("name")
    a = ap.parse_args()
    if a.cmd in ("suite", "gates"):
        print(mode_line(), flush=True)                          # OV2: first line of every suite / gates output
    if a.cmd == "suite" and a.order != "collection" and current_mode()[0] != "scratch":
        print(f"check.py: --order {a.order} is allowed in scratch mode only (AC4, D-167 (2)); this process is in "
              f"canonical mode (none of {', '.join(OVERRIDE_VARS)} set, default lockdir and prefix). Refused.",
              file=sys.stderr)
        return 2
    if a.cmd == "stub-failures":
        return stub_failures(a.name)
    if a.cmd == "freeze-ids":
        return freeze_ids(a.names)
    if a.cmd == "gates":
        return gates(a.phase)
    out, data, elapsed = run_suite(a.name, a.gpu, a.kexpr, order=a.order)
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
