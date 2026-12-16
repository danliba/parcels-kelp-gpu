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
Allowed classes (WD7 (a)-(d), clarified by CL1, CL3, CL5; approved D-260): PX5's tests, the KX tests (OPEN-125 (b)) and the parity helpers serving
them (p2lib.py and gpu/_gpulib.py are scanned function by function: only PARITY, parity_config, record_velocity and step_inputs may write residual);
the named field-level and resolver files of PX4; the bench drivers of WD4; the oracle scripts of KELP-made fixtures, the record producers of F-C / F-W /
F-B / F-G and the five P5X-O1 scripts; and this file (CL1: it writes residual on purpose, to prove the refusal; its files go only to
load_run_config / resolve_run_config and no particle moves). Residual step inputs built through helpers (record_velocity, step_inputs) or by passing
"RESIDUAL" to upload_record / cpu_record / wsurface / load_record count. A new residual user needs a contract change (PX5), not an edit of the lists below.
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
# Allowed files (paths relative to the repository root; a trailing "/" is a directory prefix). Settled by v1.81 CL1, CL3, CL5 (approved D-260, D-261).
ALLOWED = {
    # (a) PX5's tests (TF table action (i)) and the KX tests (OPEN-125 (b): TF20, TF32); each TOML writer among them writes parity = true
    "tests/contract/kelpstep/test_g21_per_step.py", "tests/contract/kelpstep/test_g21_soa.py",
    "tests/contract/kelpstep/test_g22_status.py", "tests/contract/kelpstep/test_g23_run_config.py",
    "tests/contract/kelpstep/test_g23_user_writes.py", "tests/contract/output/test_g32b_edge_counts.py",
    "tests/contract/gpu/test_g41_per_step.py", "tests/contract/gpu/test_g41_parity_api.py", "tests/contract/gpu/test_g41_edge_codes.py",
    "tests/contract/kelpstep/test_g21_trajectory.py", "tests/contract/output/test_g32b_multistep_counts.py",
    # (a) the two helper files, allowed by name and scanned function by function (CL3): FUNCTION_LEVEL below
    "tests/contract/p2lib.py", "tests/contract/gpu/_gpulib.py",
    # (b) PX4: field-level and resolver files (no particle moves) and the WC8 (2) file, named; test_g23_run_config is in (a)
    "tests/contract/wfield/test_g14_surface_floor.py", "tests/contract/wfield/test_g14a_dtypes.py", "tests/contract/wfield/test_g14a_seam_fixw.py",
    "tests/contract/wfield/test_g14c_wc_gate.py",
    "tests/contract/kelpstep/test_g21_forcing.py", "tests/contract/gpu/test_g41_wfield.py", "tests/contract/gpu/test_g41_record_upload.py",
    # this file: the refusal test writes residual on purpose (CL1: its files go only to load_run_config / resolve_run_config, no particle moves)
    "tests/contract/kelpstep/test_g23d_parity_refusal.py",
    # (c) WD4's bench drivers (results labelled, no re-run)
    "bench/case2.py", "bench/soak.py", "bench/profile_g59.py",
    # (d) oracle scripts of KELP-made fixtures, the record producers of F-C / F-W / F-B / F-G (unchanged, not re-run; CL5) and the five P5X-O1 scripts (CL5)
    "oracle/fixture_kelp_edge.py", "oracle/p4_cpu_reference.py", "oracle/p5_cpu_boundary.py", "oracle/p5_cpu_wrap.py", "oracle/p5_gpu_ref.py",
    "oracle/p5x/p5x_ck13_driver_fixw.py", "oracle/p5x/p5x_cpu_boundary.py", "oracle/p5x/p5x_cpu_wrap.py", "oracle/p5x/p5x_gpu_ref.py",
    "oracle/p5x/p5x_p4_cpu_reference.py",
}
# CL3: in these two files only the named parity helpers (a function, or the module-level constant it is assigned to) may write residual or build a
# RESIDUAL step input; a residual write in any other top-level function (e.g. gpu_run_env, default_config) fails, naming the function.
FUNCTION_LEVEL = {
    "tests/contract/p2lib.py": {"PARITY", "parity_config", "record_velocity"},
    "tests/contract/gpu/_gpulib.py": {"step_inputs"},
}
SCAN_DIRS = ("tests", "bench", "oracle")
SCAN_SUFFIXES = (".py", ".toml", ".sh", ".cfg")
RESIDUAL_TEXT = re.compile(r"""w_surface["']?\s*[:=]\s*["']?residual""")
# Names that are residual wherever they are used (the parity mapping, the parity TOML writer, the residual step-input builders; CL3). Their FIXW twins
# (p2lib.record_velocity_fixw, DEFAULT, default_config) are other names and are not matched.
INDIRECT_NAMES = {"parity_config", "PARITY", "record_velocity", "step_inputs"}
# Record builders and loaders that take the surface as a string: passing "RESIDUAL" to one is a residual write (CL3). A helper that wraps one of them
# (records01, m31_slots, cpu_record_m31 and their successors) is caught at its definition, where it passes "RESIDUAL"; once it passes "FIXW" (CL4 (a))
# its callers are not residual users.
LOADER_NAMES = {"upload_record", "cpu_record", "wsurface", "load_record", "_build_record_velocity"}
CACHE_METHODS = {"cache_clear", "cache_info"}


def _docstring_nodes(tree):
    skip = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body:
            first = n.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
                skip.add(id(first.value))
    return skip


def _call_name(call):
    f = call.func
    return f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else None


def _is_residual_str(node):
    return isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.upper() == "RESIDUAL"


def _residual_hits(tree, skip):
    """[(line, description)] of every residual write in a parsed file (WD7 text, AST and the CL3 indirect forms)."""
    hits, parents = [], {}
    for n in ast.walk(tree):
        for c in ast.iter_child_nodes(n):
            parents[id(c)] = n
    for n in ast.walk(tree):
        line = getattr(n, "lineno", 0)
        par = parents.get(id(n))
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in skip and RESIDUAL_TEXT.search(n.value):
            hits.append((line, "run-config text with w_surface residual"))
        elif isinstance(n, ast.Dict):
            for k, v in zip(n.keys, n.values):
                if isinstance(k, ast.Constant) and k.value == "w_surface" and isinstance(v, ast.Constant) and v.value == "residual":
                    hits.append((line, "mapping with w_surface residual"))
        elif isinstance(n, ast.keyword):
            if n.arg == "w_surface" and isinstance(n.value, ast.Constant) and n.value.value == "residual":
                hits.append((getattr(n.value, "lineno", 0), 'keyword w_surface="residual"'))
        elif isinstance(n, ast.Call) and _call_name(n) in LOADER_NAMES | {"getattr"}:
            for a in list(n.args) + [k.value for k in n.keywords]:
                if _is_residual_str(a):
                    hits.append((getattr(a, "lineno", line), f'"RESIDUAL" passed to {_call_name(n)}'))
        elif isinstance(n, ast.Attribute) and n.attr == "RESIDUAL":
            hits.append((line, ".RESIDUAL"))
        elif isinstance(n, (ast.Name, ast.Attribute)) and (n.id if isinstance(n, ast.Name) else n.attr) in INDIRECT_NAMES | {"RESIDUAL"}:
            name = n.id if isinstance(n, ast.Name) else n.attr
            if isinstance(par, ast.Attribute) and par.value is n and par.attr in CACHE_METHODS:
                continue                                                    # clearing a cache builds nothing
            hits.append((line, f"uses {name}"))
        elif isinstance(n, ast.alias) and n.name in INDIRECT_NAMES:
            hits.append((line, f"imports {n.name}"))
    return sorted(set(hits))


def residual_writes(path: str, text: str) -> list[str]:
    """Descriptions of the places in one file that write w_surface "residual" into a run config or build a RESIDUAL step input (WD7, CL3)."""
    if not path.endswith(".py"):
        return [f"line {i}: {ln.strip()[:80]}" for i, ln in enumerate(text.splitlines(), 1)
                if RESIDUAL_TEXT.search(ln) and not ln.lstrip().startswith("#")]
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return [f"{path}: not parseable"] if RESIDUAL_TEXT.search(text) else []
    return [f"line {line}: {what}" for line, what in _residual_hits(tree, _docstring_nodes(tree))]


def owner_of_hits(text: str) -> list[tuple[int, str, str]]:
    """[(line, owner, description)] for a parsed file: the owner is the top-level function / class that holds the hit, or the name a module-level
    assignment binds (CL3: p2lib.py and _gpulib.py are scanned function by function)."""
    tree = ast.parse(text)
    spans = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            spans.append((node.lineno - len(node.decorator_list), node.end_lineno, node.name))
        else:
            names = [t.id for t in getattr(node, "targets", []) if isinstance(t, ast.Name)]
            if isinstance(node, (ast.AnnAssign, ast.AugAssign)) and isinstance(node.target, ast.Name):
                names.append(node.target.id)
            spans.append((node.lineno, node.end_lineno, names[0] if names else "<module>"))
    out = []
    for line, what in _residual_hits(tree, _docstring_nodes(tree)):
        owner = next((nm for a, b, nm in spans if a <= line <= b), "<module>")
        out.append((line, owner, what))
    return out


def function_level_offenders(rel: str, text: str) -> list[str]:
    """Residual writes of a FUNCTION_LEVEL file outside its named parity helpers, as "line N in <owner>: <what>"."""
    allowed = FUNCTION_LEVEL[rel]
    return [f"line {line} in {owner}: {what}" for line, owner, what in owner_of_hits(text) if owner not in allowed]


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
                text = p.read_text()
            except UnicodeDecodeError:
                continue
            hits = residual_writes(rel, text)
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
        "mapping": "import p2lib\ncfg = p2lib.write_config(tmp, **p2lib.PARITY)\n",
        "import_name": "from p2lib import parity_config\n",
    }
    for name, src in planted.items():
        assert residual_writes(f"{name}.py", src), f"scanner missed the {name} form"
    assert residual_writes("t.toml", 'w_surface = "residual"\n')
    harmless = ('"""A docstring: w_surface = "residual" is refused."""\n# w_surface = "residual"\nx = {"w_surface": "fixw"}\n'
                "import p2lib\nv = p2lib.record_velocity_fixw(0)\ncfg = p2lib.default_config(tmp)\ncfg2 = p2lib.write_config(tmp, **p2lib.DEFAULT)\n")
    assert residual_writes("ok.py", harmless) == []


def test_scan_detects_residual_step_inputs_built_through_helpers_and_loaders():
    """CL3: record_velocity, step_inputs, and the string "RESIDUAL" passed to upload_record / cpu_record / wsurface / load_record are residual writes, as are
    the residual versions of records01, m31_slots and cpu_record_m31 (caught at their definition); their FIXW forms and cache clearing are not."""
    planted = {
        "record_velocity": "import p2lib\nvel = p2lib.record_velocity(0)\n",
        "step_inputs": "import _gpulib as G\ns, v0, vn, dtn = G.step_inputs(0)\n",
        "upload_record": 'import _gpulib as G\nslot = G.upload_record(gm, 0, "CONTINUITY", "RESIDUAL")[0]\n',
        "upload_record_kw": 'import _gpulib as G\nslot = G.upload_record(gm, 0, source="CONTINUITY", surface="RESIDUAL")[0]\n',
        "cpu_record": 'import _gpulib as G\nu, v, w, _ = G.cpu_record(0, "CONTINUITY", "RESIDUAL")\n',
        "wsurface": 'import _gpulib as G\nsf = G.wsurface("RESIDUAL")\n',
        "load_record": 'ci.load_record(slot, 0, u32, v32, gm, G.wsource("CONTINUITY"), G.wsurface("RESIDUAL"), stream)\n',
        "load_record_lower": 'ci.load_record(slot, 0, u32, v32, gm, src, "residual", stream)\n',
        "records01": ('def records01():\n    gm = G.gpu_step_mesh()\n'
                      '    return G.upload_record(gm, 0, "CONTINUITY", "RESIDUAL")[0], G.upload_record(gm, 1, "CONTINUITY", "RESIDUAL")[0]\n'),
        "m31_slots": 'def m31_slots(*records):\n    ci.load_record(s, r, u, v, gmesh, G.wsource("CONTINUITY"), G.wsurface("RESIDUAL"), stream)\n',
        "cpu_record_m31": "def cpu_record_m31(record):\n    return gi.w_at_seam(wc, None, gi.WSource.CONTINUITY, gi.WSurface.RESIDUAL, d, H, nlev)\n",
    }
    for name, src in planted.items():
        assert residual_writes(f"{name}.py", src), f"scanner missed the {name} form"
    clean = {
        "fixw_loaders": 'G.upload_record(gm, 0, "CONTINUITY", "FIXW")\nG.cpu_record(0, "FILE", "FIXW")\nG.wsurface("FIXW")\n',
        "fixw_twin": "vel = p2lib.record_velocity_fixw(0)\n",
        "fixw_callers": "a, b = L.records01()\n(s30, s0), keep = S.m31_slots(30, 0)\nr = S.cpu_record_m31(0)\n",
        "cache_clear": "p2lib.record_velocity.cache_clear()\nrecord_velocity.cache_info()\n",
    }
    for name, src in clean.items():
        assert residual_writes(f"{name}.py", src) == [], f"scanner flagged the clean form {name}: {residual_writes(name + '.py', src)}"


def test_scan_of_the_helper_files_is_function_by_function():
    """CL3: in p2lib.py / _gpulib.py only the named parity helpers may write residual; the same write in any other function fails, naming it."""
    p2 = (
        'PARITY = {"w_source": "continuity", "w_surface": "residual", "parity": True}\n'
        'DEFAULT = {"w_source": "continuity", "w_surface": "fixw"}\n'
        "def _build_record_velocity(record, surface):\n    return getattr(gi.WSurface, surface)\n"
        '@functools.lru_cache(maxsize=3)\ndef record_velocity(record):\n    return _build_record_velocity(record, "RESIDUAL")\n'
        "def parity_config(tmp_path):\n    return write_config(tmp_path / 'p.toml', **PARITY)\n"
        "def default_config(tmp_path, **keys):\n    return write_config(tmp_path / 'd.toml', **{**DEFAULT, **keys})\n"
    )
    rel = "tests/contract/p2lib.py"
    assert function_level_offenders(rel, p2) == [], function_level_offenders(rel, p2)
    assert {o for _, o, _ in owner_of_hits(p2)} == FUNCTION_LEVEL[rel], "the named parity helpers must be seen (a blind scan would pass too)"
    bad = p2 + 'def gpu_env(tmp):\n    return write_config(tmp / "g.toml", **PARITY)\n'
    got = function_level_offenders(rel, bad)
    assert len(got) == 1 and "gpu_env" in got[0], got
    bad2 = p2 + 'def default_config2(tmp):\n    return write_config(tmp / "g.toml", w_surface="residual")\n'
    assert any("default_config2" in m for m in function_level_offenders(rel, bad2))
    bad3 = p2.replace("**{**DEFAULT, **keys}", "**{**PARITY, **keys}")
    assert any("default_config" in m for m in function_level_offenders(rel, bad3)), "a default helper that writes the parity mapping must fail"
    gp = ("def gpu_run_env(tmp_path, capacity=None, **cfg_keys):\n    cfg = p2lib.default_config(tmp_path, **cfg_keys)\n"
          "def step_inputs(hour):\n    vel = p2lib.record_velocity(0)\n    return vel\n")
    grel = "tests/contract/gpu/_gpulib.py"
    assert function_level_offenders(grel, gp) == [] and {o for _, o, _ in owner_of_hits(gp)} == FUNCTION_LEVEL[grel]
    gbad = gp.replace("p2lib.default_config(tmp_path, **cfg_keys)", "p2lib.write_config(tmp_path / 'g.toml', **{**p2lib.PARITY, **cfg_keys})")
    got = function_level_offenders(grel, gbad)
    assert len(got) == 1 and "gpu_run_env" in got[0], got


def test_the_helper_files_hold_residual_only_in_their_named_parity_helpers():
    """CL3 on the real files: p2lib.py and gpu/_gpulib.py; the named helpers are present (so the scan is not blind)."""
    for rel, names in FUNCTION_LEVEL.items():
        text = (REPO / rel).read_text()
        got = function_level_offenders(rel, text)
        assert not got, f"{rel}: residual outside the parity helpers {sorted(names)}: {got}"
        owners = {o for _, o, _ in owner_of_hits(text)}
        assert owners == names, f"{rel}: the residual writers found are {sorted(owners)}, expected exactly {sorted(names)}"


def test_the_helper_split_writes_the_pair_explicitly(tmp_path):
    """WD5: the default helper writes continuity + fixw explicitly (no parity key), the parity helper continuity + residual + parity = true, both with
    mesh_path; the parity mapping and the default mapping are the ones the helpers write; load_run_config accepts both files (needs WD2)."""
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    d = tomllib.loads(p2lib.default_config(tmp_path / "a").read_text())
    p = tomllib.loads(p2lib.parity_config(tmp_path / "b").read_text())
    assert d == {"mesh_path": MESH, "w_source": "continuity", "w_surface": "fixw"}, d
    assert p == {"mesh_path": MESH, "w_source": "continuity", "w_surface": "residual", "parity": True}, p
    assert p2lib.PARITY == {"w_source": "continuity", "w_surface": "residual", "parity": True}
    assert p2lib.DEFAULT == {"w_source": "continuity", "w_surface": "fixw"}
    # and load_run_config accepts both files as written (WD2): the default file silently, the parity file with its one WARNING
    p2lib.need(p2lib.PERU_MESH, what="derived mesh")
    with _parcels_log() as recs:
        assert _pair(_load(tmp_path / "a" / "kelp_default.toml")) == (gi.WSource.CONTINUITY, gi.WSurface.FIXW)
    assert not [r for r in recs if r.levelno >= logging.WARNING]
    with _parcels_log() as recs:
        assert _pair(_load(tmp_path / "b" / "kelp_parity.toml")) == (gi.WSource.CONTINUITY, gi.WSurface.RESIDUAL)
    assert len([r for r in recs if r.levelno >= logging.WARNING]) == 1


def test_every_file_writing_residual_is_in_an_allowed_class():
    """WD7 / P5c residual_users_listed: the count of files outside the allowed classes is 0 (reference 0 files); offenders are named."""
    found = _scan_tree(REPO)
    assert any(_allowed(r) for r in found), "the scan found no allowed residual user at all: the scanner or the lists are broken"
    offenders = {r: h for r, h in found.items() if not _allowed(r)}
    lines = [f"{r}  ({len(h)} place(s); first: {h[0]})" for r, h in offenders.items()]
    assert not offenders, (f"{len(offenders)} file(s) write w_surface residual or build a RESIDUAL step input outside the allowed classes "
                           "(MERGE_SPEC v1.81 WD7, PX5):\n  " + "\n  ".join(lines))
