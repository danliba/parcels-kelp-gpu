"""G2.3d, the parity refusal and the residual-user scan (tolerances.yaml P5c.G2.3d parity_refusal, residual_users_listed;
MERGE_SPEC v1.81 WD2, WD3, WD4, WD7; D-248, D-249, D-254).

parity_refusal (WD2, WD3): `load_run_config` on TOML files named by PARCELS_KELP_CONFIG (nothing is run; the mesh file is not read there):
  {mesh_path}                                   -> (CONTINUITY, FIXW), no WARNING;
  {mesh_path, w_surface = "residual"}           -> ValueError with E-W1's fixed parts: `residual`, `parity = true`, `v1.81 PX1`, `KX`,
                                                   `D-248` (and PARCELS_KELP_CONFIG and the path);
  the same with w_source = "file" and w_file    -> ValueError (E-W1);
  {..., w_surface = "residual", parity = true}  -> (CONTINUITY, RESIDUAL) and exactly one WARNING on the `parcels` logger with its fixed parts;
  {mesh_path, parity = true}                    -> ValueError naming `parity`;  parity = "yes" and parity = 1 -> ValueError naming `parity`;
  `resolve_run_config` accepts and checks the key, does not store it, does not refuse residual (function level, a resume unaffected);
  a resume of F-C's residual checkpoint resume/ck_day5.npz (no parity key) with PARCELS_KELP_CONFIG unset keeps the saved pair.
  WD4: the TOML text bench/case2.py writes for the fork (continuity + residual, no parity) is refused (copied into a tmp file, no run).
residual_users_listed (WD7): a text and AST scan of tests/, bench/ and oracle/ lists every file that writes w_surface "residual" into a run
  config or builds a particle-step input with WSurface.RESIDUAL; a file outside the allowed classes fails the test, named in the message.
Allowed classes (WD7 (a)-(d)): PX5's tests, the KX tests (OPEN-125 (b)) and the helpers serving them; the field-level and resolver files of PX4;
the bench drivers of WD4; the oracle scripts of KELP-made fixtures and of fixtures on PX5's list; and this file (it writes residual on purpose,
to prove the refusal). A new residual user needs a contract change (PX5), not an edit of the lists below.
Units: none (counts, enum values, message text).
"""
import ast
import contextlib
import logging
import re
import tomllib
from pathlib import Path

import pytest

import p0lib
import p2lib
import parcels
import parcels.gpu.interfaces as gi
import parcels.kelp.interfaces as ki
import parcels.kelp.io.interfaces as kio
import parcels.kelp.run.interfaces as ri

CFG_ENV = "PARCELS_KELP_CONFIG"
MESH = str(p2lib.PERU_MESH)
REPO = p0lib.REPO
FC_CKPT = p0lib.GOLDEN_ROOT / "p4" / "cpu_ref" / "resume" / "ck_day5.npz"
E_W1_FIXED = ("residual", "parity = true", "v1.81 PX1", "KX", "D-248")
WARN_FIXED = ("parity run on uncorrected W", "w_surface=residual", "parity=true", "v1.81 PX1", "KX", "D-248")


# ------------------------------------------------------------------------------------------------- helpers
def _toml(path, **kv):
    """A run-config TOML file: strings quoted, bools as TOML booleans, ints bare (the helper writes whatever the case needs)."""
    lines = [f'mesh_path = "{MESH}"'] if kv.pop("mesh", True) else []
    for k, v in kv.items():
        lines.append(f"{k} = {str(v).lower()}" if isinstance(v, bool) else f"{k} = {v}" if isinstance(v, int) else f'{k} = "{v}"')
    Path(path).write_text("\n".join(lines) + "\n")
    return str(path)


class _Warnings(logging.Handler):
    def __init__(self):
        super().__init__(level=logging.DEBUG)
        self.records = []

    def emit(self, record):
        self.records.append(record)


@contextlib.contextmanager
def _parcels_log():
    """Collect every record of the `parcels` logger (and its children), level forced to <= WARNING for the block."""
    lg = logging.getLogger("parcels")
    h, old = _Warnings(), lg.level
    lg.addHandler(h)
    if old == logging.NOTSET or old > logging.WARNING:
        lg.setLevel(logging.WARNING)
    try:
        yield h.records
    finally:
        lg.removeHandler(h)
        lg.setLevel(old)


def _load(path):
    return ri.load_run_config(environ={CFG_ENV: str(path)})


def _refused(path, *fixed):
    with pytest.raises(ValueError) as ei:
        _load(path)
    msg = str(ei.value)
    assert CFG_ENV in msg and str(path) in msg, f"E-W1 names the variable and the path: {msg}"
    for part in fixed:
        assert part in msg, f"fixed part {part!r} missing from the message: {msg}"
    return msg


def _pair(cfg):
    return cfg.w_source, cfg.w_surface


# ------------------------------------------------------------------------------------------------- WD2 / WD3: load_run_config
def test_file_without_w_keys_resolves_to_continuity_fixw_and_logs_no_warning(tmp_path):
    p2lib.need(p2lib.PERU_MESH, what="derived mesh")
    with _parcels_log() as recs:
        cfg = _load(_toml(tmp_path / "default.toml"))
        explicit = _load(_toml(tmp_path / "explicit.toml", w_source="continuity", w_surface="fixw"))
    assert _pair(cfg) == (gi.WSource.CONTINUITY, gi.WSurface.FIXW) and _pair(explicit) == _pair(cfg)
    assert [r.getMessage() for r in recs if r.levelno >= logging.WARNING] == [], "no WARNING for a fixw run"


def test_residual_without_parity_is_refused_with_e_w1(tmp_path):
    p2lib.need(p2lib.PERU_MESH, what="derived mesh")
    only = _toml(tmp_path / "res.toml", w_surface="residual")
    msg = _refused(only, *E_W1_FIXED)
    assert "uncorrected W" in msg and "refused" in msg
    both = _toml(tmp_path / "res2.toml", w_source="continuity", w_surface="residual")
    _refused(both, *E_W1_FIXED)
    off = _toml(tmp_path / "res3.toml", w_surface="residual", parity=False)
    _refused(off, *E_W1_FIXED)


def test_file_source_with_residual_without_parity_is_refused(tmp_path):
    p2lib.need(p2lib.PERU_MESH, what="derived mesh")
    f = _toml(tmp_path / "file_res.toml", w_source="file", w_file="/some/grid_W.nc", w_surface="residual")
    _refused(f, *E_W1_FIXED)


def test_file_source_with_fixw_stays_selectable_without_warning(tmp_path):
    """WD3: FILE + FIXW is not refused (and not gated); the restriction is on w_surface = residual only."""
    p2lib.need(p2lib.PERU_MESH, what="derived mesh")
    with _parcels_log() as recs:
        cfg = _load(_toml(tmp_path / "file_fixw.toml", w_source="file", w_file="/some/grid_W.nc", w_surface="fixw"))
    assert _pair(cfg) == (gi.WSource.FILE, gi.WSurface.FIXW) and cfg.w_file == "/some/grid_W.nc"
    assert not [r for r in recs if r.levelno >= logging.WARNING]


def test_parity_true_with_residual_resolves_and_logs_exactly_one_warning(tmp_path):
    p2lib.need(p2lib.PERU_MESH, what="derived mesh")
    f = _toml(tmp_path / "parity.toml", w_source="continuity", w_surface="residual", parity=True)
    with _parcels_log() as recs:
        cfg = _load(f)
    assert _pair(cfg) == (gi.WSource.CONTINUITY, gi.WSurface.RESIDUAL)
    warns = [r for r in recs if r.levelno >= logging.WARNING]
    assert len(warns) == 1, f"exactly one WARNING expected, got {[r.getMessage() for r in warns]}"
    assert warns[0].levelno == logging.WARNING and warns[0].name.split(".")[0] == "parcels"
    for part in WARN_FIXED:
        assert part in warns[0].getMessage(), f"fixed part {part!r} missing from the WARNING: {warns[0].getMessage()}"
    only_parity_and_residual = _toml(tmp_path / "parity_min.toml", w_surface="residual", parity=True)
    with _parcels_log() as recs:
        assert _pair(_load(only_parity_and_residual)) == (gi.WSource.CONTINUITY, gi.WSurface.RESIDUAL)
    assert len([r for r in recs if r.levelno >= logging.WARNING]) == 1


def test_parity_true_without_residual_is_refused_naming_parity(tmp_path):
    p2lib.need(p2lib.PERU_MESH, what="derived mesh")
    for name, kv in (("bare", {}), ("fixw", {"w_surface": "fixw"}), ("cont", {"w_source": "continuity", "w_surface": "fixw"})):
        msg = _refused(_toml(tmp_path / f"{name}.toml", parity=True, **kv), "parity")
        assert 'parity = true needs w_surface = "residual"' in msg, msg


@pytest.mark.parametrize("value", ['"yes"', "1", "0", '"true"', "1.0"])
def test_parity_that_is_not_a_toml_boolean_is_refused_naming_parity(tmp_path, value):
    p2lib.need(p2lib.PERU_MESH, what="derived mesh")
    f = tmp_path / "bad_parity.toml"
    f.write_text(f'mesh_path = "{MESH}"\nw_surface = "residual"\nparity = {value}\n')
    msg = _refused(f, "parity")
    assert "unknown key" not in msg, f"parity must be a known key that is checked for its type, not refused as unknown (WD2 not built): {msg}"


# ------------------------------------------------------------------------------------------------- WD2 / WD6: resolve_run_config
def test_resolver_accepts_and_checks_parity_but_neither_stores_nor_refuses(tmp_path):
    p2lib.need(p2lib.PERU_MESH, what="derived mesh")
    cfg = ri.resolve_run_config({"mesh_path": MESH, "w_surface": "residual", "parity": True})
    assert _pair(cfg) == (gi.WSource.CONTINUITY, gi.WSurface.RESIDUAL)
    assert not hasattr(cfg, "parity") and "parity" not in {f for f in cfg.__dataclass_fields__}, "KelpRunConfig gets no field (WD6)"
    plain = ri.resolve_run_config({"mesh_path": MESH, "w_surface": "residual"})
    assert plain == cfg, "the resolver does not refuse residual (function-level callers, resolver tests and a resume are unaffected)"
    assert ri.resolve_run_config({"mesh_path": MESH, "parity": False}) == ri.resolve_run_config({"mesh_path": MESH})
    for bad in ("yes", 1, 0, None):
        with pytest.raises(ValueError, match="parity") as ei:
            ri.resolve_run_config({"mesh_path": MESH, "w_surface": "residual", "parity": bad})
        assert "unknown key" not in str(ei.value)
    with pytest.raises(ValueError, match="parity") as ei:
        ri.resolve_run_config({"mesh_path": MESH, "parity": True})
    assert "unknown key" not in str(ei.value)


# ------------------------------------------------------------------------------------------------- WD4: the bench driver's TOML
def test_the_toml_text_bench_case2_writes_is_refused(tmp_path):
    """WD4: the config text bench/case2.py writes for the fork (continuity + residual, no parity), copied into a tmp file, is refused."""
    p2lib.need(p2lib.PERU_MESH, REPO / "bench" / "case2.py", what="derived mesh / bench driver")
    tree = ast.parse((REPO / "bench" / "case2.py").read_text())
    texts = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "write_text" and node.args:
            a = node.args[0]
            if isinstance(a, ast.JoinedStr):
                s = "".join(v.value if isinstance(v, ast.Constant) else MESH for v in a.values)
            elif isinstance(a, ast.Constant) and isinstance(a.value, str):
                s = a.value
            else:
                continue
            if "w_surface" in s and "residual" in s:
                texts.append(s)
    assert texts, "bench/case2.py no longer writes a residual run config (WD4 changed?): the contract row needs a look"
    for n, s in enumerate(texts):
        assert tomllib.loads(s)["w_surface"] == "residual" and "parity" not in tomllib.loads(s)
        f = tmp_path / f"case2_{n}.toml"
        f.write_text(s)
        _refused(f, *E_W1_FIXED)


# ------------------------------------------------------------------------------------------------- CK7: a resume is exempt
def test_resume_of_the_residual_checkpoint_keeps_its_saved_pair_with_the_config_unset():
    """F-C's ck_day5.npz (written by a residual run, no parity key in its meta) resumes with PARCELS_KELP_CONFIG unset and keeps the saved
    pair: kelp_run_config(pset) equals the config saved in the file (MERGE_SPEC v1.34 CK7). No step runs."""
    p2lib.need(FC_CKPT, p2lib.PERU_MESH, what="F-C resume/ck_day5.npz / derived mesh")
    saved = kio.read_checkpoint(FC_CKPT).meta["config"]
    assert saved["w_surface"] == "residual" and saved["w_source"] == "continuity" and "parity" not in saved, f"precondition: {saved}"
    with p2lib.kelp_env():
        pset = kio.resume_from_checkpoint(p2lib.shared_fieldset(), parcels.Particle, str(FC_CKPT))
    cfg = ri.kelp_run_config(pset)
    assert (cfg.w_source.value, cfg.w_surface.value) == ("continuity", "residual"), "the resume must not apply the WD2 refusal or the fixw default"
    assert cfg.mesh_path == saved["mesh_path"] and cfg.on_exhausted == saved["on_exhausted"]


# ------------------------------------------------------------------------------------------------- WD7: the static scan
# Allowed files (paths relative to the repository root; a trailing "/" is a directory prefix).
ALLOWED = {
    # (a) PX5's tests (TF table action (i)) and the KX tests (OPEN-125 (b): TF20, TF32)
    "tests/contract/kelpstep/test_g21_per_step.py", "tests/contract/kelpstep/test_g21_soa.py",
    "tests/contract/kelpstep/test_g22_status.py", "tests/contract/kelpstep/test_g23_run_config.py",
    "tests/contract/kelpstep/test_g23_user_writes.py", "tests/contract/output/test_g32b_edge_counts.py",
    "tests/contract/gpu/test_g41_per_step.py", "tests/contract/gpu/test_g41_parity_api.py", "tests/contract/gpu/test_g41_edge_codes.py",
    "tests/contract/kelpstep/test_g21_trajectory.py", "tests/contract/output/test_g32b_multistep_counts.py",
    # (a) helpers serving them (the parity helper and the residual step-input builders; a TOML writer among them also writes parity = true)
    "tests/contract/p2lib.py", "tests/contract/gpu/_gpulib.py",
    # (b) PX4: field-level and resolver files (no particle moves)
    "tests/contract/wfield/",
    "tests/contract/kelpstep/test_g21_forcing.py", "tests/contract/gpu/test_g41_wfield.py", "tests/contract/gpu/test_g41_record_upload.py",
    "tests/contract/gpu/_g42lib.py", "tests/contract/stream/_streamlib.py",
    # this file: the refusal test writes residual on purpose
    "tests/contract/kelpstep/test_g23d_parity_refusal.py",
    # (c) WD4's bench drivers (results labelled, no re-run)
    "bench/case2.py", "bench/soak.py", "bench/profile_g59.py",
    # (d) oracle scripts of KELP-made fixtures and of fixtures on PX5's list, and the regenerated-fixture scripts of P5X-O1
    "oracle/fixture_kelp_edge.py", "oracle/fixture_fixw.py", "oracle/p4_cpu_reference.py", "oracle/p5_cpu_boundary.py",
    "oracle/p5_cpu_wrap.py", "oracle/p5_gpu_ref.py", "oracle/p5x/",
}
SCAN_DIRS = ("tests", "bench", "oracle")
SCAN_SUFFIXES = (".py", ".toml", ".sh", ".cfg")
RESIDUAL_TEXT = re.compile(r"""w_surface["']?\s*[:=]\s*["']?residual""")
INDIRECT_NAMES = {"parity_config", "PARITY"}      # the parity helper and its mapping (p2lib): a caller outside the lists writes residual too


def _docstring_nodes(tree):
    skip = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body:
            first = n.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
                skip.add(id(first.value))
    return skip


def residual_writes(path: str, text: str) -> list[str]:
    """Descriptions of the places in one file that write w_surface "residual" into a run config or build a RESIDUAL step input (WD7)."""
    if not path.endswith(".py"):
        return [f"line {i}: {ln.strip()[:80]}" for i, ln in enumerate(text.splitlines(), 1)
                if RESIDUAL_TEXT.search(ln) and not ln.lstrip().startswith("#")]
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return [f"{path}: not parseable"] if RESIDUAL_TEXT.search(text) else []
    skip, hits = _docstring_nodes(tree), []
    for n in ast.walk(tree):
        line = getattr(n, "lineno", 0)
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in skip and RESIDUAL_TEXT.search(n.value):
            hits.append(f"line {line}: run-config text with w_surface residual")
        elif isinstance(n, ast.Dict):
            for k, v in zip(n.keys, n.values):
                if isinstance(k, ast.Constant) and k.value == "w_surface" and isinstance(v, ast.Constant) and v.value == "residual":
                    hits.append(f"line {line}: mapping with w_surface residual")
        elif isinstance(n, ast.keyword):
            if n.arg == "w_surface" and isinstance(n.value, ast.Constant) and n.value.value == "residual":
                hits.append(f"line {getattr(n.value, 'lineno', 0)}: keyword w_surface=\"residual\"")
        elif isinstance(n, ast.Attribute) and n.attr == "RESIDUAL":
            hits.append(f"line {line}: .RESIDUAL")
        elif isinstance(n, ast.Name) and n.id in INDIRECT_NAMES | {"RESIDUAL"}:
            hits.append(f"line {line}: uses {n.id}")
        elif isinstance(n, ast.Attribute) and n.attr in INDIRECT_NAMES:
            hits.append(f"line {line}: uses {n.attr}")
    return sorted(set(hits), key=lambda s: int(s.split(":")[0].split()[1]) if s.startswith("line ") else 0)


def _allowed(rel: str) -> bool:
    return any(rel == a or (a.endswith("/") and rel.startswith(a)) for a in ALLOWED)


def _scan_tree(root: Path) -> dict[str, list[str]]:
    found = {}
    for d in SCAN_DIRS:
        base = root / d
        if not base.is_dir():
            continue
        for p in sorted(base.rglob("*")):
            if not p.is_file() or p.suffix not in SCAN_SUFFIXES or "__pycache__" in p.parts or ".git" in p.parts:
                continue
            rel = p.relative_to(root).as_posix()
            if rel.startswith("tests/contract/expected_ids/"):
                continue
            try:
                hits = residual_writes(rel, p.read_text())
            except UnicodeDecodeError:
                continue
            if hits:
                found[rel] = hits
    return found


def test_scan_detects_planted_residual_writers():
    """The scanner finds each way of writing residual (so a 0 count cannot come from a blind scan) and ignores docstrings and comments."""
    planted = {
        "toml": 'cfg.write_text(f\'mesh_path = "{M}"\\nw_surface = "residual"\\n\')\n',
        "dict": 'RUN = {"w_source": "continuity", "w_surface": "residual"}\n',
        "keyword": 'p2lib.write_config(tmp, w_surface="residual")\n',
        "enum": "import parcels.gpu.interfaces as gi\nx = gi.WSurface.RESIDUAL\n",
        "helper": "import p2lib\ncfg = p2lib.parity_config(tmp)\n",
    }
    for name, src in planted.items():
        assert residual_writes(f"{name}.py", src), f"scanner missed the {name} form"
    assert residual_writes("t.toml", 'w_surface = "residual"\n')
    harmless = '"""A docstring: w_surface = "residual" is refused."""\n# w_surface = "residual"\nx = {"w_surface": "fixw"}\n'
    assert residual_writes("ok.py", harmless) == []


def test_every_file_writing_residual_is_in_an_allowed_class():
    """WD7 / P5c residual_users_listed: the count of files outside the allowed classes is 0 (reference 0 files); offenders are named."""
    found = _scan_tree(REPO)
    assert any(_allowed(r) for r in found), "the scan found no allowed residual user at all: the scanner or the lists are broken"
    offenders = {r: h for r, h in found.items() if not _allowed(r)}
    lines = [f"{r}  ({len(h)} place(s); first: {h[0]})" for r, h in offenders.items()]
    assert not offenders, (f"{len(offenders)} file(s) write w_surface residual or build a RESIDUAL step input outside the allowed classes "
                           "(MERGE_SPEC v1.81 WD7, PX5):\n  " + "\n  ".join(lines))
