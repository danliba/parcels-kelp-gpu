"""G2.2 state_derivation (tolerances.yaml P2.G2.2 state_derivation; MERGE_SPEC v1.12 table and Rules, S11).

derive_parcels_state on every combination of status_before, status_after in {1, 2, 3, 4} and reason_after in {0, 1, 2, 3, 4}:
(ALIVE -> ALIVE, NONE) -> Success 0; (ALIVE -> OUTSIDE, INTERPOLATION_FAILED) -> 51; (ALIVE -> OUTSIDE, OUT_OF_BOUNDS) -> 60;
(OUTSIDE -> OUTSIDE, reason unchanged) -> Success 0 (S4); (NOT_RELEASED -> NOT_RELEASED or ALIVE) -> Success 0 (S10);
(BEACHED, NONE) -> Success 0 (S11); every other combination raises ValueError naming the slot index and the codes; 52 and 61
are never returned. Static part (S11): an AST scan of parcels/kelp/run/_run.py and parcels/gpu/step/_cpu.py (and any module
they import from parcels.kelp.run / parcels.gpu.step) finds no assignment of BEACHED (2) to a status array, of SURFACE_HIT /
BOTTOM_HIT to a reason array, and no reference to StatusCode.ErrorGridSearching or ErrorThroughSurface.

Clarifications (D-054): the stub lists "(BEACHED, NONE) -> Success 0" without a status_before; only (BEACHED, BEACHED, NONE)
is asserted to map, the other status_before values with (BEACHED, NONE) are not asserted either way. The stub says "(OUTSIDE -> OUTSIDE, reason unchanged)": "unchanged" cannot be seen from the three
arrays (the function has no reason_before), so (OUTSIDE, OUTSIDE) is accepted with the reasons 1 and 2 the KELP path writes
(Success 0) and refused with reason 0, 3, 4; (NOT_RELEASED, NOT_RELEASED / ALIVE) and (BEACHED, BEACHED) need reason 0.
"""
import ast
import itertools
import sys
from pathlib import Path

import numpy as np
import pytest

import p2lib
import parcels.kelp.run.interfaces as ri
from p0lib import REPO

SRC = REPO / "src"
ALIVE, BEACHED, OUTSIDE, NOT_RELEASED = 1, 2, 3, 4


def table(before, after, reason):
    """The v1.12 table: the Parcels state of one code combination, or None if the KELP path never writes the pair."""
    if (before, after, reason) == (ALIVE, ALIVE, 0):
        return 0
    if (before, after) == (ALIVE, OUTSIDE) and reason in (1, 2):
        return 51 if reason == 1 else 60
    if (before, after) == (OUTSIDE, OUTSIDE) and reason in (1, 2):
        return 0
    if before == NOT_RELEASED and after in (NOT_RELEASED, ALIVE) and reason == 0:
        return 0
    if (before, after, reason) == (BEACHED, BEACHED, 0):
        return 0
    if after == BEACHED and reason == 0:
        return "?"       # (BEACHED, NONE) from another status_before: the table does not say; not asserted either way
    return None


COMBOS = list(itertools.product((1, 2, 3, 4), (1, 2, 3, 4), (0, 1, 2, 3, 4)))


def test_every_combination_maps_or_is_refused(record_property):
    """Elementwise on the 100 combinations at once for the pairs the table maps; each unmapped combination alone raises
    ValueError naming the slot index (0) and the three codes."""
    ok = [(b, a, r) for b, a, r in COMBOS if table(b, a, r) not in (None, "?")]
    bad = [(b, a, r) for b, a, r in COMBOS if table(b, a, r) is None]
    arr = np.array(ok, dtype=np.int8)
    got = ri.derive_parcels_state(arr[:, 0].copy(), arr[:, 1].copy(), arr[:, 2].copy())
    assert got.dtype == np.int32 and got.shape == (len(ok),)
    assert np.array_equal(got, np.array([table(*c) for c in ok], np.int32))
    assert not np.isin(got, (52, 61)).any()
    for b, a, r in bad:
        with pytest.raises(ValueError) as ei:
            ri.derive_parcels_state(np.array([b], np.int8), np.array([a], np.int8), np.array([r], np.int8))
        msg = str(ei.value)
        for tok in (b, a, r):
            assert str(tok) in msg, f"({b}, {a}, {r}): message must name the codes: {msg!r}"
    record_property("n_mapped", len(ok))
    record_property("n_refused", len(bad))


def test_refusal_names_the_slot_index():
    """The ValueError names the slot index of the offending pair, also inside a larger valid array."""
    before = np.array([1, 1, 1, 3, 1], np.int8)
    after = np.array([1, 1, 3, 3, 1], np.int8)
    reason = np.array([0, 0, 1, 2, 0], np.int8)
    assert ri.derive_parcels_state(before, after, reason).tolist() == [0, 0, 51, 0, 0]
    reason_bad = np.array([0, 0, 1, 2, 0], np.int8)
    after_bad = np.array([1, 1, 3, 3, 3], np.int8)         # slot 4: (ALIVE -> OUTSIDE, NONE) is never written
    with pytest.raises(ValueError) as ei:
        ri.derive_parcels_state(before, after_bad, reason_bad)
    assert "4" in str(ei.value)


def test_mixed_array_and_dtype():
    """All valid pairs in one call, int32 out, same shape; an empty input gives an empty int32 array."""
    before = np.array([1, 1, 1, 3, 4, 4, 2], np.int8)
    after = np.array([1, 3, 3, 3, 4, 1, 2], np.int8)
    reason = np.array([0, 1, 2, 1, 0, 0, 0], np.int8)
    got = ri.derive_parcels_state(before, after, reason)
    assert got.dtype == np.int32 and got.tolist() == [0, 51, 60, 0, 0, 0, 0]
    empty = ri.derive_parcels_state(np.zeros(0, np.int8), np.zeros(0, np.int8), np.zeros(0, np.int8))
    assert empty.shape == (0,) and empty.dtype == np.int32


# ------------------------------------------------------------------------------------------------- static part (S11)
def _module_files():
    """_run.py, _cpu.py and the modules they import from parcels.kelp.run / parcels.gpu.step (transitively)."""
    todo = [SRC / "parcels" / "kelp" / "run" / "_run.py", SRC / "parcels" / "gpu" / "step" / "_cpu.py"]
    for f in todo:
        assert f.exists(), f"implementation module {f.relative_to(REPO)} does not exist yet"
    seen, out = set(), []
    while todo:
        f = todo.pop()
        if f in seen:
            continue
        seen.add(f)
        out.append(f)
        tree = ast.parse(f.read_text())
        for node in ast.walk(tree):
            mods = []
            if isinstance(node, ast.ImportFrom) and node.module:
                base = node.module
                mods.append(base)
                mods += [f"{base}.{a.name}" for a in node.names]
            elif isinstance(node, ast.Import):
                mods += [a.name for a in node.names]
            for m in mods:
                if m.startswith(("parcels.kelp.run", "parcels.gpu.step")):
                    p = SRC / Path(*m.split("."))
                    for cand in (p.with_suffix(".py"), p / "__init__.py"):
                        if cand.exists() and cand.name != "interfaces.py":
                            todo.append(cand)
    return sorted(out)


def _code_name(node):
    return node.id if isinstance(node, ast.Name) else node.attr if isinstance(node, ast.Attribute) else None


def _is_forbidden_code(node, names):
    """node denotes the integer code or an enum member of `names` ({'BEACHED', ...}) or the literal int 2 / 3 / 4 as given."""
    return _code_name(node) in names


def test_no_code_path_writes_beached_surface_hit_bottom_hit_or_errors_52_61():
    """S11 static check: AST scan of the implementation modules. Forbidden: an assignment (plain, subscripted, np.full /
    fill) of BEACHED to a status array, of SURFACE_HIT / BOTTOM_HIT to a reason array, any use of the enum member names
    BEACHED / SURFACE_HIT / BOTTOM_HIT as a stored value, and any reference to ErrorGridSearching / ErrorThroughSurface."""
    files = _module_files()
    problems = []
    for f in files:
        tree = ast.parse(f.read_text())
        for node in ast.walk(tree):
            if isinstance(node, (ast.Name, ast.Attribute)):
                nm = _code_name(node)
                if nm in ("ErrorGridSearching", "ErrorThroughSurface"):
                    problems.append(f"{f.name}:{node.lineno}: reference to {nm}")
            if isinstance(node, (ast.Assign, ast.AugAssign, ast.AnnAssign)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                value = node.value
                tnames = " ".join(ast.unparse(t) for t in targets).lower()
                vsrc = ast.unparse(value) if value is not None else ""
                if any(k in tnames for k in ("status",)) and any(
                        _code_name(n) == "BEACHED" for n in (ast.walk(value) if value is not None else ())):
                    problems.append(f"{f.name}:{node.lineno}: BEACHED assigned to a status array: {ast.unparse(node)}")
                if "reason" in tnames and any(_code_name(n) in ("SURFACE_HIT", "BOTTOM_HIT")
                                              for n in (ast.walk(value) if value is not None else ())):
                    problems.append(f"{f.name}:{node.lineno}: SURFACE_HIT / BOTTOM_HIT assigned to a reason array")
                # integer-literal writes: status[...] = 2 ; reason[...] = 3 / 4
                if isinstance(value, ast.Constant) and isinstance(value.value, int):
                    if "status" in tnames and value.value == BEACHED and "state" not in tnames:
                        problems.append(f"{f.name}:{node.lineno}: literal 2 written to a status array: {ast.unparse(node)}")
                    if "reason" in tnames and value.value in (3, 4):
                        problems.append(f"{f.name}:{node.lineno}: literal 3 / 4 written to a reason array: {ast.unparse(node)}")
            if isinstance(node, ast.Call):
                fn = _code_name(node.func)
                if fn in ("full", "fill", "full_like") and node.args:
                    src = ast.unparse(node)
                    if "status" in src.lower() and any(_code_name(n) == "BEACHED" for n in ast.walk(node)):
                        problems.append(f"{f.name}:{node.lineno}: BEACHED used to fill a status array")
    assert not problems, "\n".join(problems)
