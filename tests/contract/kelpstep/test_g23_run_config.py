"""G2.3 run_config_resolver (tolerances.yaml P2.G2.3 run_config_resolver; MERGE_SPEC v1.5 W8, v1.25 C1-C6, v1.24 K3 (1)-(2),
D-052 addition (1), D-053, D-054). Boolean for the resolver; max (abs 1e-6 m) for the execute part.

Function level: resolve_run_config({mesh_path}) -> (CONTINUITY, FIXW, w_file None, "stop"); each W key alone -> the other key's
default; enum members and value strings accepted; out-of-enum value, missing mesh_path, w_file missing for FILE or given for
CONTINUITY, unknown key -> ValueError naming the key. load_run_config: (i) unset -> (b) PARCELS_KELP_MESH gives the defaults
with that mesh_path, (c) neither -> ValueError naming both variables, MESH = "" -> "set but empty"; (ii) a path that does not
exist, a directory, invalid TOML -> ValueError naming PARCELS_KELP_CONFIG, the path and the case; a file's mesh_path wins over
a set PARCELS_KELP_MESH; a TOML file round-trips; (iii) PARCELS_KELP_CONFIG = "" -> ValueError "set but empty".
Execute level (ParticleSet.execute on the KELP path, 1 step, the 10k release set, the fieldset as oracle/golden_parcels.py
builds it, both variables removed unless stated): (a) stock fieldset as is -> kelp_run_config == (derived mesh by samefile,
CONTINUITY, FIXW, None, "stop"), C6 INFO line ending mesh_source=fieldset; (b) node source deleted + PARCELS_KELP_MESH ->
mesh_path == that string, mesh_source=env; (b') the source set to the W10 grid_U file + PARCELS_KELP_MESH -> (a) not accepted,
an INFO reason line, mesh_source=env; (c) source deleted and MESH absent -> ValueError naming both variables, MESH = "" ->
"set but empty"; (ii) a keyless TOML file -> (CONTINUITY, FIXW), mesh_source=file; explicit continuity + residual gives the per-step
fixture's t = 0 outputs within 1e-6 m, the keyless (fixw) run differs from them by more than 1e-6 m in v for at least one
main-set particle.
"""
import contextlib
import functools
import os
from pathlib import Path

import numpy as np
import pytest

import p2lib
import parcels.kelp.run.interfaces as ri

MESH = str(p2lib.PERU_MESH)
CFG_ENV, MESH_ENV = "PARCELS_KELP_CONFIG", "PARCELS_KELP_MESH"


def fields(cfg):
    return (str(cfg.w_source.value if hasattr(cfg.w_source, "value") else cfg.w_source),
            str(cfg.w_surface.value if hasattr(cfg.w_surface, "value") else cfg.w_surface), cfg.w_file, cfg.on_exhausted)


# ---------------------------------------------------------------------------------------------- resolve_run_config
def test_defaults_per_key():
    assert ri.RUN_CONFIG_ENV == CFG_ENV and ri.MESH_ENV == MESH_ENV, "the environment variable names are contract names"
    cfg = ri.resolve_run_config({"mesh_path": MESH})
    assert fields(cfg) == ("continuity", "fixw", None, "stop")
    assert cfg.mesh_path == MESH and isinstance(cfg.mesh_path, str)
    assert fields(ri.resolve_run_config({"mesh_path": MESH, "w_surface": "residual"})) == ("continuity", "residual", None, "stop")
    assert fields(ri.resolve_run_config({"mesh_path": MESH, "w_source": "file", "w_file": "/x/W.nc"})) == (
        "file", "fixw", "/x/W.nc", "stop")
    assert fields(ri.resolve_run_config({"mesh_path": MESH, "on_exhausted": "cycle"}))[3] == "cycle"


def test_enum_members_value_strings_and_pathlike():
    from parcels.gpu.interfaces import WSource, WSurface
    cfg = ri.resolve_run_config({"mesh_path": Path(MESH), "w_source": WSource.CONTINUITY, "w_surface": WSurface.RESIDUAL})
    assert fields(cfg) == ("continuity", "residual", None, "stop")
    assert cfg.w_source is WSource.CONTINUITY and cfg.w_surface is WSurface.RESIDUAL
    assert cfg.mesh_path == MESH and isinstance(cfg.mesh_path, str), "a PathLike mesh_path is stored as str"
    cfg2 = ri.resolve_run_config({"mesh_path": MESH, "w_source": "file", "w_surface": "fixw", "w_file": Path("/x/W.nc")})
    assert cfg2.w_source is WSource.FILE and cfg2.w_surface is WSurface.FIXW and str(cfg2.w_file) == "/x/W.nc"


@pytest.mark.parametrize("mapping,key", [
    ({"w_source": "continuity"}, "mesh_path"),
    ({"mesh_path": MESH, "w_source": "Continuity"}, "w_source"),
    ({"mesh_path": MESH, "w_source": "continuity ", "w_surface": "fixw"}, "w_source"),
    ({"mesh_path": MESH, "w_surface": "FIXW"}, "w_surface"),
    ({"mesh_path": MESH, "w_surface": 1}, "w_surface"),
    ({"mesh_path": MESH, "w_source": ["file"]}, "w_source"),
    ({"mesh_path": MESH, "on_exhausted": "loop"}, "on_exhausted"),
    ({"mesh_path": MESH, "w_source": "file"}, "w_file"),
    ({"mesh_path": MESH, "w_source": "continuity", "w_file": "/x/W.nc"}, "w_file"),
    ({"mesh_path": MESH, "w_surfce": "fixw"}, "w_surfce"),
], ids=["no-mesh", "Continuity", "trailing-space", "FIXW", "number", "list", "on_exhausted", "file-without-w_file",
        "w_file-for-continuity", "unknown-key"])
def test_resolver_refusals_name_the_key(mapping, key):
    with pytest.raises(ValueError) as ei:
        ri.resolve_run_config(mapping)
    assert key in str(ei.value), f"message must name {key!r}: {ei.value}"


def test_unknown_key_message_lists_parity():
    """WD6: the unknown-key message of resolve_run_config names the offending key and lists `parity` among the allowed keys."""
    with pytest.raises(ValueError) as ei:
        ri.resolve_run_config({"mesh_path": MESH, "w_surfce": "fixw"})
    assert "w_surfce" in str(ei.value) and "parity" in str(ei.value), f"message must name 'w_surfce' and list 'parity': {ei.value}"


# ---------------------------------------------------------------------------------------------- load_run_config
def test_load_unset_with_mesh_variable_gives_the_defaults():
    cfg = ri.load_run_config(environ={MESH_ENV: "/some/where/mesh.nc"})
    assert fields(cfg) == ("continuity", "fixw", None, "stop") and cfg.mesh_path == "/some/where/mesh.nc"


def test_load_unset_without_mesh_names_both_variables():
    with pytest.raises(ValueError) as ei:
        ri.load_run_config(environ={})
    assert CFG_ENV in str(ei.value) and MESH_ENV in str(ei.value), str(ei.value)


def test_load_mesh_variable_empty_is_refused():
    with pytest.raises(ValueError) as ei:
        ri.load_run_config(environ={MESH_ENV: ""})
    assert MESH_ENV in str(ei.value) and "set but empty" in str(ei.value)


def test_load_config_variable_empty_is_refused_not_defaulted():
    for env in ({CFG_ENV: ""}, {CFG_ENV: "", MESH_ENV: MESH}):
        with pytest.raises(ValueError) as ei:
            ri.load_run_config(environ=env)
        assert CFG_ENV in str(ei.value) and "set but empty" in str(ei.value)


def test_load_config_file_cases_name_variable_path_and_case(tmp_path):
    missing = tmp_path / "nope.toml"
    with pytest.raises(ValueError) as ei:
        ri.load_run_config(environ={CFG_ENV: str(missing)})
    assert CFG_ENV in str(ei.value) and str(missing) in str(ei.value) and "does not exist" in str(ei.value)
    directory = tmp_path / "a_directory"
    directory.mkdir()
    with pytest.raises(ValueError) as ei:
        ri.load_run_config(environ={CFG_ENV: str(directory)})
    assert CFG_ENV in str(ei.value) and str(directory) in str(ei.value) and "cannot be read" in str(ei.value)
    bad = tmp_path / "bad.toml"
    bad.write_text("mesh_path = = nope\n")
    with pytest.raises(ValueError) as ei:
        ri.load_run_config(environ={CFG_ENV: str(bad)})
    assert CFG_ENV in str(ei.value) and str(bad) in str(ei.value) and "not valid TOML" in str(ei.value)
    notutf8 = tmp_path / "latin1.toml"
    notutf8.write_bytes(b'mesh_path = "caf\xe9"\n')
    with pytest.raises(ValueError) as ei:
        ri.load_run_config(environ={CFG_ENV: str(notutf8)})
    assert CFG_ENV in str(ei.value) and "not valid TOML" in str(ei.value)
    nomesh = tmp_path / "nomesh.toml"
    nomesh.write_text('w_surface = "residual"\n')
    with pytest.raises(ValueError) as ei:
        ri.load_run_config(environ={CFG_ENV: str(nomesh), MESH_ENV: MESH})
    assert "mesh_path" in str(ei.value), "a set config file never falls back to PARCELS_KELP_MESH or the defaults"
    typo = tmp_path / "typo.toml"
    typo.write_text(f'mesh_path = "{MESH}"\nw_surfce = "fixw"\n')
    with pytest.raises(ValueError) as ei:
        ri.load_run_config(environ={CFG_ENV: str(typo)})
    assert "w_surfce" in str(ei.value)


def test_load_toml_round_trip_and_file_mesh_wins_over_the_mesh_variable(tmp_path):
    only_mesh = p2lib.write_config(tmp_path / "only_mesh.toml", mesh_path="/file/mesh.nc")
    cfg = ri.load_run_config(environ={CFG_ENV: str(only_mesh), MESH_ENV: "/env/mesh.nc"})
    assert cfg.mesh_path == "/file/mesh.nc", "the file's mesh_path wins over PARCELS_KELP_MESH"
    assert fields(cfg) == ("continuity", "fixw", None, "stop")
    full = tmp_path / "full.toml"
    full.write_text('mesh_path = "/file/mesh.nc"\nw_source = "file"\nw_surface = "residual"\nw_file = "/file/W.nc"\n'
                    'on_exhausted = "cycle"\nparity = true\n')           # FILE + RESIDUAL needs parity = true at load_run_config (WD2, WD3)
    cfg = ri.load_run_config(environ={CFG_ENV: str(full)})
    assert fields(cfg) == ("file", "residual", "/file/W.nc", "cycle") and cfg.mesh_path == "/file/mesh.nc"
    parity = p2lib.parity_config(tmp_path)
    assert fields(ri.load_run_config(environ={CFG_ENV: str(parity)})) == ("continuity", "residual", None, "stop")


# ---------------------------------------------------------------------------------------------- execute level
def one_step(config=None, mesh=None, source="keep", expect_error=None, particles=None):
    """Run the 10k release set for one step on the KELP path. `source`: "keep" (stock fieldset as is), None (node source
    deleted) or a path (node source set). Returns (kelp_run_config, SoA snapshot, [INFO lines]) or the ValueError."""
    rel = p2lib.release_set() if particles is None else p2lib.release_set()[:particles]
    fs = p2lib.shared_fieldset()
    ctx = contextlib.nullcontext() if source == "keep" else p2lib.node_source(fs, source)
    pset = p2lib.make_pset(fs, rel[:, 0], rel[:, 1], rel[:, 2])
    with ctx, p2lib.kelp_env(config=config, mesh=mesh), p2lib.capture_logs() as lines:
        if expect_error:
            with pytest.raises(ValueError) as ei:
                p2lib.execute(pset, [ri.AdvectionRK4_3D_KELP], 1)
            return ei.value, None, list(lines)
        p2lib.execute(pset, [ri.AdvectionRK4_3D_KELP], 1)
        cfg = ri.kelp_run_config(pset)
        snap = p2lib.snap(ri.kelp_state(pset))
    return cfg, snap, [ln for ln in lines if "KELP path" in ln]


def c6_line(lines):
    cand = [ln for ln in lines if "mesh_path=" in ln and "w_source=" in ln]
    assert cand, f"no C6 INFO line in {lines}"
    return cand[-1].rstrip()


@functools.cache
def keyless_run():
    """The unset-case run of the stock fieldset (a plain cached function: a stub's NotImplementedError is a FAIL)."""
    return one_step()


def test_unset_case_a_infers_the_mesh_from_the_fieldset():
    cfg, _, lines = keyless_run()
    assert os.path.samefile(cfg.mesh_path, MESH)
    assert fields(cfg) == ("continuity", "fixw", None, "stop")
    line = c6_line(lines)
    assert "w_source=continuity" in line and "w_surface=fixw" in line and "mesh_source=fieldset" in line.split(), line


def test_unset_case_b_mesh_from_the_environment_when_the_source_is_removed():
    cfg, _, lines = one_step(mesh=MESH, source=None)
    assert cfg.mesh_path == MESH and fields(cfg) == ("continuity", "fixw", None, "stop")
    assert "mesh_source=env" in c6_line(lines).split()


def test_unset_case_b_prime_a_source_that_is_not_the_mesh_is_rejected_with_a_reason():
    cfg, _, lines = one_step(mesh=MESH, source=str(p2lib.W10["U"]))
    assert cfg.mesh_path == MESH and fields(cfg) == ("continuity", "fixw", None, "stop")
    assert "mesh_source=env" in c6_line(lines).split()
    reasons = [ln for ln in lines if "mesh not inferred from the fieldset" in ln]
    assert reasons, f"no 'KELP path: mesh not inferred from the fieldset: <reason>' line in {lines}"


def test_unset_case_c_without_any_mesh_source_names_both_variables():
    err, _, _ = one_step(source=None, expect_error=True)
    assert CFG_ENV in str(err) and MESH_ENV in str(err), str(err)


def test_unset_case_c_empty_mesh_variable_is_set_but_empty():
    err, _, _ = one_step(mesh="", source=None, expect_error=True)
    assert MESH_ENV in str(err) and "set but empty" in str(err), str(err)


def test_config_variable_empty_at_execute_is_refused():
    err, _, _ = one_step(config="", expect_error=True)
    assert CFG_ENV in str(err) and "set but empty" in str(err), str(err)


def test_keyless_toml_file_gives_the_defaults_and_mesh_source_file(tmp_path):
    cfgfile = p2lib.write_config(tmp_path / "keyless.toml")                       # mesh_path only
    cfg, _, lines = one_step(config=cfgfile, mesh="/does/not/exist.nc")             # MESH is not read when the file is set
    assert cfg.mesh_path == MESH and fields(cfg) == ("continuity", "fixw", None, "stop")
    assert "mesh_source=file" in c6_line(lines).split()


def test_explicit_parity_config_equals_the_per_step_fixture_and_the_default_differs(tmp_path, record_property):
    """continuity + residual set explicitly -> kelp_run_config (CONTINUITY, RESIDUAL) and the t = 0 per-step fixture outputs
    within 1e-6 m; the keyless (continuity + fixw) run differs from them by more than 1e-6 m in v for at least one main-set
    particle (the default is not silently residual)."""
    cfg, snap, lines = one_step(config=p2lib.parity_config(tmp_path))
    assert fields(cfg) == ("continuity", "residual", None, "stop")
    assert "mesh_source=file" in c6_line(lines).split()
    s = p2lib.start_state(0)
    h, v = p2lib.separation(snap["lon"], snap["lat"], snap["z"], s["out_lon"], s["out_lat"], s["out_z"])
    record_property("parity.max_h_m", float(h.max()))
    record_property("parity.max_v_m", float(v.max()))
    assert h.max() <= p2lib.ABS_STEP and v.max() <= p2lib.ABS_STEP, f"max h {h.max():.3g}, max v {v.max():.3g}"
    _, default_snap, _ = keyless_run()
    h2, v2 = p2lib.separation(default_snap["lon"], default_snap["lat"], default_snap["z"], s["out_lon"], s["out_lat"],
                              s["out_z"])
    main = p2lib.subset_masks()["main"]
    record_property("default_vs_parity.max_v_main_m", float(v2[main].max()))
    assert (v2[main] > p2lib.ABS_STEP).any(), "the keyless run equals the residual run: the production default fixw is not applied"
