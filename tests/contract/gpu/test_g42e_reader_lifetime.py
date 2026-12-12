"""P5a G4.2e reader_lifetime (MERGE_SPEC v1.80 RL1-RL8, tests T1-T5; D-212, D-213, D-215, D-216). Exact: counts, booleans, texts, bytes; no tolerance entry of its own
(T2 compares bitwise as RT7 / tolerances.yaml P4.G4.2 prefetch_determinism, abs 0, horizon 108 steps).

T1 child process (stuck reader made only through the module attribute `parcels.gpu.device._device.read_record_host`, RT4 (iii)): RL2 (one ERROR record, E1), RL3 (the check
   raises, E2), RL5 (new GPU work refused, ledger unchanged), RL6 (return code 70, E3 on stderr), RL7 (numba.cuda.close() and Context.reset() refused, nothing else ran).
T2 parent: the check between and after the two execute calls of RR4's protocol changes no result.
T3 static: RL4's scan of src/, tests/, bench/ (every closer calls the check first, outside a try with an except) and RL7 (1)'s placement in install_reset_hook's wrappers.
T4 fresh interpreter: the check needs no CUDA (CX1).
T5 child process: the reset wrappers change nothing without a reader thread (RL7 (3), (8)).

No library code is instrumented and no logging fixture is added (D-211): the child's capture is an ordinary handler on the `parcels` logger. Golden data is only read.
"""
import ast
import functools
import json
import os
import subprocess
import textwrap
from pathlib import Path

import pytest

import _g42lib as L
import _gpulib as G
from p0lib import REPO

CHILD = Path(__file__).resolve().parent / "scripts" / "g42e_child.py"
CHECK = "ensure_reader_threads_stopped"
SEGMENTS = [36, 72]
READER = "parcels-kelp-prefetch"
E2_PARTS = (READER, "GPU set 1", "120 s", "still alive", "numba.cuda.close()", "D-213")
E1_PARTS = (READER, "GPU set 1", "within 120 s at the end of the set's life", "D-213")
E3_PARTS = (READER, "GPU set 1", "status 70", "D-213")


# ------------------------------------------------------------------------------------------------- child processes (GS2)
@functools.cache
def child(mode: str, timeout: int) -> dict:
    """g42e_child.py --mode `mode` through orchestra/bin/run in a fresh interpreter, after the parent's context is closed (CX5, GS2). Never raises."""
    G.release_parent_context()
    out = L.fresh_tmp(f"g42e_{mode}_") / "child.json"
    env = {k: v for k, v in os.environ.items() if not k.startswith("PARCELS_KELP_")}
    env["PARCELS_KELP_DEVICE"] = "cuda"
    cmd = [str(REPO / "orchestra" / "bin" / "run"), "python", str(CHILD), "--mode", mode, "--out", str(out)]
    try:
        p = subprocess.run(cmd, cwd=str(REPO), env=env, capture_output=True, text=True, timeout=timeout)
        rc, so, se = p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired as e:
        rc, so, se = -9, "", f"timeout after {timeout} s: {str(e.stderr)[-2000:]}"
    data = json.loads(out.read_text()) if out.exists() else None
    return {"rc": rc, "stdout": so, "stderr": se, "data": data, "tail": f"rc={rc}\n{so[-1500:]}\n{se[-2500:]}"}


def _data(c: dict) -> dict:
    assert c["data"] is not None, f"the child wrote no JSON:\n{c['tail']}"
    assert "error" not in c["data"], f"the child raised:\n{c['data']['error']}\n{c['tail']}"
    return c["data"]


def _refused(d: dict, what: str):
    assert d["raised"] is True, f"{what}: no exception (the call was not refused): {d}"
    assert d["type"] == "RuntimeError", f"{what}: {d['type']}: {d['message']}"
    for part in E2_PARTS:
        assert part in d["message"], f"{what}: E2 part {part!r} missing: {d['message']}"


# ------------------------------------------------------------------------------------------------- T1
def test_a_stuck_reader_fails_loudly_and_the_context_is_never_closed():
    c = child("stuck", 1800)
    d = _data(c)
    assert d["entered"] is True, "the blocked read of record 3 was never entered (the protocol did not request record 3)"

    # RL2: after del and gc.collect() exactly one ERROR record with E1's fixed parts, no WARNING record naming the thread
    recs = d["records_after_gc"]
    errs = [r for r in recs if r["levelno"] >= 40]
    assert len(errs) == 1, f"records at ERROR or above after the join: {errs}"
    for part in E1_PARTS:
        assert part in errs[0]["message"], f"E1 part {part!r} missing: {errs[0]['message']}"
    assert errs[0]["level"] == "ERROR"
    assert not [r for r in recs if r["level"] == "WARNING" and READER in r["message"]], f"a WARNING names the thread: {recs}"
    assert len(d["threads_after_gc"]) == 1 and d["threads_after_gc"][0]["alive"] is True, f"alive reader threads: {d['threads_after_gc']}"
    assert errs[0]["message"] in c["stderr"], "RL2: the same text must be written to the child's stderr"

    # RL3: the check raises at once, E2
    _refused(d["check"], "ensure_reader_threads_stopped()")

    # RL7: both refused, and nothing else of the wrappers ran
    _refused(d["close"], "numba.cuda.close()")
    _refused(d["reset"], "numba.cuda.current_context().reset()")
    b, a = d["before"], d["after"]
    assert isinstance(b["currsize"], int) and b["currsize"] > 0, f"the launch-configuration cache was empty before the close (RR4's launches): {b}"
    assert a["resets"] == b["resets"], f"_HOOK['resets'] moved: {b['resets']} -> {a['resets']}"
    assert a["currsize"] == b["currsize"], f"the launch-configuration cache changed: {b['currsize']} -> {a['currsize']}"
    assert b["retired"] == [False, False] and a["retired"] == [False, False], f"a deallocation queue was retired: {b['retired']} -> {a['retired']}"
    # the context is live: the probe allocation moves the ledger by exactly 1,000,000
    p = d["probe"]
    assert "error" not in p, f"the probe allocation after the refused close failed: {p}"
    assert p["after"] - p["before"] == 1_000_000, p

    # RL5: new GPU work is refused, ledger unchanged
    _refused(d["new_set"], "the new 10-particle set's first execute")
    assert d["new_set"]["bytes_after"] == d["new_set"]["bytes_before"], d["new_set"]

    # RL6: return code 70 and E3 on stderr, after the JSON was written
    assert c["rc"] == 70, f"return code {c['rc']} (RL6: 70):\n{c['tail']}"
    for part in E3_PARTS:
        assert part in c["stderr"], f"E3 part {part!r} missing from the child's stderr:\n{c['tail']}"


# ------------------------------------------------------------------------------------------------- T2
def test_the_check_between_and_after_execute_calls_changes_no_result(record_property):
    import gc
    import threading

    import parcels.gpu.device.interfaces as di
    import parcels.kelp.run.interfaces as ri
    import p2lib

    assert callable(di.ensure_reader_threads_stopped)                       # a build without the check fails here (AttributeError), before minutes of stepping
    default =L.run_set(None, SEGMENTS, L.fresh_tmp("g42e_def_"))
    rel = p2lib.release_set()
    pset = p2lib.make_pset(p2lib.shared_fieldset(), rel[:, 0], rel[:, 1], rel[:, 2])
    returned = []
    with G.gpu_run_env(L.fresh_tmp("g42e_chk_")):
        assert G.device_name_of_run() == "cuda"
        for n in SEGMENTS:
            pset.execute([ri.AdvectionRK4_3D_KELP], dt=G.DT, runtime=float(n) * G.DT, verbose_progress=False)
            returned.append(di.ensure_reader_threads_stopped())            # set alive: after the first call (lookahead read possibly in flight) and the second
        assert returned == [None, None]
        assert not [t.name for t in threading.enumerate() if t.name == L.READER_THREAD and t.is_alive()], "a reader thread is alive after the check"
        host = G.state_by_id(pset, cols=L.COLS)
    bad = L.differing_rows(default["host"], host, L.COLS)
    record_property("columns_compared", list(L.COLS))
    assert not bad, {c: ids[:5].tolist() for c, ids in bad.items()}
    del pset
    gc.collect()
    assert di.ensure_reader_threads_stopped() is None
    assert not [t.name for t in threading.enumerate() if t.name == L.READER_THREAD and t.is_alive()]


# ------------------------------------------------------------------------------------------------- T3 (static)
_SCOPES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.Module)
# T1's child closes on purpose to observe the refusal (RL7); the check cannot precede those calls outside a try. Exempt: exactly this function of this file.
EXEMPT = {("tests/contract/gpu/scripts/g42e_child.py", "run_stuck")}
SEEN: list = []                                                             # labels of every closer call the scan recognized (the test of the test)


def _is_check_call(node) -> bool:
    if not isinstance(node, ast.Call):
        return False
    f = node.func
    if (isinstance(f, ast.Name) and f.id == CHECK) or (isinstance(f, ast.Attribute) and f.attr == CHECK):
        return True
    return (isinstance(f, ast.Call) and isinstance(f.func, ast.Name) and f.func.id == "getattr" and len(f.args) >= 2
            and isinstance(f.args[1], ast.Constant) and f.args[1].value == CHECK)


def _cuda_names(tree) -> set:
    """Names bound to numba.cuda: `cuda`, aliases of `import numba.cuda as X` / `from numba import cuda as X`, and names assigned from a numba.cuda receiver."""
    names = {"cuda"}
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            names |= {a.asname for a in n.names if a.name == "numba.cuda" and a.asname}
        elif isinstance(n, ast.ImportFrom) and n.module == "numba":
            names |= {a.asname for a in n.names if a.name == "cuda" and a.asname}
    for _ in range(2):
        for n in ast.walk(tree):
            if isinstance(n, ast.Assign) and _is_cuda_receiver(n.value, names):
                names |= {t.id for t in n.targets if isinstance(t, ast.Name)}
    return names


def _is_cuda_receiver(node, names) -> bool:
    if isinstance(node, ast.Name):
        return node.id in names
    if isinstance(node, ast.Attribute):
        return node.attr == "cuda" and isinstance(node.value, ast.Name) and node.value.id == "numba"
    if isinstance(node, ast.Subscript):
        v, s = node.value, node.slice
        return (isinstance(v, ast.Attribute) and v.attr == "modules" and isinstance(s, ast.Constant) and s.value == "numba.cuda")
    if isinstance(node, ast.Call):                                          # a helper that returns the module (_gpulib.cuda_module())
        f = node.func
        return (isinstance(f, ast.Attribute) and f.attr == "cuda_module") or (isinstance(f, ast.Name) and f.id == "cuda_module")
    return False


def _scan_tree(tree, label: str, in_src: bool, problems: list, fn_exempt=lambda name: False):
    parents = {}
    for n in ast.walk(tree):
        for ch in ast.iter_child_nodes(n):
            parents[ch] = n

    def scope_of(n):
        while n in parents:
            n = parents[n]
            if isinstance(n, _SCOPES):
                return n
        return tree

    names = _cuda_names(tree)
    checks = [n for n in ast.walk(tree) if _is_check_call(n)]
    for n in ast.walk(tree):
        if not (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "close" and not n.args and not n.keywords
                and _is_cuda_receiver(n.func.value, names)):
            continue
        sc = scope_of(n)
        sname = getattr(sc, "name", "<module>")
        where = f"{label}:{n.lineno} in {sname}"
        SEEN.append(label)
        if in_src:
            problems.append(f"{where}: src/ must never close the context (CX5)")
            continue
        if fn_exempt(sname):
            continue
        earlier = [c for c in checks if scope_of(c) is sc and (c.lineno, c.col_offset) < (n.lineno, n.col_offset)]
        if not earlier:
            problems.append(f"{where}: no earlier call of {CHECK} in the same function")
            continue
        ok = False
        for c in earlier:
            p, guarded = c, False
            while p in parents and p is not sc:
                p = parents[p]
                if isinstance(p, ast.Try) and p.handlers:
                    guarded = True
            ok = ok or not guarded
        if not ok:
            problems.append(f"{where}: the call of {CHECK} is inside a try statement with an except clause")


def _scan_file(path: Path, problems: list):
    rel = path.relative_to(REPO).as_posix()
    try:
        src = path.read_text()
        tree = ast.parse(src)
    except (SyntaxError, UnicodeDecodeError) as e:
        problems.append(f"{rel}: not parseable: {e}")
        return
    in_src = rel.startswith("src/")
    _scan_tree(tree, rel, in_src, problems, fn_exempt=lambda name, rel=rel: (rel, name) in EXEMPT)
    for n in ast.walk(tree):                                                # child scripts held in string literals (test_g44_soa.py's CHILD_SCRIPT)
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and "\n" in n.value and "close(" in n.value:
            try:
                sub = ast.parse(textwrap.dedent(n.value))
            except SyntaxError:
                continue
            _scan_tree(sub, f"{rel}[string at l. {n.lineno}]", in_src, problems)


def _py_files(root: str):
    base = REPO / root
    return sorted(p for p in base.rglob("*.py") if "__pycache__" not in p.parts) if base.is_dir() else []


def _wrapper_problems() -> list:
    problems = []
    path = REPO / "src" / "parcels" / "gpu" / "cuda" / "_context.py"
    tree = ast.parse(path.read_text())
    hook = next((n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "install_reset_hook"), None)
    if hook is None:
        return ["src/parcels/gpu/cuda/_context.py: no function install_reset_hook"]
    assigned = {}                                                           # "Context" / "Device" -> name of the function assigned to drv.<X>.reset
    for n in ast.walk(hook):
        if isinstance(n, ast.Assign) and isinstance(n.value, ast.Name):
            for t in n.targets:
                if (isinstance(t, ast.Attribute) and t.attr == "reset" and isinstance(t.value, ast.Attribute) and t.value.attr in ("Context", "Device")):
                    assigned[t.value.attr] = n.value.id
    for cls in ("Context", "Device"):
        if cls not in assigned:
            problems.append(f"install_reset_hook: no nested function is assigned to drv.{cls}.reset")
            continue
        fn = next((n for n in ast.walk(hook) if isinstance(n, ast.FunctionDef) and n.name == assigned[cls]), None)
        if fn is None:
            problems.append(f"install_reset_hook: the function {assigned[cls]} assigned to drv.{cls}.reset is not nested in it")
            continue
        body = [s for s in fn.body if not isinstance(s, (ast.Import, ast.ImportFrom))]
        first = body[0] if body else None
        if not (isinstance(first, ast.Expr) and _is_check_call(first.value) and not isinstance(first.value.func, ast.Call)):
            problems.append(f"install_reset_hook: the wrapper {fn.name} of {cls}.reset does not start (after its imports) with a direct statement "
                            f"calling {CHECK}() (RL7 (1))")
    return problems


def test_every_closer_calls_the_check_first():
    problems = []
    n_files = 0
    for root in ("src", "tests", "bench"):
        for path in _py_files(root):
            n_files += 1
            _scan_file(path, problems)
    assert n_files > 100, f"the scan saw only {n_files} files"
    # the test of the test: the scanner recognizes each of RL4's five closers (an empty problem list is not an empty scan)
    known = ("tests/contract/gpu/conftest.py", "tests/contract/stream/conftest.py", "tests/contract/gpu/_gpulib.py",
             "tests/contract/gpu/test_g44_soa.py", "tests/contract/stream/scripts/g44a_child.py")
    missed = [k for k in known if not any(s.startswith(k) for s in SEEN)]
    assert not missed, f"the scan did not recognize these closers as closers: {missed}"
    problems += _wrapper_problems()
    assert not problems, "closers without the check (RL4) and wrapper placement (RL7 (1)):\n" + "\n".join(problems)


# ------------------------------------------------------------------------------------------------- T4
def test_the_check_needs_no_cuda():
    code = ("import sys, json\n"
            "import parcels.gpu.device.interfaces as di\n"
            f"r = di.{CHECK}()\n"
            "print(json.dumps({'ret_none': r is None, 'numba_cuda': 'numba.cuda' in sys.modules, 'last': di._CONTRACT_NAMES[-1], 'n': len(di._CONTRACT_NAMES)}))\n")
    env = {k: v for k, v in os.environ.items() if not k.startswith("PARCELS_KELP_")}
    p = subprocess.run([str(REPO / "orchestra" / "bin" / "run"), "python", "-c", code], cwd=str(REPO), env=env, capture_output=True, text=True, timeout=300)
    assert p.returncode == 0, f"rc={p.returncode}\n{p.stdout[-1500:]}\n{p.stderr[-2500:]}"
    d = json.loads(p.stdout.strip().splitlines()[-1])
    assert d["ret_none"] is True
    assert d["numba_cuda"] is False, "numba.cuda is in sys.modules (CX1)"
    assert d["last"] == CHECK and d["n"] == 12, d


# ------------------------------------------------------------------------------------------------- T5
def test_the_reset_wrappers_change_nothing_without_a_reader_thread():
    c = child("wrappers", 900)
    d = _data(c)
    assert c["rc"] == 0, f"return code {c['rc']} (no reader thread is stuck):\n{c['tail']}"
    # (i) documentation (RL7 (8)): W1 in the three docstrings (byte-exact, scripts/g42e_child.py docs(); D-219), numba's docstring first, wrapped once
    docs = d["docs"]
    assert docs["w1_in_install_reset_hook"] is True, docs
    for name in ("device_reset", "context_reset"):
        assert docs[f"w1_in_{name}"] is True, docs
        assert docs[f"{name}_doc_starts_with_original"] is True, docs
        assert docs[f"{name}_hook"] is True and docs[f"{name}_wrapped_once"] is True, docs
    # (ii) case A: no reader thread ever started
    assert d["a_threads"] == [] and d["a_check"] == {"raised": False}, (d["a_threads"], d["a_check"])
    assert d["a_seq_error"] is None, d["a_seq_error"]
    # (iii) case B: after a set's reader thread was joined
    assert d["b_error"] is None, d["b_error"]
    assert len(d["b_threads_while_alive"]) <= 1
    assert d["b_threads_after"] == [] and d["b_check"] == {"raised": False}, (d["b_threads_after"], d["b_check"])
    for case in ("a", "b"):
        s = d[case]
        assert s["s1_return_none"] is True, (case, s)
        assert s["s1_resets_delta"] == 1, (case, s)
        assert s["s1_currsize"] == 0, (case, s)
        assert s["s1_retired"] == [False, False], (case, s)
        assert s["s2_return_none"] is True, (case, s)
        assert s["s2_resets_delta"] == 1, (case, s)
        assert s["s2_retired"] == [True, True], (case, s)
        assert s["s3_delta"] == 1_000_000, (case, s)
    # (iv) no record at WARNING or above names the reader thread
    assert d["bad_records"] == [], d["bad_records"]
