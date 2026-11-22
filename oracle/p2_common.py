"""Shared helpers of the Phase 2 KELP fixtures (MERGE_SPEC v1.28). Oracle env only; imports KELP, never the fork.

Used by oracle/fixture_kelp_step.py, fixture_kelp_edge.py, fixture_kelp_bracket.py (scripts import it by path; the
sha256 of this file is recorded in every PROVENANCE.json next to the script's own). It calls KELP's own functions
(load_config, load_mesh, set_exact_nearest, apply_grid_hash_cell_rule, _open_run_dataset, extract_time_info,
_VelCache, _resolve_time_bracket, _build_vel_payload, rk4_step, find_nearest_nodes, find_containing_elements) and
re-implements none of them.
"""
import contextlib
import hashlib
import io
import json
import os
import platform
import subprocess
import sys
from datetime import datetime, timezone
from types import SimpleNamespace

import numpy as np

REPO = "/home/danliba/parcels-gpu"
D = "/home/danliba/data/derived/p0"
G = "/home/danliba/data/golden"
MESH = f"{D}/mesh/PSY4V3R1_peru_mesh_mask.nc"
FORC = f"{D}/forcing/w10/PSY4V3R1_peru_1d_20131001_20131011_grid_"
GOLD_DIR = f"{G}/p0/kelp/w10_10k"
GOLD_CFG = f"{GOLD_DIR}/kelp_config.yaml"
GOLD_NC = f"{GOLD_DIR}/kelp_traj.nc"
GOLD_RELEASE = f"{GOLD_DIR}/release_set.txt"
P1_STATIC = f"{G}/p1/kelp_reader/static.npz"
KELP_COMMIT = "e72e3b76f5463d13eb1ee9081c89236b6356ac91"
DT = 1200.0
R007_COL = 256


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def setup():
    """The mesh/dataset/cache exactly as run_tracking sets them up for the p0 golden config (tracking.py:3029-3109)."""
    import kelp
    import kelp.tracking as kt
    from kelp.core.config import load_config
    from kelp.core.mesh import apply_grid_hash_cell_rule, set_exact_nearest
    from kelp.readers import _open_run_dataset, _prepare_dataset, extract_time_info, get_reader

    log = io.StringIO()
    cfg = load_config(GOLD_CFG)
    reader = get_reader(cfg.mesh.type)
    with contextlib.redirect_stdout(log):
        mesh = reader.load_mesh(cfg.mesh)
    # run_tracking: set_exact_nearest(mesh, bool(config.mesh.exact_nearest)), then the cell rule (tracking.py:3056-3077)
    set_exact_nearest(mesh, bool(getattr(cfg.mesh, "exact_nearest", False)))
    rule = getattr(cfg.mesh, "grid_hash_cell_rule", "occupancy")
    with contextlib.redirect_stdout(log):
        rep = apply_grid_hash_cell_rule(mesh, rule)
    with contextlib.redirect_stdout(log):
        ds = _open_run_dataset(reader, mesh, cfg)
        _prepare_dataset(reader, mesh, ds)
    file_times, file_dt = extract_time_info(ds)
    n_time = ds.sizes["time"]
    assert n_time == 11 and np.array_equal(file_times, np.arange(11) * 86400.0), file_times
    ny, nx = mesh._structured_shape
    return SimpleNamespace(kelp=kelp, kt=kt, cfg=cfg, reader=reader, mesh=mesh, ds=ds, file_times=np.asarray(file_times),
                           n_time=n_time, ny=ny, nx=nx, mode=cfg.mode, rule=rule, rep=rep, log=log,
                           exact_nearest=bool(mesh.metadata.get("exact_nearest", False)),
                           grid_hash_cell=float(mesh._gh_cell_size))


def new_cache(S):
    return S.kt._VelCache(velocity_float32=getattr(S.cfg.numerics, "velocity_float32", False),
                          prefetch_size=getattr(S.cfg.numerics, "prefetch_size", 1), direction=1,
                          n_time=S.n_time, cycle=False, shared=None)


def payload(S, cache, t, direction=1, mode="stop"):
    """KELP's run-loop payload at sim time t: (vel, vel_next, dt_to_next, file_idx) plus our index record."""
    bracket = S.kt._resolve_time_bracket(float(t), S.file_times, S.n_time, mode, direction=direction)
    assert bracket is not None, t
    vel, vel_next, dtn, fidx = S.kt._build_vel_payload(
        bracket, cache, S.reader, S.ds, S.mesh, S.mode, diffusion=S.cfg.numerics.diffusion, sample_vars=None,
        direction=direction, keep_extra=None)
    idx_next = -1
    if vel_next is not None:
        hits = [k for k, v in cache._cache.items() if v is vel_next]
        assert len(hits) == 1, hits
        idx_next = int(hits[0])
    rec = dict(idx_a=int(bracket[0]), idx_b=int(bracket[1]), t_a=float(bracket[2]), t_b=float(bracket[3]),
               t_wrapped=float(bracket[4]), idx_vel=int(fidx), idx_vel_next=idx_next,
               dt_to_next=0.0 if dtn is None else float(dtn),
               lerp=type(vel).__name__ == "LazyLerpField",
               alpha=float(vel.alpha) if type(vel).__name__ == "LazyLerpField" else None)
    return vel, vel_next, dtn, rec


def step(S, state, vel, vel_next, dtn, dt=DT):
    """The run loop's step call (tracking.py:2425-2436, defaults of the config) incl. its dt > dt_to_next downgrade."""
    from kelp.numerics.integrators import rk4_step
    if dtn is not None and dt > dtn + 1e-9:
        vel_next, dtn = None, None
    return rk4_step(state, vel, S.mesh, dt, 1.0, uv_interp="nemo_cgrid", vel_next=vel_next, dt_to_next=dtn)


def make_state(lon, lat, z, status=None, failure_reason=None):
    from kelp.core.particles import ParticleStatus, ParticleState
    P = len(lon)
    return ParticleState(lon=np.array(lon, np.float64), lat=np.array(lat, np.float64), z=np.array(z, np.float64),
                         status=(np.full(P, ParticleStatus.ALIVE, np.int32) if status is None
                                 else np.array(status, np.int32)),
                         nearest_node=np.full(P, -1, np.int32),
                         failure_reason=(np.zeros(P, np.int8) if failure_reason is None
                                         else np.array(failure_reason, np.int8)))


def read_golden():
    import xarray as xr
    d = xr.open_dataset(GOLD_NC)
    t0 = np.datetime64("2013-10-01T12:00:00", "ns")
    t = ((d["time"].values - t0) / np.timedelta64(1, "s")).astype(np.float64)
    out = dict(t=t, lon=d["lon"].values, lat=d["lat"].values, z=d["z"].values, status=d["status"].values,
               failure_reason=d["failure_reason"].values, release_lon=d["release_lon"].values,
               release_lat=d["release_lat"].values, release_z=d["release_z"].values, attrs=dict(d.attrs))
    d.close()
    return out


def git_info(*paths):
    head = subprocess.run(["git", "-C", REPO, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    st = subprocess.run(["git", "-C", REPO, "status", "--short", "--"] + [os.path.relpath(p, REPO) for p in paths],
                        capture_output=True, text=True).stdout.strip()
    return head, st


def provenance(out_dir, task, script, extra_scripts, inputs, command, checks, files, extra):
    import kelp
    import numba
    import xarray
    paths = [script] + list(extra_scripts)
    head, st = git_info(*paths)
    prov = dict(
        task=task, contract="MERGE_SPEC v1.28", decisions="D-052, D-053, D-054, D-055",
        created_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        code=f"KELP (CliDyn/kelp PR #6) commit {KELP_COMMIT}, kelp-tracker {kelp.__version__} in the oracle env (unmodified)",
        script=script, script_sha256=sha(script),
        producing_scripts=[dict(path=p, sha256=sha(p)) for p in paths],
        repo_git_head=head, git_status_of_scripts=st or "clean (tracked, unmodified)",
        command=command,
        inputs=inputs, files=files, self_checks=checks,
        env=dict(python=sys.version, platform=platform.platform(), numpy=np.__version__, numba=numba.__version__,
                 xarray=xarray.__version__, kelp=kelp.__version__, oracle_env="orchestra/bin/run-oracle (.pixi/envs/oracle)"),
        **extra)
    with open(f"{out_dir}/PROVENANCE.json", "w") as f:
        json.dump(prov, f, indent=1, default=str)
    return prov


def input_list(extra=()):
    manif = {}
    for line in open(f"{D}/MANIFEST.sha256"):
        h, n = line.split()
        manif[n] = h
    out = [dict(path=MESH, sha256=sha(MESH), manifest_sha256=manif["mesh/PSY4V3R1_peru_mesh_mask.nc"])]
    for g in ("T", "U", "V"):
        p = f"{FORC}{g}.nc"
        out.append(dict(path=p, sha256=sha(p), manifest_sha256=manif["forcing/w10/" + os.path.basename(p)]))
    for i in out:
        assert i["sha256"] == i["manifest_sha256"], i
    for p in extra:
        out.append(dict(path=p, sha256=sha(p)))
    return out


def r007(mesh_path=MESH):
    """The R-007 edge point by the rule of v1.12 'R-007 edge point' (0-based j, i; ny=390, nx=373)."""
    import xarray as xr
    m = xr.open_dataset(mesh_path)
    glamf = m["glamf"].values
    gphif = m["gphif"].values
    mbathy = m["mbathy"].values.astype(np.int64)
    e3t_0 = m["e3t_0"].values
    e3t_1d = m["e3t_1d"].values
    m.close()
    ny, nx = glamf.shape
    assert (ny, nx) == (390, 373)
    assert np.all(glamf[:, R007_COL] == glamf[0, R007_COL]), "glamf[:, 256] not constant"
    x = float(glamf[0, R007_COL])
    zw = np.concatenate([[0.0], np.cumsum(e3t_1d)])
    jj, ii = np.indices(mbathy.shape)
    kb = np.clip(mbathy - 1, 0, None)
    H = np.where(mbathy >= 1, zw[kb] + e3t_0[kb, jj, ii], 0.0)
    q = (mbathy >= 1) & (H > 300.0)
    cand = []
    for j in range(3, ny - 1):  # 3 <= j <= ny - 2
        if q[j - 1, 256] and q[j - 1, 257] and q[j, 256] and q[j, 257]:
            y = (float(gphif[j - 1, R007_COL]) + float(gphif[j, R007_COL])) / 2.0
            cand.append((abs(y + 10.0), j, y))
    assert cand, "no qualifying row"
    cand.sort(key=lambda c: (c[0], c[1]))
    _, jstar, y = cand[0]
    return dict(x=x, y=y, j_star=int(jstar), node_lat=float(gphif[jstar - 1, R007_COL]),
                upper_node_lat=float(gphif[jstar, R007_COL]), n_candidate_rows=len(cand),
                H_at_four_T=[float(H[jstar - 1, 256]), float(H[jstar - 1, 257]), float(H[jstar, 256]), float(H[jstar, 257])],
                glamf=glamf, gphif=gphif)
