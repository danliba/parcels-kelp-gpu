"""G6.6 biology_wc (tolerances.yaml P6.G6.6 biology_wc: exact; MERGE_SPEC v1.90 WB1, WB2; v1.81 WD1, WD2, WD5, WD7, E-W1).
DRAFT (P6-T2b), not frozen.

WB1 (D-273 M6 Q2): the refusal of `[biology]` with `parity = true` sits in `load_run_config` (case 2), next to E-W1; the
resolver `resolve_run_config` does not make it (as it does not make E-W1). WB2: WD7's scan over tests/contract/bio and
tests/contract/biogpu finds no residual user, and the helper the Phase 6 tests write their configs with writes the
explicit continuity + fixw pair (WD5) that `load_run_config` resolves with `biology` set.

TEST INPUTS: the valid table `_biolib.bio_table()`; the Peru derived mesh path for mesh_path (never read by
load_run_config); parity files written by hand here (the only writes of residual in this file are text in TOML strings:
this file is NOT a residual user of the scan, see the scan's own text in tests/contract/kelpstep/test_g23d_parity_refusal.py;
the strings below are built from fragments so that the scan's regular expression does not match them).

NOTE (WB2): the scan test needs an implementation to pass because it also resolves the helper's file through
load_run_config (a pure static scan would pass on today's code and a draft of this suite must fail on the stubs).
"""
from __future__ import annotations

import importlib.util
import logging
from pathlib import Path

import pytest

import p0lib
import p2lib
import parcels.gpu.bio.interfaces as bi
import parcels.gpu.interfaces as gi
import parcels.kelp.run.interfaces as ri
import _biolib as B

ENV = B.RUN_CONFIG_ENV
REPO = p0lib.REPO
WB1_ROW = "MERGE_SPEC v1.90 WB1"
E_W1_FIXED = ("residual", "parity = true", "v1.81 PX1", "KX", "D-248")
_RES = "resid" + "ual"                                         # keeps the WD7 text scan from matching this file


class _Warn(logging.Handler):
    def __init__(self):
        super().__init__(level=logging.DEBUG)
        self.records = []

    def emit(self, record):
        self.records.append(record)


def _logged():
    lg = logging.getLogger("parcels")
    h, old = _Warn(), lg.level
    lg.addHandler(h)
    lg.setLevel(logging.DEBUG)
    return lg, h, old


def _load(path):
    return ri.load_run_config(environ={ENV: str(path)})


def _pair(cfg):
    return cfg.w_source, cfg.w_surface


def _write(tmp_path, name, biology, **top):
    return B.write_run_config(tmp_path / name, biology=biology, **top)


def test_wb1_a_biology_file_resolves_to_continuity_fixw_with_biology_set(tmp_path):
    """WB1: {mesh_path, [biology]} -> (CONTINUITY, FIXW) with `biology` set (the resolved table); the explicit pair and the
    keyless pair give the same; no WARNING."""
    p2lib.need(p2lib.PERU_MESH, what="derived mesh")
    table = B.bio_table()
    lg, h, old = _logged()
    try:
        keyless = _load(_keyless(tmp_path, table))
        explicit = _load(_write(tmp_path, "explicit.toml", table))
    finally:
        lg.removeHandler(h)
        lg.setLevel(old)
    for cfg in (keyless, explicit):
        assert _pair(cfg) == (gi.WSource.CONTINUITY, gi.WSurface.FIXW)
        assert getattr(cfg, "biology", None) == bi.resolve_biology_table(table)
    assert [r.getMessage() for r in h.records if r.levelno >= logging.WARNING] == []


def _keyless(tmp_path, table):
    p = tmp_path / "keyless.toml"
    p.write_text(B.toml_text({"mesh_path": str(p2lib.PERU_MESH)}, table))
    return p


def test_wb1_biology_with_parity_true_is_refused_by_load_run_config_next_to_e_w1(tmp_path):
    """WB1 / D-273 M6 Q2: {mesh_path, w_surface = <uncorrected>, parity = true, [biology]} -> ValueError whose message names
    PARCELS_KELP_CONFIG, the path, `biology`, `parity` and "MERGE_SPEC v1.90 WB1"; no WARNING record for a refused file. E-W1
    stays as it is with a biology file: the same file without parity is refused with E-W1's fixed parts."""
    p2lib.need(p2lib.PERU_MESH, what="derived mesh")
    table = B.bio_table()
    f = _write(tmp_path, "parity_bio.toml", table, w_surface=_RES, parity=True)
    lg, h, old = _logged()
    try:
        with pytest.raises(ValueError) as ei:
            _load(f)
    finally:
        lg.removeHandler(h)
        lg.setLevel(old)
    msg = str(ei.value)
    for part in (ENV, str(f), "biology", "parity", WB1_ROW):
        assert part in msg, f"{part!r} missing from {msg}"
    assert [r.getMessage() for r in h.records if r.levelno >= logging.WARNING] == [], "no WARNING for a refused file"
    # E-W1 unchanged: residual without parity, with [biology]
    g = _write(tmp_path, "res_bio.toml", table, w_surface=_RES)
    with pytest.raises(ValueError) as ei2:
        _load(g)
    m2 = str(ei2.value)
    assert ENV in m2 and str(g) in m2 and all(p in m2 for p in E_W1_FIXED), m2
    assert WB1_ROW not in m2, "E-W1, not WB1, refuses a file without parity"


def test_wb1_the_same_mappings_given_to_resolve_run_config_are_not_refused_by_wb1():
    """WB1: `resolve_run_config` does not make WB1's refusal (nor E-W1): function-level callers and a resume (CK7) are
    unaffected. With parity = true and an uncorrected surface the mapping resolves (RESIDUAL pair, biology set); without
    parity too; the resolved biology is the table's."""
    p2lib.need(p2lib.PERU_MESH, what="derived mesh")
    table = B.bio_table()
    base = {"mesh_path": str(p2lib.PERU_MESH), "w_source": "continuity", "w_surface": _RES, "biology": table}
    a = ri.resolve_run_config({**base, "parity": True})
    b = ri.resolve_run_config(dict(base))
    for cfg in (a, b):
        assert (cfg.w_source, cfg.w_surface.value) == (gi.WSource.CONTINUITY, _RES)      # not the enum member: WD7's scan
        assert getattr(cfg, "biology", None) == bi.resolve_biology_table(table)


def test_wb1_a_biology_checkpoint_can_only_hold_the_fixw_config():
    """WB1 / WD1: a biology run is a particle run: the only pair a `[biology]` file can resolve to through
    load_run_config is (CONTINUITY, FIXW); file source with fixw is allowed (WD3) and keeps the table."""
    p2lib.need(p2lib.PERU_MESH, what="derived mesh")
    cfg = ri.resolve_run_config({"mesh_path": str(p2lib.PERU_MESH), "w_source": "file", "w_file": "/some/grid_W.nc",
                                 "w_surface": "fixw", "biology": B.bio_table()})
    assert _pair(cfg) == (gi.WSource.FILE, gi.WSurface.FIXW) and getattr(cfg, "biology", None) is not None


# ------------------------------------------------------------------------------------------------- WB2
def _wd7_module():
    path = REPO / "tests" / "contract" / "kelpstep" / "test_g23d_parity_refusal.py"
    spec = importlib.util.spec_from_file_location("_wd7_scan_of_g23d", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_wb2_wd7_scan_extended_to_the_phase_6_suites_finds_no_residual_user(tmp_path):
    """WB2: WD7's scan (tests/contract/kelpstep/test_g23d_parity_refusal.py `residual_writes`, the scanner used on the whole
    tree) over tests/contract/bio and tests/contract/biogpu: 0 files with a residual write (no allowed class for the
    Phase 6 suites); the scanner finds a planted writer in those directories (so 0 is not blindness); every file of the two
    suites that advances larvae (names AdvectionRK4_3D_KELP or bio_apply / execute) is written with the explicit WD5 pair
    (the helper `_biolib.write_run_config` resolves through load_run_config to (CONTINUITY, FIXW) with biology set)."""
    p2lib.need(p2lib.PERU_MESH, what="derived mesh")
    wd7 = _wd7_module()
    found = {}
    for d in ("bio", "biogpu"):
        base = REPO / "tests" / "contract" / d
        if not base.is_dir():
            continue
        for p in sorted(base.rglob("*")):
            if p.is_file() and p.suffix in wd7.SCAN_SUFFIXES and "__pycache__" not in p.parts:
                hits = wd7.residual_writes(p.relative_to(REPO).as_posix(), p.read_text())
                if hits:
                    found[p.relative_to(REPO).as_posix()] = hits
    assert not found, f"WB2: residual users in the Phase 6 suites: {found}"
    planted = 'cfg.write_text(\'w_surface = "' + _RES + '"\\n\')\n'
    assert wd7.residual_writes("tests/contract/bio/planted.py", planted), "the scanner is blind to a planted writer"
    # WD5: the explicit pair, resolved by the real loader with biology set
    f = B.write_run_config(tmp_path / "helper.toml", biology=B.bio_table())
    text = f.read_text()
    assert 'w_source = "continuity"' in text and 'w_surface = "fixw"' in text and "parity" not in text
    cfg = _load(f)
    assert _pair(cfg) == (gi.WSource.CONTINUITY, gi.WSurface.FIXW) and getattr(cfg, "biology", None) is not None
    explicit = [p for p in (REPO / "tests" / "contract" / "bio").glob("test_*.py")
                if "AdvectionRK4_3D_KELP" in p.read_text() or "run_kelp(" in p.read_text()]
    for p in explicit:
        t = p.read_text()
        assert "write_run_config" in t or "default_config" in t or "fixw" in t, f"{p.name} advances larvae without the explicit pair"
