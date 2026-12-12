"""Scanners of the G4.3 files (MERGE_SPEC v1.48 FK8-FK11, v1.52 RG3, RG7, v1.55 SU2, WF1, v1.47 HD3; tolerances P4.G4.3). No assert here (class "other"
otherwise); each scanner returns a list of findings (strings); the test files assert the list is empty (the real build) or non-empty (a scratch planting).
"""
from __future__ import annotations

import ast
import importlib
import importlib.util
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]

# ------------------------------------------------------------------------------------------------- PTX (FK9, FK11 (1), RG3)
FLOAT_TYPES = re.compile(r"\.(f16|f16x2|bf16|f32|f64)\b")
FORBIDDEN_WORDS = re.compile(r"(^|\.)(fma|rcp|rsqrt|ex2|lg2|approx|ftz|sin|cos|tanh)(\.|$)")
_CMP = r"(eq|ne|lt|le|gt|ge|equ|neu|ltu|leu|gtu|geu|num|nan)"
ALLOWED = [
    re.compile(r"^(add|sub|mul|div|sqrt)\.rn\.f64$"),
    re.compile(r"^(neg|abs)\.f64$"),
    re.compile(rf"^setp\.{_CMP}(\.(and|or|xor))?\.f64$"),
    re.compile(r"^selp\.f64$"),
    re.compile(r"^mov\.(f64|b64)$"),
    re.compile(r"^(ld|st)(\.(param|global|local|const|shared|volatile|nc|v2|v4|wt|wb|cg|cs|ca|lu|cv))*\.(f64|f32|b64)$"),
    re.compile(r"^cvt\.f64\.f32$"),
    re.compile(r"^cvt\.rn\.f64\.(s32|s64|u32|u64)$"),
    re.compile(r"^cvt\.f64\.(s32|s64|u32|u64)$"),
    re.compile(r"^cvt\.rmi\.f64\.f64$"),
    re.compile(r"^cvt\.rzi\.(s32|s64)\.f64$"),
    re.compile(r"^testp\.[a-z]+\.f64$"),
]


def ptx_instructions(ptx: str) -> list[tuple[int, str]]:
    """(line number, mnemonic) of every instruction of a PTX text (directives, labels, comments and braces skipped; a predicate prefix removed)."""
    out = []
    for n, line in enumerate(ptx.splitlines()):
        s = line.split("//")[0].strip()
        if not s or s.startswith((".", "{", "}", "$", "/*")) or s.endswith(":"):
            continue
        s = re.sub(r"^@!?%\w+\s+", "", s)
        mnem = s.split()[0].rstrip(";")
        out.append((n, mnem))
    return out


def is_float_instruction(m: str) -> bool:
    return bool(FLOAT_TYPES.search(m)) or bool(FORBIDDEN_WORDS.search(m))


def ptx_forbidden(ptx: str) -> list[str]:
    """FK9: every floating-point instruction of the PTX that is not on the allowed list ("<mnemonic> (line n)")."""
    bad = []
    for n, m in ptx_instructions(ptx):
        if not is_float_instruction(m):
            continue
        if any(a.match(m) for a in ALLOWED):
            continue
        bad.append(f"{m} (line {n})")
    return bad


def ptx_fp_mnemonics(ptx: str) -> list[str]:
    return [m for _, m in ptx_instructions(ptx) if is_float_instruction(m)]


def hash_kernel_problems(ptx: str) -> list[str]:
    """RG3 / RG7: no `shr.s64`; no floating-point arithmetic before the first `cvt.rn.f64.u64` (loads, stores and moves of floats are not arithmetic)."""
    out = []
    ins = ptx_instructions(ptx)
    for n, m in ins:
        if m.startswith("shr.s"):
            out.append(f"{m} (line {n}): the hash needs logical shifts (shr.u64)")
    first_cvt = next((n for n, m in ins if m == "cvt.rn.f64.u64"), None)
    for n, m in ins:
        if is_float_instruction(m) and not m.startswith(("ld", "st", "mov")) and m != "cvt.rn.f64.u64":
            if first_cvt is None or n < first_cvt:
                out.append(f"{m} (line {n}): a floating-point instruction before the first cvt.rn.f64.u64")
    return out


# ------------------------------------------------------------------------------------------------- LLVM IR of the production build (FK11 (2))
ALLOWED_LIBDEVICE = {"__nv_cos", "__nv_sin", "__nv_acos", "__nv_asin", "__nv_log", "__nv_fmod", "__nv_floor", "__nv_dmul_rn", "__nv_dadd_rn",
                     "__nv_ddiv_rn", "__nv_dsqrt_rn", "__nv_fabs"}
FLAG = re.compile(r"\b(fast|contract|afn|reassoc)\b")


def ir_findings(ir: str) -> list[str]:
    out = []
    for n, line in enumerate(ir.splitlines()):
        s = line.strip()
        if not s or s.startswith((";", "declare", "attributes", "!", "source_filename", "target", "define", "@")):
            continue
        m = FLAG.search(s)
        if m:
            out.append(f"fast-math flag '{m.group(1)}' (line {n}): {s[:100]}")
    for m in re.finditer(r"llvm\.(fma|fmuladd)\b[\w.]*", ir):
        out.append(f"{m.group(0)}")
    syms = sorted(set(re.findall(r'@"?(__nv_\w+)"?', ir)))
    for s in syms:
        if s not in ALLOWED_LIBDEVICE:
            out.append(f"libdevice symbol {s} is not in FK11 (2)'s set")
    return out


# ------------------------------------------------------------------------------------------------- source scan (FK8, FK11 (3), SU2, WF1)
MATH_FORBIDDEN = {"cos", "sin", "tan", "acos", "asin", "atan", "atan2", "log", "log2", "log10", "exp", "sqrt", "pow", "hypot", "cosh", "sinh", "tanh"}
NUMPY_CASTS = {"uint64", "int64", "uint32", "int32", "float64", "int8", "uint8", "int16"}
FOREIGN_ARRAY_LIBS = {"torch", "cupy", "jax", "tensorflow", "mxnet", "pytorch"}
ATOMIC_OK_TOKENS = ("count", "counter", "cnt", "list", "index", "idx", "n_", "flag", "mask", "bin")


def _dotted(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        b = _dotted(node.value)
        return None if b is None else f"{b}.{node.attr}"
    return None


def _is_cuda_jit(node) -> bool:
    d = _dotted(node.func if isinstance(node, ast.Call) else node)
    return d in ("cuda.jit", "numba.cuda.jit")


def _is_njit(node) -> bool:
    d = _dotted(node.func if isinstance(node, ast.Call) else node)
    return d in ("njit", "numba.njit", "numba.jit", "jit") or (d or "").endswith(".njit")


def _lit(kw: ast.keyword, value) -> bool:
    return isinstance(kw.value, ast.Constant) and kw.value.value is value


def source_findings(src: str, where: str, is_math_wrapper: bool = False) -> list[str]:
    """FK11 (3) / FK8 / SU2 on one module's text."""
    tree = ast.parse(src)
    out = []
    jit_funcs = []
    for n in ast.walk(tree):
        decos = []
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            decos = n.decorator_list
            if any(_is_cuda_jit(d) for d in decos):
                jit_funcs.append(n)
            for d in decos:
                if _is_cuda_jit(d) and not isinstance(d, ast.Call):
                    out.append(f"{where}:{d.lineno}: bare cuda.jit without fastmath=False, lto=False, cache=True")
        if isinstance(n, ast.Call) and _is_cuda_jit(n):
            kws = {k.arg: k for k in n.keywords}
            if any(k.arg is None for k in n.keywords):
                out.append(f"{where}:{n.lineno}: cuda.jit call with **")
            if "fastmath" not in kws or not _lit(kws["fastmath"], False):
                out.append(f"{where}:{n.lineno}: cuda.jit without literal fastmath=False")
            if "lto" not in kws or not _lit(kws["lto"], False):
                out.append(f"{where}:{n.lineno}: cuda.jit without literal lto=False")
            if "cache" not in kws or not _lit(kws["cache"], True):
                out.append(f"{where}:{n.lineno}: cuda.jit without literal cache=True")
            if "opt" in kws:
                out.append(f"{where}:{n.lineno}: cuda.jit with opt=")
        if isinstance(n, ast.Call) and _is_njit(n):
            kws = {k.arg: k for k in n.keywords}
            if "cache" not in kws or not _lit(kws["cache"], True):
                out.append(f"{where}:{n.lineno}: njit without literal cache=True (SU2)")
            if "fastmath" in kws and not _lit(kws["fastmath"], False):
                out.append(f"{where}:{n.lineno}: njit with fastmath other than False")
        if isinstance(n, ast.FunctionDef) and any(_is_njit(d) and not isinstance(d, ast.Call) for d in decos):
            out.append(f"{where}:{n.lineno}: bare njit without cache=True (SU2)")
        if isinstance(n, ast.Call):
            d = _dotted(n.func) or ""
            if d.startswith(("cuda.atomic.", "numba.cuda.atomic.")) and n.args:
                arr = ast.unparse(n.args[0]).lower()
                if not any(t in arr for t in ATOMIC_OK_TOKENS):
                    out.append(f"{where}:{n.lineno}: {d} on '{arr}' (not recognisably an integer counter: float atomics are forbidden, M5)")
            if "libdevice" in d and re.search(r"(_rz|_ru|_rd)$|fast", d.split(".")[-1]):
                out.append(f"{where}:{n.lineno}: libdevice call {d} (directed rounding or fast variant)")
    for f in jit_funcs:
        for n in ast.walk(f):
            if not isinstance(n, ast.Call):
                continue
            d = _dotted(n.func) or ""
            tail = d.split(".")[-1]
            if d in ("float32", "np.float32", "numpy.float32") or (isinstance(n.func, ast.Attribute) and n.func.attr == "astype"
                                                                  and n.args and "float32" in ast.unparse(n.args[0])):
                out.append(f"{where}:{n.lineno}: float32 cast in device code")
            if d.startswith("math.") and not is_math_wrapper and tail in MATH_FORBIDDEN:
                out.append(f"{where}:{n.lineno}: {d} outside the transcendental wrapper module")
            if d.startswith(("np.", "numpy.")) and not is_math_wrapper and tail not in NUMPY_CASTS:
                out.append(f"{where}:{n.lineno}: {d} call in device code outside the wrapper module")
    return out


def import_findings(src: str, where: str) -> list[str]:
    """WF1: no torch / cupy / other array library import."""
    out = []
    for n in ast.walk(ast.parse(src)):
        mods = []
        if isinstance(n, ast.Import):
            mods = [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom) and n.module and n.level == 0:
            mods = [n.module]
        for m in mods:
            if m.split(".")[0] in FOREIGN_ARRAY_LIBS:
                out.append(f"{where}:{n.lineno}: import {m}")
    return out


def _attribute_of_importable_parent(name: str) -> bool:
    """D-219: True only when `name` = "<parent>.<attr>", the parent module imports fine and has the attribute `attr` (a class, function or constant)."""
    parent, _, attr = name.rpartition(".")
    if not parent:
        return False
    try:
        mod = importlib.import_module(parent)
    except Exception:                                      # noqa: BLE001 (a parent that fails to import is not a resolution)
        return False
    return hasattr(mod, attr)


def module_file(name: str) -> Path | None:
    """The .py file of module `name`. None for a module without a .py origin. A name that is not a module is skipped (None) only when it is an attribute
    of a parent module that imports fine (`from parcels.gpu.interfaces import WSource`); a name that resolves to nothing raises ModuleNotFoundError (D-219)."""
    try:
        spec = importlib.util.find_spec(name)
    except Exception as e:                                 # noqa: BLE001 (ModuleNotFoundError of a non-package parent; an ImportError of a parent that fails to import)
        if _attribute_of_importable_parent(name):
            return None
        raise ModuleNotFoundError(f"the scan cannot resolve {name!r}: neither a module nor an attribute of an importable parent module ({type(e).__name__}: {e})",
                                  name=name) from e
    if spec is None:
        if _attribute_of_importable_parent(name):
            return None
        raise ModuleNotFoundError(f"the scan cannot resolve {name!r}: neither a module nor an attribute of an importable parent module", name=name)
    return Path(spec.origin) if spec.origin and spec.origin.endswith(".py") else None


def package_closure(module_names, prefix="parcels.gpu") -> dict[str, Path]:
    """The modules of `module_names` and, transitively, the modules of the `prefix` package they import (absolute or relative)."""
    seen: dict[str, Path] = {}
    todo = list(module_names)
    while todo:
        m = todo.pop()
        if m in seen:
            continue
        f = module_file(m)
        if f is None:
            continue
        seen[m] = f
        pkg = m.rsplit(".", 1)[0] if f.name != "__init__.py" else m
        for n in ast.walk(ast.parse(f.read_text())):
            if isinstance(n, ast.ImportFrom):
                if n.level:
                    base = pkg.split(".")
                    base = base[: len(base) - (n.level - 1)]
                    root = ".".join(base + ([n.module] if n.module else []))
                else:
                    root = n.module or ""
                if root.startswith(prefix):
                    todo.append(root)
                    for a in n.names:
                        todo.append(f"{root}.{a.name}")
            elif isinstance(n, ast.Import):
                todo += [a.name for a in n.names if a.name.startswith(prefix)]
    return seen


def pixi_default_dependencies() -> set[str]:
    """Every dependency name of pixi.toml that the default environment (and the package's own tables) holds."""
    import tomllib
    data = tomllib.loads((REPO / "pixi.toml").read_text())
    feats = data.get("environments", {}).get("default", {}).get("features", [])
    names: set[str] = set()

    def grab(tbl):
        if isinstance(tbl, dict):
            names.update(k.lower() for k in tbl)

    grab(data.get("dependencies"))
    grab(data.get("pypi-dependencies"))
    for sec in ("host-dependencies", "run-dependencies", "build-dependencies"):
        grab(data.get("package", {}).get(sec))
    for f in feats:
        fd = data.get("feature", {}).get(f, {})
        grab(fd.get("dependencies"))
        grab(fd.get("pypi-dependencies"))
        for tgt in fd.get("target", {}).values():
            grab(tgt.get("dependencies"))
    return names
