"""G3.2a output_schema (tolerances.yaml P3.G3.2a output_schema; MERGE_SPEC v1.39 O1, O2, O7, O8, O9, O11, O12). Exact.

The files. (A) the G2.3 one-token copy tests/contract/kelpstep/scripts/golden_parcels_kelp.py run for 1 day on the
short_1k_1d release set (default Particle, kernels [AdvectionRK4_3D_KELP, DeleteOnError], no config variable: mesh from the
fieldset, production default continuity + fixw), compared with the stock reference ~/data/golden/p0/parcels/short_1k_1d/
parcels_traj.parquet; (B) the F-O one-token copy tests/contract/output/scripts/p3_parcels_schema_kelp.py (float64 Particle +
float32 user Variable "age" with attrs, [AdvectionRK4_3D_KELP, Age, DeleteOnError], first 100 particles, 1 day), compared with
~/data/golden/p3/parcels_schema/parcels_traj.parquet; (C, D) the stock scripts themselves (stock kernel) run in the FORK env:
the fork's stock path. Script B is executed byte for byte up to the end of its run (its own stock self-check after the run asserts
the stock schema, which the KELP path extends by the two extras), with a scratch stand-in for oracle/p3_common.py so nothing
under ~/data/golden is written (tests/contract/output/_out.py run_fo_script). Small in-process KELP-path runs (10 main-set
particles, default config, 2 steps) serve the metadata values with a config file (mesh_source "file"), the two-run identity and
the refusals. Row VALUES are not compared with stock (O11: another W, another step).

Text tests of this file (the one-token diff of the F-O copy) need no fork code and PASS on the stubs, like G2.3's
user_script_diff; every other test needs the KELP-path extras and FAILS on them.
"""
import dataclasses
import hashlib
import io
import json
import re
import shutil
import tokenize
from pathlib import Path

import numpy as np
import pytest

import _out as O
import p2lib
import parcels
import parcels.kelp.io.interfaces as io_i
import parcels.kelp.run.interfaces as ri
from p0lib import REPO

FO_STOCK_SHA256 = "ddf753c25011518f572ecc1a85b97b02124e4b9848536691179808832aa0c4eb"      # oracle/p3_parcels_schema.py at the freeze
NAME = tokenize.NAME


# ------------------------------------------------------------------------------------------------- the runs
@pytest.fixture(scope="module")
def run_a(tmp_path_factory):                       # G2.3 copy, KELP path, default Particle
    p2lib.need(O.SHORT_REF, O.SHORT_RELEASE, p2lib.PERU_MESH, *p2lib.W10.values(), what="short_1k_1d reference / derived data")
    return O.run_g23_script(O.G23_COPY, tmp_path_factory.mktemp("g32a_a"))


@pytest.fixture(scope="module")
def run_c(tmp_path_factory):                       # stock script, fork's stock path
    p2lib.need(O.SHORT_REF, O.SHORT_RELEASE, p2lib.PERU_MESH, *p2lib.W10.values(), what="short_1k_1d reference / derived data")
    return O.run_g23_script(O.G23_STOCK, tmp_path_factory.mktemp("g32a_c"))


@pytest.fixture(scope="module")
def run_b(tmp_path_factory):                       # F-O copy, KELP path, float64 Particle + age
    p2lib.need(O.FO_REF, O.SHORT_RELEASE, p2lib.PERU_MESH, *p2lib.W10.values(), what="F-O reference / derived data")
    return O.run_fo_script(O.FO_COPY, tmp_path_factory.mktemp("g32a_b"))


@pytest.fixture(scope="module")
def run_d(tmp_path_factory):                       # F-O stock script, fork's stock path
    p2lib.need(O.FO_REF, O.SHORT_RELEASE, p2lib.PERU_MESH, *p2lib.W10.values(), what="F-O reference / derived data")
    return O.run_fo_script(O.FO_STOCK, tmp_path_factory.mktemp("g32a_d"))


def _small(tmp_path, name="small.parquet", kernels=None, pclass=None):
    """10 main-set particles, default config (mesh_source "file"), 2 steps, outputdt = dt. -> (pset, path, config path)."""
    cfg = O.default_cfg(tmp_path)
    lon, lat, z = O.release_xyz(10)
    pset = O.pset_of(lon, lat, z, pclass=pclass)
    out = tmp_path / name
    O.execute(pset, kernels or [ri.AdvectionRK4_3D_KELP], 2 * O.DT, out=out, outputdt=O.DT, config=cfg)
    return pset, out, cfg


@pytest.fixture(scope="module")
def small_pair(tmp_path_factory):
    d = tmp_path_factory.mktemp("g32a_small")
    a = _small(d, "a.parquet")
    b = _small(d, "b.parquet")
    return a, b


def _ok(run):
    assert run["rc"] == 0 and run["out"].exists(), run["log"][-3000:]
    return run["out"]


# ------------------------------------------------------------------------------------------------- O11 text part
def _tokens(data: bytes):
    toks = list(tokenize.tokenize(io.BytesIO(data).readline))
    return [(t.type, t.string) for t in toks if t.type != tokenize.ENCODING]


def _token_diff(stock: bytes, fork: bytes):
    a, b = _tokens(stock), _tokens(fork)
    if len(a) != len(b):
        return False, []
    return True, [(i, x, y) for i, (x, y) in enumerate(zip(a, b)) if x != y]


def test_f_o_stock_script_is_the_recorded_one_and_the_one_the_fixture_was_made_by():
    """oracle/p3_parcels_schema.py equals the sha256 recorded here and the script_sha256 of the F-O PROVENANCE (v1.43)."""
    sha = hashlib.sha256(O.FO_STOCK.read_bytes()).hexdigest()
    assert sha == FO_STOCK_SHA256, "oracle/p3_parcels_schema.py changed since the freeze"
    prov = json.loads((O.FO_DIR / "PROVENANCE.json").read_text())
    assert prov["script_sha256"] == sha, "the F-O fixture was not made by the script at the test commit"
    assert "6befcc70" in prov["code"]["stock_parcels"]


def test_f_o_copy_differs_in_exactly_one_name_token():
    """v1.29 D2 rule applied to F-O: only NAME AdvectionRK4_3D -> AdvectionRK4_3D_KELP (comments, docstrings, imports equal)."""
    same_len, diff = _token_diff(O.FO_STOCK.read_bytes(), O.FO_COPY.read_bytes())
    assert same_len, "the token sequences have different lengths"
    assert len(diff) == 1, f"{len(diff)} differing tokens: {diff[:5]}"
    _, stock_tok, fork_tok = diff[0]
    assert stock_tok == (NAME, "AdvectionRK4_3D") and fork_tok == (NAME, "AdvectionRK4_3D_KELP"), (stock_tok, fork_tok)


def test_f_o_token_diff_rejects_changed_copies():
    stock, good = O.FO_STOCK.read_bytes(), O.FO_COPY.read_bytes()

    def verdict(b):
        same, d = _token_diff(stock, b)
        return same and len(d) == 1 and d[0][1] == (NAME, "AdvectionRK4_3D") and d[0][2] == (NAME, "AdvectionRK4_3D_KELP")

    assert verdict(good)
    assert not verdict(good + b"# a comment\n")
    assert not verdict(b"import os\n" + good)
    assert not verdict(stock)


# ------------------------------------------------------------------------------------------------- O1
def test_o1_one_parquet_file_one_row_group_per_write(run_a):
    path = _ok(run_a)
    pf, schema, cols = O.read_pq(path)
    assert path.suffix == ".parquet"
    assert "kelp_status" in schema.names, "not a KELP-path file (no kelp_status column, O2 (2))"
    assert pf.num_row_groups == 7, f"{pf.num_row_groups} row groups for 7 writes (t = 0, 14400, ..., 86400 s)"
    assert pf.metadata.row_group(0).column(0).compression == "ZSTD", "stock default compression is zstd"
    ts = [np.unique(g["t"]) for g in O.row_groups(path)]
    assert all(len(u) == 1 for u in ts), "a row group holds the rows of one write time"
    assert [float(u[0]) for u in ts] == [0.0, 14400.0, 28800.0, 43200.0, 57600.0, 72000.0, 86400.0]


def test_o1_existing_path_refused_unless_mode_w_and_a_second_execute_with_the_same_file_fails_as_stock(small_pair, tmp_path):
    (pset, out, cfg), _ = small_pair
    _, schema, _ = O.read_pq(out)
    assert "kelp_status" in schema.names, "the file under test must be a KELP-path file"
    copy = tmp_path / "copy.parquet"
    shutil.copy(out, copy)                                                      # never touch the shared module file
    with pytest.raises(ValueError):
        parcels.ParticleFile(str(copy), outputdt=O.DT)
    parcels.ParticleFile(str(copy), outputdt=O.DT, mode="w")                   # accepted (and unlinks the copy, as stock)
    # the same ParticleFile in a second execute: the exception of the stock path is the exception of the KELP path
    fs = p2lib.shared_fieldset()
    lon, lat, z = O.release_xyz(3)
    stock_exc = None
    ps = O.pset_of(lon, lat, z, fieldset=fs)
    pf = parcels.ParticleFile(str(tmp_path / "stock.parquet"), outputdt=O.DT, mode="w")
    ps.execute(parcels.kernels.AdvectionRK4_3D, dt=O.DT, runtime=O.DT, output_file=pf, verbose_progress=False)
    try:
        ps.execute(parcels.kernels.AdvectionRK4_3D, dt=O.DT, runtime=O.DT, output_file=pf, verbose_progress=False)
    except Exception as e:                                                      # noqa: BLE001
        stock_exc = type(e)
    assert stock_exc is not None, "the stock path accepted a second execute with the same ParticleFile"
    ps2 = O.pset_of(lon, lat, z, fieldset=fs)
    pf2 = O.execute(ps2, [ri.AdvectionRK4_3D_KELP], O.DT, out=tmp_path / "kelp.parquet", outputdt=O.DT, config=cfg)
    with pytest.raises(stock_exc):
        with p2lib.kelp_env(config=cfg):
            ps2.execute([ri.AdvectionRK4_3D_KELP], dt=O.DT, runtime=O.DT, output_file=pf2, verbose_progress=False)


# ------------------------------------------------------------------------------------------------- O2
def test_o2_default_particle_columns_and_types_kelp_path_vs_fork_stock_path(run_a, run_c):
    _, schema, _ = O.read_pq(_ok(run_a))
    assert [f.name for f in schema] == ["t", "z", "y", "x", "particle_id", "kelp_status", "failure_reason"]
    assert [str(f.type) for f in schema] == ["double", "float", "float", "float", "int64", "int8", "int8"]
    _, sschema, _ = O.read_pq(_ok(run_c))
    assert [f.name for f in sschema] == ["t", "z", "y", "x", "particle_id"], "the fork's stock path writes the five stock columns only"
    assert [str(f.type) for f in sschema] == ["double", "float", "float", "float", "int64"]


def test_o2_f_o_pclass_columns_then_the_two_extras(run_b, run_d):
    _, schema, _ = O.read_pq(_ok(run_b))
    assert [f.name for f in schema] == ["t", "z", "y", "x", "particle_id", "age", "kelp_status", "failure_reason"]
    assert [str(f.type) for f in schema] == ["double", "double", "double", "double", "int64", "float", "int8", "int8"]
    _, sschema, _ = O.read_pq(_ok(run_d))
    assert [f.name for f in sschema] == ["t", "z", "y", "x", "particle_id", "age"]


def test_o2_no_other_column_no_slot_no_state_no_diagnostics(small_pair):
    (_, out, _), _ = small_pair
    _, schema, _ = O.read_pq(out)
    assert "kelp_status" in schema.names
    assert set(schema.names) == {"t", "z", "y", "x", "particle_id", "kelp_status", "failure_reason"}, schema.names


# ------------------------------------------------------------------------------------------------- O7
def _meta_ok(meta, keys_stock_ref):
    assert list(meta) == list(keys_stock_ref) + list(O.OUTPUT_METADATA_KEYS), list(meta)


def test_o7_keys_are_the_stock_reference_keys_then_output_metadata_keys(run_a, run_b):
    _, ref, _ = O.read_pq(O.SHORT_REF)
    _, a, _ = O.read_pq(_ok(run_a))
    _meta_ok(O.schema_meta(a), O.schema_meta(ref))
    _, fo_ref, _ = O.read_pq(O.FO_REF)
    _, b, _ = O.read_pq(_ok(run_b))
    _meta_ok(O.schema_meta(b), O.schema_meta(fo_ref))
    assert tuple(O.schema_meta(ref)) == O.STOCK_METADATA_KEYS
    assert tuple(io_i.OUTPUT_METADATA_KEYS) == O.OUTPUT_METADATA_KEYS


def test_o7_values_of_the_script_run_mesh_from_the_fieldset_production_defaults(run_a):
    _, a, _ = O.read_pq(_ok(run_a))
    m = O.schema_meta(a)
    assert m["parcels_kernels"] == "AdvectionRK4_3D_KELP DeleteOnError"
    assert set(O.OUTPUT_METADATA_KEYS) <= set(m), "no KELP-path schema metadata (O7 (2))"
    assert m["kelp_output_version"] == "1" == io_i.OUTPUT_FORMAT_VERSION
    assert m["kelp_mesh_source"] == "fieldset"
    assert Path(m["kelp_mesh_path"]).resolve() == Path(p2lib.PERU_MESH).resolve(), m["kelp_mesh_path"]
    assert (m["kelp_w_source"], m["kelp_w_surface"], m["kelp_w_file"]) == ("continuity", "fixw", "")
    assert m["kelp_on_exhausted"] == "stop"
    assert m["kelp_dt_s"] == "1200" and m["kelp_t_run_start_s"] == "0.0"
    assert m["kelp_device"] == "cpu", m["kelp_device"]           # P4-T4b, D-108 (1): a CPU-build run records its device
    assert re.fullmatch(r"[0-9a-f]{40}(-dirty)?|unknown", m["parcels_fork_commit"]), m["parcels_fork_commit"]


def test_o7_values_with_a_config_file_equal_kelp_run_config_and_kelp_output_metadata(small_pair):
    (pset, out, cfg), _ = small_pair
    _, schema, _ = O.read_pq(out)
    m = O.schema_meta(schema)
    assert "kelp_status" in schema.names and "kelp_w_source" in m, "not a KELP-path file"
    rc = ri.kelp_run_config(pset)
    assert m["kelp_w_source"] == rc.w_source.value == "continuity" and m["kelp_w_surface"] == rc.w_surface.value == "fixw"
    assert m["kelp_mesh_source"] == "file" and m["kelp_mesh_path"] == rc.mesh_path
    assert m["kelp_w_file"] == "" and m["kelp_on_exhausted"] == rc.on_exhausted
    assert m["parcels_kernels"] == "AdvectionRK4_3D_KELP"
    md = io_i.kelp_output_metadata(pset)
    assert list(md) == list(O.OUTPUT_METADATA_KEYS) and all(isinstance(v, str) for v in md.values())
    assert {k: m[k] for k in O.OUTPUT_METADATA_KEYS} == md, "kelp_output_metadata(pset) is what the file holds"


def test_o7_two_runs_of_the_same_script_write_identical_schemas(small_pair):
    (_, a, _), (_, b, _) = small_pair
    _, sa, _ = O.read_pq(a)
    _, sb, _ = O.read_pq(b)
    assert "kelp_status" in sa.names
    assert sa.equals(sb, check_metadata=True), "schemas (incl. metadata) of two identical runs differ: a wall-clock value?"
    assert O.schema_meta(sa) == O.schema_meta(sb)


# ------------------------------------------------------------------------------------------------- O8
def _git_expectation(cwd):
    rc, head = O.git_out(["rev-parse", "HEAD"], cwd)
    _, dirty = O.git_out(["status", "--porcelain", "--untracked-files=no", "--", "src"], cwd)
    return head + ("-dirty" if dirty else "")


def test_o8_main_checkout_equals_git_head_plus_dirty_flag():
    v = io_i.parcels_fork_commit()
    assert re.fullmatch(r"[0-9a-f]{40}(-dirty)?", v), v
    assert v == _git_expectation(Path(parcels.__file__).resolve().parents[2]), v
    assert io_i.parcels_fork_commit() == v, "computed once per process"


_PROBE = ("import parcels.kelp.io.interfaces as i; print('FORK_COMMIT=' + i.parcels_fork_commit())")


def _commit_in(src_parent: Path):
    r = O.run_cmd([REPO / "orchestra" / "bin" / "run", "env", f"PYTHONPATH={src_parent / 'src'}", "python", "-c", _PROBE],
                  env=O.env_without_kelp_vars())
    lines = [ln for ln in r["log"].splitlines() if ln.startswith("FORK_COMMIT=")]
    return r, (lines[-1].split("=", 1)[1] if lines else None)


def test_o8_copy_of_src_in_a_scratch_git_tree_clean_dirty_and_outside_a_tree(tmp_path):
    """A copy of this checkout's src/ in a scratch git repository: HEAD (clean); a modified tracked file under src/ adds
    "-dirty"; an untracked file under src/ and a modified tracked file outside src/ do not; the same copy outside any git tree
    gives "unknown"."""
    src = Path(parcels.__file__).resolve().parents[1]
    ign = shutil.ignore_patterns("__pycache__", "*.pyc", ".git")
    outside = tmp_path / "outside"
    shutil.copytree(src, outside / "src", ignore=ign)
    r, v = _commit_in(outside)
    assert v == "unknown", (v, r["log"][-1500:])
    repo = tmp_path / "repo"
    shutil.copytree(src, repo / "src", ignore=ign)
    (repo / "README.txt").write_text("a\n")
    git = ["-c", "user.name=t", "-c", "user.email=t@t"]
    O.git_out(["init", "-q"], repo)
    O.git_out(["add", "-A"], repo)
    O.git_out([*git, "commit", "-q", "-m", "scratch"], repo)
    _, head = O.git_out(["rev-parse", "HEAD"], repo)
    r, v = _commit_in(repo)
    assert v == head, (v, head, r["log"][-1500:])
    (repo / "README.txt").write_text("b\n")                                 # tracked, outside src/
    (repo / "src" / "untracked_probe.txt").write_text("x\n")               # untracked, under src/
    _, v = _commit_in(repo)
    assert v == head, "only a modified tracked file under src/ makes the commit dirty"
    init = repo / "src" / "parcels" / "__init__.py"
    init.write_text(init.read_text() + "\n# dirty\n")
    _, v = _commit_in(repo)
    assert v == head + "-dirty", v


# ------------------------------------------------------------------------------------------------- O9
def test_o9_pclass_field_metadata_equals_the_stock_reference_bytewise(run_a, run_b):
    _, ref, _ = O.read_pq(O.SHORT_REF)
    _, a, _ = O.read_pq(_ok(run_a))
    assert "kelp_status" in a.names, "not a KELP-path file (O2 (2))"
    for n in ref.names:
        assert a.field(n).metadata == ref.field(n).metadata, n
    _, fo_ref, _ = O.read_pq(O.FO_REF)
    _, b, _ = O.read_pq(_ok(run_b))
    assert "kelp_status" in b.names
    for n in fo_ref.names:
        assert b.field(n).metadata == fo_ref.field(n).metadata, n
    assert O.field_meta(b, "age") == {"long_name": "particle age", "units": "s"}
    assert O.field_meta(a, "t")["units"] == "seconds since 2013-10-01 12:00:00"


def test_o9_the_two_extra_fields_carry_exactly_the_contract_attributes(run_a):
    _, a, _ = O.read_pq(_ok(run_a))
    assert "kelp_status" in a.names and "failure_reason" in a.names, "no extra columns (O2 (2))"
    assert O.field_meta(a, "kelp_status") == O.STATUS_ATTRS == dict(io_i.OUTPUT_STATUS_ATTRS)
    assert O.field_meta(a, "failure_reason") == O.REASON_ATTRS == dict(io_i.OUTPUT_REASON_ATTRS)


# ------------------------------------------------------------------------------------------------- O11
def _compare_with_reference(path, ref_path, kernels_kelp, n_extra):
    _, ref, _ = O.read_pq(ref_path)
    pf, sch, _ = O.read_pq(path)
    rpf, _, _ = O.read_pq(ref_path)
    n = len(ref.names)
    assert [f for f in sch][:n] == [f for f in ref], "pclass fields (names, order, Arrow types, field metadata)"
    for f, g in zip(list(sch)[:n], list(ref)):
        assert f.metadata == g.metadata, f.name
    assert len(sch.names) == n + n_extra
    ms, mr = O.schema_meta(sch), O.schema_meta(ref)
    keys = list(mr) + (list(O.OUTPUT_METADATA_KEYS) if n_extra else [])
    assert list(ms) == keys, list(ms)
    for k in mr:
        if k == "parcels_version":
            continue
        if k == "parcels_kernels":
            assert ms[k] == kernels_kelp, ms[k]
        else:
            assert ms[k] == mr[k], k
    assert pf.num_row_groups == rpf.num_row_groups
    ta = [sorted(np.unique(g["t"]).tolist()) for g in O.row_groups(path)]
    tb = [sorted(np.unique(g["t"]).tolist()) for g in O.row_groups(ref_path)]
    assert ta == tb, "write times per row group"


def test_o11_a_g23_copy_vs_short_1k_1d_reference(run_a):
    _compare_with_reference(_ok(run_a), O.SHORT_REF, "AdvectionRK4_3D_KELP DeleteOnError", 2)


def test_o11_b_f_o_copy_vs_f_o_reference(run_b):
    _compare_with_reference(_ok(run_b), O.FO_REF, "AdvectionRK4_3D_KELP Age DeleteOnError", 2)


def test_o11_c_fork_stock_path_equals_the_stock_reference_except_parcels_version(run_a, run_c, run_b, run_d):
    """The KELP-path files exist (precondition: the same scripts' KELP copies ran) and the fork's stock path (stock kernel)
    writes a schema equal to the stock reference's except parcels_version, for both references."""
    assert "kelp_status" in O.read_pq(_ok(run_a))[1].names and "kelp_status" in O.read_pq(_ok(run_b))[1].names, "KELP-path files expected"
    _compare_with_reference(_ok(run_c), O.SHORT_REF, "AdvectionRK4_3D DeleteOnError", 0)
    _compare_with_reference(_ok(run_d), O.FO_REF, "AdvectionRK4_3D Age DeleteOnError", 0)
    _, sa, _ = O.read_pq(run_c["out"])
    _, ref, _ = O.read_pq(O.SHORT_REF)
    assert sa.equals(ref, check_metadata=False)


# ------------------------------------------------------------------------------------------------- O12
@pytest.mark.parametrize("name", ["kelp_status", "failure_reason"])
def test_o12_a_pclass_variable_named_like_an_extra_column_is_refused_without_output(name, tmp_path):
    cfg = O.default_cfg(tmp_path)
    pclass = parcels.Particle.add_variable(parcels.Variable(name, dtype=np.int8, initial=0))
    lon, lat, z = O.release_xyz(5)
    pset = O.pset_of(lon, lat, z, pclass=pclass)
    out = tmp_path / "o12.parquet"
    with pytest.raises(ValueError) as ei:
        O.execute(pset, [ri.AdvectionRK4_3D_KELP], 2 * O.DT, out=out, outputdt=O.DT, config=cfg)
    assert name in str(ei.value) and "O12" in str(ei.value), str(ei.value)
    assert not out.exists(), "a refusal leaves no output file (O6 (1))"


def test_o12_outputdt_not_a_whole_multiple_of_dt_is_refused_without_output(tmp_path):
    cfg = O.default_cfg(tmp_path)
    lon, lat, z = O.release_xyz(5)
    pset = O.pset_of(lon, lat, z)
    out = tmp_path / "o12b.parquet"
    with pytest.raises(ValueError) as ei:
        O.execute(pset, [ri.AdvectionRK4_3D_KELP], 3 * O.DT, out=out, outputdt=1800.0, config=cfg)
    assert "1800" in str(ei.value) and "1200" in str(ei.value), str(ei.value)
    assert not out.exists()


def test_o12_the_refusal_comes_before_the_first_step(tmp_path):
    """No step ran: a following valid execute starts at t = 0 and the file's first row group is t = 0."""
    cfg = O.default_cfg(tmp_path)
    lon, lat, z = O.release_xyz(5)
    pset = O.pset_of(lon, lat, z)
    with pytest.raises(ValueError):
        O.execute(pset, [ri.AdvectionRK4_3D_KELP], 3 * O.DT, out=tmp_path / "x.parquet", outputdt=1800.0, config=cfg)
    out = tmp_path / "ok.parquet"
    O.execute(pset, [ri.AdvectionRK4_3D_KELP], 2 * O.DT, out=out, outputdt=O.DT, config=cfg)
    groups = O.row_groups(out)
    assert [float(np.unique(g["t"])[0]) for g in groups] == [0.0, 1200.0, 2400.0]
    assert "kelp_status" in groups[0], "KELP-path file expected"
