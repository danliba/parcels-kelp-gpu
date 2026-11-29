"""Helpers of the G4.5 files of the gpu suite (P4-T4e; MERGE_SPEC v1.55 TM1-TM3, SU1-SU3, v1.60 LT1-LT3, v1.64 PB2 / PB5).

RULES (as _gpulib): no assert / pytest.fail here (class "other" outside a test file); helpers return data or lists of findings; the tests assert.
"""
from __future__ import annotations

import ast
import functools
import json
import math
import os
import subprocess
import tempfile
from pathlib import Path

import numpy as np

import _gpulib as G
from p0lib import REPO

JIT_CHILD = Path(__file__).resolve().parent / "scripts" / "gpu_g45_jit_child.py"
STEP_KERNEL = "_kelp_step_kernel"
MAX_CHUNK = 262_144
BLOCK = 128


# ------------------------------------------------------------------------------------------------- LaunchStats rows
def rows(launch_stats: dict) -> list[dict]:
    """The launches of a LaunchStats JSON ((name, step_i, n_threads, event_s, host_s, compiled) tuples) as dicts."""
    return [dict(name=r[0], step=r[1], n=r[2], event_s=r[3], host_s=r[4], compiled=r[5]) for r in launch_stats["launches"]]


def timed(rs: list[dict]) -> list[dict]:
    return [r for r in rs if not r["compiled"]]


def step_launches(rs: list[dict]) -> list[dict]:
    return [r for r in rs if r["name"] == STEP_KERNEL and r["step"] >= 0]


def per_step_sums(rs: list[dict]) -> dict[int, float]:
    """Kernel time of each step (the sum of its timed step-kernel chunks), s."""
    out: dict[int, float] = {}
    for r in timed(step_launches(rs)):
        out[r["step"]] = out.get(r["step"], 0.0) + r["event_s"]
    return out


def percentile(values, q: float) -> float:
    return float(np.percentile(np.asarray(values, np.float64), q, method="linear"))


# ------------------------------------------------------------------------------------------------- timed device_step (parent process)
def timed_step(max_chunk=None, n=None, block_size=None):
    """One device_step of the W10 10k set (scratch scenario, LT1 / TM2) with a `timings` list; returns (chunk elapsed times in s, the
    number of (start, end) pairs, n_list). No assert here."""
    import _g42lib as L
    import parcels.gpu.cuda.interfaces as ci
    import parcels.kelp.run.interfaces as ri
    import p2lib
    cuda = G.cuda_module()
    gm = G.gpu_step_mesh()
    a, b = L.records01()
    rel = p2lib.release_set()
    if n is not None:
        rel = rel[:n]
    host = L.host_soa_from(rel[:, 0], rel[:, 1], rel[:, 2])
    dsoa = ci.allocate_device_soa(len(rel))
    ci.soa_to_device(dsoa, host)
    ft = G.file_times()
    sc = ci.step_scalars(ri.resolve_time_bracket(0.0, ft, "stop", 1), ri.velocity_payload(0.0, ft, "stop", 1), G.DT, 1.0)
    stream = cuda.stream()
    timings: list = []
    ci.device_step(dsoa, gm, a, b, sc, stream=stream, max_chunk=max_chunk, block_size=block_size, timings=timings)
    stream.synchronize()
    secs = []
    for e0, e1 in timings:
        e1.synchronize()
        secs.append(cuda.event_elapsed_time(e0, e1) / 1000.0)
    return secs, len(timings), int(dsoa.n_list)


# ------------------------------------------------------------------------------------------------- the clock scanner (TM1, LT3)
_CLOCK_ATTRS = {("time", "time"), ("time", "time_ns")}
_DATETIME_NOW = {"now", "utcnow", "today"}


def _dotted(node) -> str | None:
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
        return ".".join(reversed(parts))
    return None


class _Scope(ast.NodeVisitor):
    """Collects the assignments of ONE scope (nested function bodies excluded)."""

    def __init__(self):
        self.assigns: list[tuple[list[str], ast.AST]] = []

    def visit_FunctionDef(self, node):                       # noqa: N802
        pass

    visit_AsyncFunctionDef = visit_FunctionDef
    visit_Lambda = visit_FunctionDef
    visit_ClassDef = visit_FunctionDef

    def visit_Assign(self, node):                            # noqa: N802
        names = [d for t in node.targets for d in ([_dotted(t)] if _dotted(t) else [_dotted(e) for e in getattr(t, "elts", []) if _dotted(e)])]
        self.assigns.append((names, node.value))
        self.generic_visit(node)

    def visit_AnnAssign(self, node):                         # noqa: N802
        if node.value is not None and _dotted(node.target):
            self.assigns.append(([_dotted(node.target)], node.value))
        self.generic_visit(node)


def clock_findings(source: str, label: str = "<source>") -> list[str]:
    """TM1 / LT3: every subtraction one of whose operands is, directly or through a local name (or dotted attribute) assigned in the same scope or at module
    level, the result of `time.time()` / `time.time_ns()` / `datetime.now()` (also `datetime.datetime.now()`, `utcnow`, `from time import time`).
    Returns "<label>:<line>: <what>" strings."""
    tree = ast.parse(source)
    mod_aliases = {"time"}                                   # names bound to the time module
    func_aliases: set[str] = set()                           # names bound to time.time
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name == "time":
                    mod_aliases.add(a.asname or "time")
        elif isinstance(n, ast.ImportFrom) and n.module == "time":
            for a in n.names:
                if a.name in ("time", "time_ns"):
                    func_aliases.add(a.asname or a.name)

    def is_clock(node) -> bool:
        if not isinstance(node, ast.Call):
            return False
        f = node.func
        if isinstance(f, ast.Name):
            return f.id in func_aliases
        if isinstance(f, ast.Attribute):
            if f.attr in ("time", "time_ns") and isinstance(f.value, ast.Name) and f.value.id in mod_aliases:
                return True
            if f.attr in _DATETIME_NOW:
                base = _dotted(f.value) or ""
                return base.rsplit(".", 1)[-1] in ("datetime", "date")
        return False

    findings: set[tuple[int, int, str]] = set()
    scopes = (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)

    def walk_scope(node, nested):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, scopes):
                nested.append(child)
                continue
            yield child
            yield from walk_scope(child, nested)

    def scan(scope_root, inherited: set[str]):
        body = [ast.Expr(value=scope_root.body)] if isinstance(scope_root, ast.Lambda) else list(scope_root.body)
        sv = _Scope()
        for stmt in body:
            sv.visit(stmt)
        tainted = set(inherited)
        for _ in range(3):                                   # a few rounds: aliases of tainted names
            for names, value in sv.assigns:
                if is_clock(value) or (isinstance(value, (ast.Name, ast.Attribute)) and _dotted(value) in tainted):
                    tainted.update(names)

        def bad(node) -> bool:
            return is_clock(node) or (isinstance(node, (ast.Name, ast.Attribute)) and _dotted(node) in tainted)

        nested: list = []
        for stmt in body:
            if isinstance(stmt, scopes):
                nested.append(stmt)
                continue
            for node in [stmt, *walk_scope(stmt, nested)]:
                if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Sub) and (bad(node.left) or bad(node.right)):
                    findings.add((node.lineno, node.col_offset, "difference of two wall-clock values"))
                elif isinstance(node, ast.AugAssign) and isinstance(node.op, ast.Sub) and bad(node.value):
                    findings.add((node.lineno, node.col_offset, "wall-clock value subtracted in place"))
        for n in nested:
            scan(n, tainted)

    scan(tree, set())
    return [f"{label}:{ln}: {what}" for ln, _, what in sorted(findings)]


def python_files(*relative_roots: str) -> list[Path]:
    out = []
    for r in relative_roots:
        p = REPO / r
        out += sorted(f for f in p.rglob("*.py") if "__pycache__" not in f.parts)
    return out


def scan_tree(*relative_roots: str) -> tuple[list[Path], list[str]]:
    files = python_files(*relative_roots)
    findings: list[str] = []
    for f in files:
        findings += clock_findings(f.read_text(), str(f.relative_to(REPO)))
    return files, findings


# ------------------------------------------------------------------------------------------------- cold / warm JIT children (SU1)
def _count_files(d: Path) -> int:
    return sum(1 for p in d.rglob("*") if p.is_file())


def run_jit_child(cache_dir: Path, out: Path, timeout=3600) -> dict:
    G.release_parent_context()
    env = {k: v for k, v in os.environ.items() if not k.startswith("PARCELS_KELP_")}
    env["PARCELS_KELP_DEVICE"] = "cuda"
    env["NUMBA_CACHE_DIR"] = str(cache_dir)
    cmd = [str(REPO / "orchestra" / "bin" / "run"), "python", str(JIT_CHILD), "--out", str(out)]
    p = subprocess.run(cmd, cwd=str(REPO), env=env, capture_output=True, text=True, timeout=timeout)
    data = None
    if out.exists():
        try:
            data = json.loads(out.read_text())
        except ValueError:
            data = None
    return {"rc": p.returncode, "tail": f"rc={p.returncode}\n{p.stdout[-1500:]}\n{p.stderr[-2500:]}", "json": data}


@functools.cache
def jit_pair() -> dict:
    """Cold run (empty NUMBA_CACHE_DIR, new process), then warm run (the same directory, another new process). Cached for the session."""
    root = Path(tempfile.mkdtemp(prefix="g45_jit_"))
    cache = root / "numba_cache"
    cache.mkdir()
    n0 = _count_files(cache)
    cold = run_jit_child(cache, root / "cold.json")
    n_cold = _count_files(cache)
    warm = run_jit_child(cache, root / "warm.json")
    n_warm = _count_files(cache)
    return {"cold": cold, "warm": warm, "files_before": n0, "files_after_cold": n_cold, "files_after_warm": n_warm, "cache_dir": str(cache)}


def total_jit(j: dict) -> float:
    return float(sum(j["jit_s"].values()))


def finite_nonneg(values) -> bool:
    return all(isinstance(v, (int, float)) and math.isfinite(v) and v >= 0 for v in values)
