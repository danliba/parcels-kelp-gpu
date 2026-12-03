"""P5a G2.1c backend_scan (tolerances.yaml P5a.G2.1c backend_scan; MERGE_SPEC v1.75 GB1, GB4). Exact: count of findings == 0.

Static AST scan, no run, no data. The grid-agnostic modules (GB4) import no grid-specific module (GB1's list); only the backend
registry module parcels.gpu.backend._registry (the ALLOW-LIST below) may import them:

  scanned (grid-agnostic): parcels.kelp.run._run, parcels.kelp.io._io, parcels.gpu.device._device, parcels.gpu.rng.* and
      parcels.gpu.stream.* (every .py file of those packages), parcels.gpu.cuda._step (its skeleton part, i.e. the whole module
      after GB5's move of the grid device functions to _nemo), _devrun, _ledger, _context, _rngdev;
  forbidden: parcels.gpu.step._cgrid, parcels.gpu.step._search, parcels.gpu.step._cpu, parcels.kelp._conversion,
      parcels.gpu._wfield, parcels.gpu.cuda._nemo (and anything below them);
  forms found: `import x[.y]`, `from x import y` (x or x.y forbidden, so `from parcels.gpu.step import _cgrid` is found),
      relative imports (resolved against the importing module's package), imports anywhere in the module (function level,
      TYPE_CHECKING blocks), `importlib.import_module("...")` and `__import__("...")` with a literal name.

The scan is meaningful only once the registry exists (the allow-list names it, GB2 / GB4): every test starts by requiring
src/parcels/gpu/backend/_registry.py, so none of them passes on the stubs. Planted sources (a scratch copy of the scanned
modules with a scratch run-loop module that imports _cgrid, and one source per import form) must each be reported.
"""
import ast
import shutil
from pathlib import Path

import pytest

import p0lib

SRC = p0lib.REPO / "src"
REGISTRY = SRC / "parcels" / "gpu" / "backend" / "_registry.py"
ALLOW_LIST = {"parcels.gpu.backend._registry"}                       # the only importer of the forbidden modules (GB4)
FORBIDDEN = (
    "parcels.gpu.step._cgrid", "parcels.gpu.step._search", "parcels.gpu.step._cpu",
    "parcels.kelp._conversion", "parcels.gpu._wfield", "parcels.gpu.cuda._nemo",
)
SINGLE_MODULES = (
    "parcels.kelp.run._run", "parcels.kelp.io._io", "parcels.gpu.device._device", "parcels.gpu.cuda._step",
    "parcels.gpu.cuda._devrun", "parcels.gpu.cuda._ledger", "parcels.gpu.cuda._context", "parcels.gpu.cuda._rngdev",
)
PACKAGES = ("parcels.gpu.rng", "parcels.gpu.stream")                  # every .py file of these packages
MUST_BE_SCANNED = SINGLE_MODULES[:3] + ("parcels.gpu.cuda._step", "parcels.gpu.rng.interfaces", "parcels.gpu.stream.interfaces")


# ------------------------------------------------------------------------------------------------- the scanner
def _forbidden(name: str) -> str | None:
    for f in FORBIDDEN:
        if name == f or name.startswith(f + "."):
            return f
    return None


def _dotted(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        base = _dotted(node.value)
        return None if base is None else f"{base}.{node.attr}"
    return None


def scan_source(src: str, module: str, is_package: bool = False) -> list[str]:
    """Findings of one source text (module = its dotted name): "<module>:<line>: imports <forbidden module>"."""
    pkg = module if is_package else module.rpartition(".")[0]
    out = []
    for node in ast.walk(ast.parse(src)):
        names = []
        if isinstance(node, ast.Import):
            names = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                parts = pkg.split(".")
                base = ".".join(parts[:len(parts) - (node.level - 1)] + ([node.module] if node.module else []))
            else:
                base = node.module or ""
            names = [base] + [f"{base}.{a.name}" for a in node.names if a.name != "*"]
        elif isinstance(node, ast.Call):
            fn = _dotted(node.func)
            if fn in ("importlib.import_module", "import_module", "__import__") and node.args \
                    and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                names = [node.args[0].value]
        for n in names:
            hit = _forbidden(n)
            if hit:
                out.append(f"{module}:{node.lineno}: imports {hit}")
                break
    return out


def scanned_files(root: Path) -> dict:
    """{dotted module name: Path} of the grid-agnostic modules under root (a `src` directory); absent modules are omitted."""
    files = {}
    for m in SINGLE_MODULES:
        p = root.joinpath(*m.split(".")).with_suffix(".py")
        if p.exists():
            files[m] = p
    for pkg in PACKAGES:
        d = root.joinpath(*pkg.split("."))
        for p in sorted(d.glob("*.py")) if d.exists() else []:
            files[pkg if p.stem == "__init__" else f"{pkg}.{p.stem}"] = p
    return files


def scan_tree(root: Path) -> tuple[list[str], list[str]]:
    """(findings, scanned module names) for the grid-agnostic modules under root; ALLOW_LIST modules are never scanned."""
    files = scanned_files(root)
    out = []
    for m, p in files.items():
        if m not in ALLOW_LIST:
            out += scan_source(p.read_text(), m, is_package=p.stem == "__init__")
    return out, sorted(files)


def require_registry():
    assert REGISTRY.exists(), f"{REGISTRY.relative_to(p0lib.REPO)} does not exist: the allow-list of GB4's scan names it"


# ------------------------------------------------------------------------------------------------- the real tree
def test_the_scan_covers_the_named_grid_agnostic_modules():
    require_registry()
    _, scanned = scan_tree(SRC)
    missing = [m for m in MUST_BE_SCANNED if m not in scanned]
    assert not missing, f"grid-agnostic modules not found by the scan: {missing}"
    assert ALLOW_LIST.isdisjoint(scanned)


def test_no_grid_agnostic_module_imports_a_grid_specific_module(record_property):
    require_registry()
    findings, scanned = scan_tree(SRC)
    record_property("n_modules_scanned", len(scanned))
    record_property("n_findings", len(findings))
    assert len(findings) == 0, "grid-specific imports outside the registry: " + "; ".join(findings)


# ------------------------------------------------------------------------------------------------- planted sources
def test_a_scratch_run_loop_module_importing_cgrid_is_reported(tmp_path):
    require_registry()
    real = scanned_files(SRC)
    mirror = tmp_path / "src"
    for m, p in real.items():
        dst = mirror.joinpath(*m.split(".")).with_suffix(".py")
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p, dst)
    findings, _ = scan_tree(mirror)
    assert findings == [], f"the copy of the real tree must be clean before planting: {findings}"
    run = mirror / "parcels" / "kelp" / "run" / "_run.py"
    run.write_text(run.read_text() + "\n\ndef _planted():\n    from parcels.gpu.step import _cgrid\n    return _cgrid\n")
    scratch = mirror / "parcels" / "gpu" / "stream" / "_scratch_loop.py"
    scratch.parent.mkdir(parents=True, exist_ok=True)
    scratch.write_text("import parcels.gpu.step._cgrid as c\n")
    findings, _ = scan_tree(mirror)
    assert len(findings) == 2, findings
    assert any(f.startswith("parcels.kelp.run._run:") and "parcels.gpu.step._cgrid" in f for f in findings), findings
    assert any(f.startswith("parcels.gpu.stream._scratch_loop:1:") for f in findings), findings


PLANTED = {
    "import": ("import parcels.gpu.step._cgrid\n", 1),
    "import_as": ("import parcels.kelp._conversion as c\n", 1),
    "from_module": ("from parcels.gpu.step._search import find\n", 1),
    "from_package_submodule": ("from parcels.gpu.step import _cgrid\n", 1),
    "from_gpu_wfield": ("from parcels.gpu import _wfield\n", 1),
    "from_kelp_conversion": ("from parcels.kelp import _conversion\n", 1),
    "from_cuda_nemo": ("from parcels.gpu.cuda import _nemo\n", 1),
    "from_step_cpu": ("from parcels.gpu.step._cpu import kelp_rk4_step\n", 1),
    "function_level": ("def f():\n    import parcels.gpu.step._cgrid\n", 2),
    "type_checking": ("from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    from parcels.gpu.cuda._nemo import x\n", 3),
    "relative": ("from ..step import _cgrid\n", 1),
    "import_module": ("import importlib\nm = importlib.import_module('parcels.gpu.step._search')\n", 2),
    "dunder_import": ("m = __import__('parcels.gpu._wfield')\n", 1),
}
CLEAN = ("import parcels.gpu.step.interfaces\nfrom parcels.gpu.step import interfaces\n"
         "from parcels.gpu.backend.interfaces import resolve_grid_backend\nimport parcels.gpu.cuda._step\n"
         "from parcels.kelp import interfaces as ki\nfrom parcels.gpu import interfaces as gi\n"
         "import importlib\nm = importlib.import_module(name)\n")


@pytest.mark.parametrize("form", sorted(PLANTED))
def test_each_import_form_is_reported_with_its_line(form):
    require_registry()
    src, line = PLANTED[form]
    # "relative" is written for a module of parcels.gpu.cuda (the package parcels.gpu.cuda -> parcels.gpu.step)
    findings = scan_source(src, "parcels.gpu.cuda._devrun")
    assert len(findings) == 1 and f":{line}:" in findings[0], findings


def test_public_interface_imports_and_a_computed_import_name_are_not_reported():
    require_registry()
    assert scan_source(CLEAN, "parcels.kelp.io._io") == []
