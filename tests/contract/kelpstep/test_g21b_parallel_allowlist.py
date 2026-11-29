"""P4a G2.1b parallel_allowlist (tolerances.yaml P4a.G2.1b; MERGE_SPEC v1.45 PA1 as amended 2026-11-29 (D-101), v1.63 PA5; D-092, D-104 (1)).
Exact: a rule on the source text, no tolerance.

D-101 (human): removing `parallel=True` from one of the five allow-listed functions must FAIL, exactly like adding it to an unlisted
one. This is the D-101 TEST CHANGE, a NEW file (OPEN-59 (a)); tests/contract/kelpstep/test_g21a_math_mode.py is not edited (its
record-only behaviour of a listed function without the keyword is a weaker check, not a contradiction).

Scan scope and allow-list are those of P3a.G2.1a cpu_math_mode (src/parcels/gpu/step/, src/parcels/kelp/run/, src/parcels/kelp/io/, and
the five PA1 pairs keyed by the path relative to the repository root and the name of the `def`). Reported by this file's scan:
  * a listed name that is not a `def` in its file (stale list);
  * a listed function whose decorator list has no call of a numba compiler (`njit`, `jit`, `vectorize`, `guvectorize`, `cfunc`, any
    import alias) with the literal keyword `parallel=True` (absent keyword, `parallel=False`, a non-literal value, or no decorator).
Tests: the merged code reports nothing and carries 5 of 5; for each of the five listed functions scratch copies of the module, scanned
under the original path, with the keyword removed, with `parallel=False` and with the decorator removed are each reported, and a copy
with the def renamed reports the stale name; the unplanted copy reports nothing. Source is never edited (tmp_path copies only).
"""
import ast
import re

import pytest

from p0lib import REPO

SRC = REPO / "src" / "parcels"
PACKAGES = [SRC / "gpu" / "step", SRC / "kelp" / "run", SRC / "kelp" / "io"]
NUMBA_NAMES = {"njit", "jit", "vectorize", "guvectorize", "cfunc"}
# PA1: (path relative to the repository root, def name) pairs that carry parallel=True
ALLOW = (
    ("src/parcels/gpu/step/_cgrid.py", "_loop_interp_nemo_cgrid"),
    ("src/parcels/gpu/step/_search.py", "_gh_sample_stats"),
    ("src/parcels/gpu/step/_search.py", "_node_xyz_fill"),
    ("src/parcels/gpu/step/_search.py", "_grid_hash_nearest_batch"),
    ("src/parcels/gpu/step/_search.py", "_loop_find_containing_elements"),
)


def _numba_locals(tree):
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
        return False
    last = ch[-1] if len(ch) > 1 else nb[ch[0]].split(".")[-1]
    return last in NUMBA_NAMES


def check_allowlist(text: str, filename: str):
    """(problems, carries): the PA1 findings of one module read under the path `filename` (relative to the repository root);
    carries = the listed functions of this file whose decorator carries the literal parallel=True."""
    tree = ast.parse(text, filename)
    nb = _numba_locals(tree)
    here = [name for f, name in ALLOW if f == filename]
    defs = {n.name: n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    problems, carries = [], []
    for name in here:
        fn = defs.get(name)
        if fn is None:
            problems.append(f"{filename}: allow-listed function {name} no longer exists (stale PA1 list)")
            continue
        ok = False
        for d in fn.decorator_list:
            if isinstance(d, ast.Call) and _is_numba_compiler(d.func, nb):
                for kw in d.keywords:
                    if kw.arg == "parallel" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                        ok = True
        if ok:
            carries.append(name)
        else:
            problems.append(f"{filename}:{fn.lineno}: allow-listed function {name} does not carry the literal parallel=True")
    return problems, carries


def _rel(p):
    return p.relative_to(REPO).as_posix()


def _decorator_line(text: str, name: str) -> int:
    """0-based line index of the first decorator of def `name` that is a call containing `parallel`."""
    fn = next(n for n in ast.walk(ast.parse(text)) if isinstance(n, ast.FunctionDef) and n.name == name)
    for d in fn.decorator_list:
        if isinstance(d, ast.Call) and any(kw.arg == "parallel" for kw in d.keywords):
            return d.lineno - 1
    raise AssertionError(f"no decorator with a parallel keyword on {name}")


def _plant(text: str, name: str, how: str) -> str:
    lines = text.split("\n")
    i = _decorator_line(text, name)
    if how == "removed_keyword":
        new = lines[i].replace("parallel=True, ", "").replace(", parallel=True", "").replace("parallel=True", "")
    elif how == "false":
        new = lines[i].replace("parallel=True", "parallel=False")
    elif how == "decorator_removed":
        new = None
    elif how == "non_literal":
        new = lines[i].replace("parallel=True", "parallel=bool(1)")
    else:
        raise AssertionError(how)
    assert new != lines[i], f"planting {how} on {name} changed nothing"
    if new is None:
        del lines[i]
    else:
        lines[i] = new
    return "\n".join(lines)


def _scope_files():
    files = sorted(p for d in PACKAGES for p in d.rglob("*.py") if "__pycache__" not in p.parts)
    return files


# ------------------------------------------------------------------------------------------------- the merged code
def test_allow_listed_files_are_inside_the_g21a_scan_scope():
    rels = {_rel(p) for p in _scope_files()}
    missing = sorted({f for f, _ in ALLOW} - rels)
    assert not missing, f"allow-listed modules outside the scanned packages (or missing): {missing}"


def test_merged_code_reports_nothing_and_all_five_listed_functions_carry_parallel_true(record_property):
    problems, carries = [], []
    for f in sorted({f for f, _ in ALLOW}):
        p, c = check_allowlist((REPO / f).read_text(), f)
        problems += p
        carries += [f"{f}::{n}" for n in c]
    record_property("allow_listed_with_parallel_true", f"{len(carries)} of {len(ALLOW)}: {carries}")
    assert not problems, "; ".join(problems)
    assert sorted(carries) == sorted(f"{f}::{n}" for f, n in ALLOW)


# ------------------------------------------------------------------------------------------------- scratch copies (D-101)
@pytest.mark.parametrize("how", ["removed_keyword", "false", "decorator_removed", "non_literal"])
@pytest.mark.parametrize("fname,name", ALLOW, ids=[n for _, n in ALLOW])
def test_removing_or_falsifying_parallel_true_on_a_listed_function_is_reported(tmp_path, fname, name, how):
    text = (REPO / fname).read_text()
    assert check_allowlist(text, fname) == ([], [n for f, n in ALLOW if f == fname]), "the unplanted copy must report nothing"
    scratch = tmp_path / "module_copy.py"                      # source is never edited: a copy in tmp_path is scanned under the original path
    scratch.write_text(_plant(text, name, how))
    problems, carries = check_allowlist(scratch.read_text(), fname)
    assert name not in carries
    assert any(name in q and "parallel=True" in q for q in problems), (how, problems)


def test_the_planted_node_xyz_fill_cases_of_the_pa1_test_idea(tmp_path):
    """PA1's test idea verbatim: _search.py with parallel=True removed from _node_xyz_fill's decorator, and one with parallel=False."""
    f, n = ALLOW[2]
    assert n == "_node_xyz_fill"
    text = (REPO / f).read_text()
    for how in ("removed_keyword", "false"):
        planted = _plant(text, n, how)
        problems, carries = check_allowlist(planted, f)
        assert len(problems) == 1 and n in problems[0], (how, problems)
        assert sorted(carries) == sorted(m for g, m in ALLOW if g == f and m != n)


def test_a_listed_name_that_is_no_longer_a_def_is_reported_as_stale(tmp_path):
    f, n = ALLOW[2]
    text = (REPO / f).read_text()
    renamed = re.sub(rf"\bdef {n}\b", f"def {n}_renamed", text, count=1)
    assert renamed != text
    problems, carries = check_allowlist(renamed, f)
    assert any(n in q and "stale" in q for q in problems), problems
    assert n not in carries


def test_scanning_under_another_path_does_not_apply_the_allow_list():
    """The allow-list is keyed by the path as passed to the scan: the same text under an unlisted path lists nothing, so a file
    scanned under its own path is what is checked."""
    f, n = ALLOW[2]
    assert check_allowlist((REPO / f).read_text(), "src/parcels/gpu/step/_other.py") == ([], [])
