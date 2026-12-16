"""P3a G2.1a cpu_math_mode and thread_count (tolerances.yaml P3a.G2.1a; MERGE_SPEC v1.41 AU1 as amended by v1.45 PA1-PA4, TC1-TC4;
v1.17 M1, M2, M5, v1.24 K10; D-091). Exact.

(1) AST scan of every module under src/parcels/gpu/step/, src/parcels/kelp/run/, src/parcels/kelp/io/ and of every src/parcels
module they import directly (`import parcels.x`, `from parcels.x import y`, relative imports; a name imported from a package
that is itself a module counts): every decorator or call of numba `njit`, `jit`, `vectorize`, `guvectorize`, `cfunc` (any import
alias, `numba.cuda.jit` included) has no `fastmath` keyword or the literal `fastmath=False`; `parallel=True` only as the literal
keyword of a decorator placed directly on one of the five allow-listed functions (PA1); every other `parallel` keyword other than
absent / literal False (another function, call form, non-literal value, **kwargs) is reported (PA2); in each allow-listed function
the prange loop bodies are scanned for (i) accumulators across iterations, (ii) reduction / scan calls, (iii) atomics (PA3); no
`math.fma` / `np.fma` / `numpy.fma` / imported `fma`. Self-tests on scratch copies (PA4): fastmath=True, a planted accumulator,
parallel=True on a function outside the allow-list, an fma call, plus a stale allow-list name.
(2) The M2 probe `a * b + c`, a = 1 + 2^-30, b = 1 - 2^-30, c = -1.0, compiled with `numba.njit` using the keyword set the scan found
on the step's decorators (cache dropped: the probe has no file cache), and evaluated by NumPy, returns 0.0 (contracted: -2^-60).
(3) thread_count (TC1-TC4): F-P start_h000, elem hints -1, one step of 1200 s, in two separate child processes run one after the
other, at NUMBA_NUM_THREADS = 1 and at Numba's default (>= 2): lon, lat, z, u, v, w, kelp_status, failure_reason, elem bitwise equal.
"""
import ast
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from p0lib import REPO

SRC = REPO / "src" / "parcels"
PACKAGES = [SRC / "gpu" / "step", SRC / "kelp" / "run", SRC / "kelp" / "io"]
NUMBA_NAMES = {"njit", "jit", "vectorize", "guvectorize", "cfunc"}
# PA1: (path relative to the repository root, def name) pairs that may carry parallel=True
ALLOW = (
    ("src/parcels/gpu/step/_cgrid.py", "_loop_interp_nemo_cgrid"),
    ("src/parcels/gpu/step/_search.py", "_gh_sample_stats"),
    ("src/parcels/gpu/step/_search.py", "_node_xyz_fill"),
    ("src/parcels/gpu/step/_search.py", "_grid_hash_nearest_batch"),
    ("src/parcels/gpu/step/_search.py", "_loop_find_containing_elements"),
)
# PA3 (ii): reduction / scan callee names (last dotted part)
REDUCTIONS = {
    "sum", "nansum", "prod", "nanprod", "mean", "nanmean", "average", "std", "nanstd", "var", "nanvar", "median", "nanmedian",
    "percentile", "nanpercentile", "quantile", "nanquantile", "cumsum", "nancumsum", "cumprod", "nancumprod", "dot", "vdot",
    "inner", "matmul", "einsum", "tensordot", "trace", "norm", "amin", "amax", "nanmin", "nanmax", "argmin", "argmax", "ptp",
    "min", "max",
}


# ------------------------------------------------------------------------------------------------- the scan
def _numba_locals(tree):
    """Local names bound to numba objects: {name: dotted origin} from `import numba [as nb]`, `from numba import x [as y]`,
    `from numba.cuda import jit`."""
    out = {}
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name == "numba" or a.name.startswith("numba."):
                    out[a.asname or a.name.split(".")[0]] = a.name
        elif isinstance(n, ast.ImportFrom) and n.module and (n.module == "numba" or n.module.startswith("numba.")):
            for a in n.names:
                out[a.asname or a.name] = f"{n.module}.{a.name}"
    return out


def _chain(node):
    """['numba', 'cuda', 'jit'] for numba.cuda.jit; None if the expression is not a dotted name."""
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        return [node.id, *reversed(parts)]
    return None


def _is_numba_compiler(expr, nb):
    ch = _chain(expr)
    if not ch or ch[0] not in nb:
        return None
    last = ch[-1] if len(ch) > 1 else nb[ch[0]].split(".")[-1]
    return last if last in NUMBA_NAMES else None


def _is_prange(call, nb):
    if not isinstance(call, ast.Call):
        return False
    ch = _chain(call.func)
    if not ch:
        return False
    last = ch[-1] if len(ch) > 1 else nb.get(ch[0], ch[0]).split(".")[-1]
    return last == "prange"


def _stores(node):
    """Names bound (Store context) anywhere under node, with the line of the binding."""
    return [(n.id, n.lineno) for n in ast.walk(node) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)]


def _names(node):
    return {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}


def _same(a, b):
    return ast.dump(a) == ast.dump(b)


def _scan_prange_body(fn, loop, nb, filename):
    """PA3 on one prange loop of the PA1 function fn."""
    out = []
    v = {n.id for n in ast.walk(loop.target) if isinstance(n, ast.Name)}
    before = {a.arg for a in [*fn.args.posonlyargs, *fn.args.args, *fn.args.kwonlyargs]}
    if fn.args.vararg:
        before.add(fn.args.vararg.arg)
    if fn.args.kwarg:
        before.add(fn.args.kwarg.arg)
    before |= {name for name, ln in _stores(fn) if ln < loop.lineno}
    where = f"{filename}:{fn.name}"

    def elem_target(t):
        return isinstance(t, ast.Subscript) and isinstance(t.value, ast.Name) and t.value.id in before and not (_names(t.slice) & v)

    for stmt in loop.body:
        for n in ast.walk(stmt):
            if isinstance(n, ast.AugAssign):
                t = n.target
                if isinstance(t, ast.Name) and t.id in before:
                    out.append(f"{where}:{n.lineno}: accumulator {t.id} {type(n.op).__name__}= across prange iterations")
                elif elem_target(t):
                    out.append(f"{where}:{n.lineno}: element of {t.value.id} updated by several prange iterations")
            elif isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.value, ast.BinOp):
                t, e = n.targets[0], n.value
                if isinstance(t, ast.Name) and t.id in before and (
                        (isinstance(e.left, ast.Name) and e.left.id == t.id) or (isinstance(e.right, ast.Name) and e.right.id == t.id)):
                    out.append(f"{where}:{n.lineno}: accumulator {t.id} = {ast.unparse(e)} across prange iterations")
                elif elem_target(t) and (_same(e.left, t) or _same(e.right, t)):
                    out.append(f"{where}:{n.lineno}: element of {t.value.id} updated by several prange iterations")
            elif isinstance(n, ast.BinOp) and isinstance(n.op, ast.MatMult):
                out.append(f"{where}:{n.lineno}: @ operator (reduction)")
            elif isinstance(n, ast.Call):
                f = n.func
                if isinstance(f, ast.Attribute) and f.attr in REDUCTIONS:
                    out.append(f"{where}:{n.lineno}: reduction / scan call {ast.unparse(f)}")
                elif isinstance(f, ast.Name) and f.id in {"sum", "min", "max"} and len(n.args) == 1 and not n.keywords:
                    out.append(f"{where}:{n.lineno}: reduction call {f.id}(iterable)")
                ch = _chain(f)
                if ch and any(p == "atomic" or p.startswith("atomic_") for p in ch):
                    out.append(f"{where}:{n.lineno}: atomic call {'.'.join(ch)}")
    return out


def scan(text: str, filename: str = "<src>"):
    """(problems, carries): problems of one module read under the path `filename` (relative to the repository root, PA2);
    carries = the allow-listed functions of this file that carry parallel=True."""
    tree = ast.parse(text, filename)
    nb = _numba_locals(tree)
    problems, carries = [], []
    allowed_here = {name for f, name in ALLOW if f == filename}
    defs = {n.name: n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    for name in sorted(allowed_here - set(defs)):
        problems.append(f"{filename}: allow-listed function {name} no longer exists (stale PA1 list)")
    ok_calls = set()                                     # decorator Call nodes whose parallel=True is allowed (PA1, PA2)
    for fn in defs.values():
        if fn.name in allowed_here:
            for d in fn.decorator_list:
                if isinstance(d, ast.Call) and _is_numba_compiler(d.func, nb):
                    for kw in d.keywords:
                        if kw.arg == "parallel" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                            ok_calls.add(id(d))
                            carries.append(fn.name)
    for n in ast.walk(tree):
        if isinstance(n, ast.Call):
            comp = _is_numba_compiler(n.func, nb)
            if comp:
                for kw in n.keywords:
                    lit_false = isinstance(kw.value, ast.Constant) and kw.value.value is False
                    lit_true = isinstance(kw.value, ast.Constant) and kw.value.value is True
                    if kw.arg == "fastmath" and not lit_false:
                        problems.append(f"{filename}:{n.lineno}: {comp}(fastmath={ast.unparse(kw.value)})")
                    if kw.arg == "parallel" and not lit_false and not (lit_true and id(n) in ok_calls):
                        problems.append(f"{filename}:{n.lineno}: {comp}(parallel={ast.unparse(kw.value)}) outside the allow-list")
                    if kw.arg is None:
                        problems.append(f"{filename}:{n.lineno}: {comp}(**kwargs) hides fastmath / parallel")
            ch = _chain(n.func)
            if ch and ch[-1] == "fma":
                problems.append(f"{filename}:{n.lineno}: call of {'.'.join(ch)}")
        elif isinstance(n, ast.Attribute) and n.attr == "fma":
            problems.append(f"{filename}:{n.lineno}: {ast.unparse(n)}")
    for name in sorted(allowed_here & set(defs)):
        fn = defs[name]
        for loop in [n for n in ast.walk(fn) if isinstance(n, ast.For) and _is_prange(n.iter, nb)]:
            problems += _scan_prange_body(fn, loop, nb, filename)
    return problems, sorted(carries)


def scan_source(text: str, filename: str = "<src>") -> list[str]:
    return scan(text, filename)[0]


def _module_file(dotted: str):
    p = SRC.parent / Path(*dotted.split("."))
    if p.with_suffix(".py").exists():
        return p.with_suffix(".py")
    if (p / "__init__.py").exists():
        return p / "__init__.py"
    return None


def _imports_of(path: Path):
    """src/parcels files imported directly by `path` (resolved to .py files)."""
    tree = ast.parse(path.read_text(), str(path))
    rel_pkg = ".".join(path.relative_to(SRC.parent).with_suffix("").parts[:-1])
    found = set()
    for n in ast.walk(tree):
        names = []
        if isinstance(n, ast.Import):
            names = [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom):
            if n.level:
                base = rel_pkg.split(".")
                base = base[: len(base) - (n.level - 1)]
                mod = ".".join([*base, *( [n.module] if n.module else [])])
            else:
                mod = n.module or ""
            names = [mod] + [f"{mod}.{a.name}" for a in n.names]
        for dotted in names:
            if dotted == "parcels" or dotted.startswith("parcels."):
                f = _module_file(dotted)
                if f is not None:
                    found.add(f)
    return found


def scan_targets():
    own = sorted(p for d in PACKAGES for p in d.rglob("*.py") if "__pycache__" not in p.parts)
    imported = set()
    for p in own:
        imported |= _imports_of(p)
    return own, sorted(imported - set(own))


# ------------------------------------------------------------------------------------------------- tests
def _rel(p: Path) -> str:
    return p.relative_to(REPO).as_posix()


def _all_targets():
    own, imported = scan_targets()
    return [*own, *imported]


def test_scan_covers_the_three_packages_and_what_they_import():
    own, imported = scan_targets()
    rels = {str(p.relative_to(SRC)) for p in own}
    assert {"gpu/step/_cpu.py", "gpu/step/interfaces.py", "kelp/run/interfaces.py", "kelp/io/interfaces.py"} <= rels, rels
    assert len(imported) > 0, "no imported src/parcels module found (resolver broken?)"


def test_parallel_true_only_on_the_allow_list_no_fastmath_no_fma_no_accumulator_reduction_or_atomic(record_property):
    problems, carries = [], []
    mods = _all_targets()
    missing = sorted({f for f, _ in ALLOW} - {_rel(p) for p in mods})
    assert not missing, f"allow-listed (PA1) modules not among the scanned modules: {missing}"
    for p in mods:
        pr, ca = scan(p.read_text(), _rel(p))
        problems += pr
        carries += [f"{_rel(p)}::{c}" for c in ca]
    record_property("n_modules_scanned", len(mods))
    record_property("allow_listed_with_parallel_true", f"{len(carries)} of {len(ALLOW)}: {carries}")
    assert not problems, f"{len(problems)} problems (v1.41 AU1 as amended by v1.45 PA1-PA3; M1, M5): " + "; ".join(problems[:8])
    assert {c.split("::")[0] + "::" + c.split("::")[1] for c in carries} <= {f"{f}::{n}" for f, n in ALLOW}


def _find_def(text, name):
    tree = ast.parse(text)
    for n in ast.walk(tree):
        if isinstance(n, ast.FunctionDef) and n.name == name:
            return n
    return None


def _plant_accumulator(text, name, stmt_before="acc = 0.0", stmt_in="acc += 1.0"):
    """Insert stmt_before before the first prange loop of def `name` and stmt_in as the first statement of its body."""
    fn = _find_def(text, name)
    assert fn is not None, f"{name} not found"
    nb = _numba_locals(ast.parse(text))
    loop = next(n for n in ast.walk(fn) if isinstance(n, ast.For) and _is_prange(n.iter, nb))
    lines = text.split("\n")
    body0 = loop.body[0]
    lines.insert(body0.lineno - 1, (" " * body0.col_offset) + stmt_in.replace("\n", "\n" + " " * body0.col_offset))
    lines.insert(loop.lineno - 1, " " * loop.col_offset + stmt_before)
    return "\n".join(lines)


def test_scan_self_test_reports_planted_fastmath_accumulator_parallel_outside_list_and_fma(tmp_path):
    own, _ = scan_targets()
    cand = [p for p in own if re.search(r"@(?:numba\.)?njit\(", p.read_text())]
    assert cand, "no module with an @njit( decorator to plant into (the self-test needs one real module)"
    src = cand[0]
    text = src.read_text()
    rel = _rel(src)
    scratch = tmp_path / "module_copy.py"
    shutil.copy2(src, scratch)
    assert scan_source(text, rel) == [], "the unplanted copy must report nothing"
    # (a) fastmath
    planted = re.sub(r"(@(?:numba\.)?njit\()", r"\1fastmath=True, ", text, count=1)
    assert planted != text
    scratch.write_text(planted)
    rep = scan_source(scratch.read_text(), rel)
    assert any("fastmath=True" in q for q in rep), rep
    # (d) fma
    fma = text + "\nimport math\n_x = math.fma(1.0, 2.0, 3.0)\n"
    assert any("fma" in q for q in scan_source(fma, rel))
    # aliases, bare decorators
    alias = "import numba as nb\nfrom numba import njit as fast\n@nb.njit(fastmath=True)\ndef f(x):\n    return x\n@fast(fastmath={'fast'})\ndef g(x):\n    return x\n"
    assert len(scan_source(alias, "a")) == 2, "import aliases are resolved"
    ok = "import numba\n@numba.njit(fastmath=False, cache=True)\ndef f(x):\n    return x\n@numba.njit\ndef g(x):\n    return x\n"
    assert scan_source(ok, "ok") == [], "fastmath=False and bare decorators are accepted"
    # (b) accumulator in one allow-listed function, scanned under its own path
    f0, n0 = ALLOW[2]
    assert (REPO / f0).is_file(), f"{f0} missing (allow-listed module)"
    stext = (REPO / f0).read_text()
    assert _find_def(stext, n0) is not None, f"{n0} missing from {f0}"
    assert scan_source(stext, f0) == [], "the unplanted allow-listed module must report nothing"
    acc = _plant_accumulator(stext, n0)
    rep = scan_source(acc, f0)
    assert any("accumulator acc" in q for q in rep), rep
    elem = _plant_accumulator(stext, n0, stmt_before="pass", stmt_in="out[0, 0] += 1.0")
    assert any("element of out" in q for q in scan_source(elem, f0)), scan_source(elem, f0)
    red = _plant_accumulator(stext, n0, stmt_before="pass", stmt_in="s_red = np.sum(out[0])")
    assert any("reduction" in q for q in scan_source(red, f0)), scan_source(red, f0)
    loc = _plant_accumulator(stext, n0, stmt_before="pass", stmt_in="t_loc = 0.0\nt_loc = t_loc + 1.0")
    # a per-iteration local (first bound inside the body) is not an accumulator: indent of the loop body is what it is
    assert not [q for q in scan_source(loc, f0) if "t_loc" in q], scan_source(loc, f0)
    # (c) parallel=True outside the allow-list (an unlisted numba function of the allow-listed module, else any other)
    listed = {(f, n) for f, n in ALLOW}
    done = False
    for p in [REPO / f0, *cand]:
        ptext = p.read_text()
        for fn in ast.walk(ast.parse(ptext)):
            if not isinstance(fn, ast.FunctionDef) or (_rel(p), fn.name) in listed or not fn.decorator_list:
                continue
            d = fn.decorator_list[0]
            lines = ptext.split("\n")
            ln = lines[d.lineno - 1]
            if re.fullmatch(r"\s*@(?:numba\.)?njit\(.*\)\s*", ln):
                lines[d.lineno - 1] = ln.replace("njit(", "njit(parallel=True, ", 1)
            elif re.fullmatch(r"\s*@(?:numba\.)?njit\s*", ln):
                lines[d.lineno - 1] = ln.rstrip() + "(parallel=True)"
            else:
                continue
            rep = scan_source("\n".join(lines), _rel(p))
            assert any("parallel=True" in q and "outside the allow-list" in q for q in rep), (fn.name, rep)
            done = True
            break
        if done:
            break
    assert done, "no numba function outside the allow-list found to plant parallel=True on"
    # PA2 forms
    assert any("parallel" in q for q in scan_source("import numba\ndef f(x):\n    return x\ng = numba.njit(parallel=True)(f)\n", "c"))
    assert any("parallel" in q for q in scan_source("import numba\nP = True\n@numba.njit(parallel=P)\ndef f(x):\n    return x\n", "c"))
    assert scan_source("import numba\n@numba.njit(parallel=False)\ndef f(x):\n    return x\n@numba.njit\ndef g(x):\n    return x\n", "c") == []
    # stale allow-list name: a scratch copy with _node_xyz_fill renamed, scanned under the original path
    renamed = stext.replace(f"def {n0}(", f"def {n0}_renamed(")
    assert renamed != stext
    rep = scan_source(renamed, f0)
    assert any(n0 in q and "no longer exists" in q for q in rep), rep


def _step_decorator_keywords():
    """{keyword: literal} union over the numba decorators of every module under the step package (literal constants only)."""
    kws = {}
    for p in sorted((SRC / "gpu" / "step").glob("*.py")):
        tree = ast.parse(p.read_text())
        nb = _numba_locals(tree)
        for n in ast.walk(tree):
            if isinstance(n, ast.Call) and _is_numba_compiler(n.func, nb):
                for kw in n.keywords:
                    if kw.arg and isinstance(kw.value, ast.Constant):
                        kws[kw.arg] = kw.value.value
    return kws


def test_m2_probe_a_times_b_plus_c_is_not_contracted_numba_and_numpy(record_property):
    numba = pytest.importorskip("numba")
    kws = {k: v for k, v in _step_decorator_keywords().items() if k != "cache"}
    record_property("decorator_keywords", {k: str(v) for k, v in kws.items()})
    a, b, c = 1.0 + 2.0 ** -30, 1.0 - 2.0 ** -30, -1.0

    def probe(x, y, z):
        return x * y + z

    for extra in (kws, {**kws, "fastmath": False}):
        f = numba.njit(**extra)(probe)
        got = f(a, b, c)
        assert got == 0.0 and np.float64(got).tobytes() == np.float64(0.0).tobytes(), f"numba {extra}: {got!r} (contracted: {-2.0 ** -60!r})"
    arr = np.array([a]) * np.array([b]) + np.array([c])
    assert arr[0] == 0.0 and arr.tobytes() == np.zeros(1).tobytes(), f"NumPy: {arr[0]!r}"


# ------------------------------------------------------------------------------------------------- (3) thread_count
CHILD = Path(__file__).resolve().parent / "scripts" / "g21a_thread_child.py"
FLOAT_KEYS = ("lon", "lat", "z", "u", "v", "w")
INT_KEYS = ("kelp_status", "failure_reason", "elem")


def _run_child(tmp_path, tag, threads):
    env = dict(os.environ)
    env.pop("NUMBA_DISABLE_JIT", None)
    if threads is None:
        env.pop("NUMBA_NUM_THREADS", None)
    else:
        env["NUMBA_NUM_THREADS"] = str(threads)
    out = tmp_path / f"child_{tag}.npz"
    r = subprocess.run([sys.executable, str(CHILD), str(out)], env=env, cwd=tmp_path, capture_output=True, text=True)
    if r.returncode != 0:
        pytest.fail(f"child {tag} (NUMBA_NUM_THREADS={threads}) exited {r.returncode}: " + (r.stderr.strip().splitlines() or ["(no stderr)"])[-1][:300]
                    + " | tail: " + r.stderr.strip()[-600:])
    with np.load(out, allow_pickle=False) as z:
        return {k: z[k] for k in z.files}


def compare_children(a, b):
    """TC3 (2), (3): problems of the comparison of two child result dicts."""
    bad = []
    for k in (*FLOAT_KEYS, *INT_KEYS):
        x, y = a[k], b[k]
        if x.dtype != y.dtype or x.shape != y.shape:
            bad.append(f"{k}: dtype / shape {x.dtype}{x.shape} vs {y.dtype}{y.shape}")
            continue
        if k in FLOAT_KEYS:
            same = np.array_equal(np.ascontiguousarray(x).view(np.uint64), np.ascontiguousarray(y).view(np.uint64))
        else:
            same = np.array_equal(x, y)
        if not same:
            n = int((np.ascontiguousarray(x).view(np.uint8).reshape(len(x), -1) != np.ascontiguousarray(y).view(np.uint8).reshape(len(y), -1)).any(axis=1).sum())
            bad.append(f"{k}: {n} elements differ")
    for k in ("lon", "lat", "z"):
        for tag, d in (("A", a), ("B", b)):
            if not np.isfinite(d[k]).all():
                bad.append(f"{k} not finite in child {tag}")
    return bad


def test_comparison_self_test_detects_one_ulp_and_one_element_id():
    base = {k: np.linspace(0.5, 1.5, 7) for k in FLOAT_KEYS}
    base.update({k: np.arange(7, dtype=np.int32) for k in INT_KEYS})
    assert compare_children(base, {k: v.copy() for k, v in base.items()}) == []
    one = {k: v.copy() for k, v in base.items()}
    one["lon"][3] = np.nextafter(one["lon"][3], 2.0)
    assert any(q.startswith("lon") for q in compare_children(base, one))
    two = {k: v.copy() for k, v in base.items()}
    two["elem"][2] += 1
    assert any(q.startswith("elem") for q in compare_children(base, two))


def test_step_result_is_bitwise_independent_of_the_numba_thread_count(tmp_path, record_property):
    """TC1-TC4: start_h000, two child processes one after the other (1 thread, then Numba's default)."""
    import gc
    import p2lib
    for fn in (p2lib.step_mesh, p2lib.get_mesh, p2lib.record_velocity_fixw):     # memory: the suite's parent process holds ~6 GB (MP1);
        fn.cache_clear()                                                          # the children (1.3 GB each) must fit beside it
    p2lib.record_velocity.cache_clear()                                           # (the parity records the PX5 tests cached in this process)
    gc.collect()
    a = _run_child(tmp_path, "A", 1)
    b = _run_child(tmp_path, "B", None)
    for tag, d in (("A", a), ("B", b)):
        record_property(f"threads_{tag}", int(d["get_num_threads"]))
        record_property(f"threading_layer_{tag}", str(d["threading_layer"]))
        record_property(f"alive_before_after_{tag}", [int(d["alive_before"]), int(d["alive_after"])])
        record_property(f"wall_s_{tag}", float(d["wall_s"]))
    assert int(a["get_num_threads"]) == 1, f"child A ran {int(a['get_num_threads'])} threads"
    assert int(b["get_num_threads"]) >= 2, f"child B ran {int(b['get_num_threads'])} thread(s): the comparison would run a result against itself"
    bad = compare_children(a, b)
    assert not bad, "result depends on the thread count (v1.45 TC3): " + "; ".join(bad)
