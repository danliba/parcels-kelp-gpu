"""P5-O1d: stock KELP on F-B's 100,000 layout-(c) starts (oracle env only; no fork code is imported).

    orchestra/bin/run-oracle python oracle/p5_kelp_boundary.py --out-dir /home/danliba/oracle-scratch/p5o1d

Runs stock KELP (kelp-tracker 1.1.0, the pinned commit of the oracle env) on the release file of F-B
(/home/danliba/oracle-scratch/p5o1b/release_layout_c_100000.npz), all released at t = 0, 10 days (720 steps of 1200 s,
M31 records 0-10, on_exhausted stop), RK4 3-D, nemo_cgrid, temporal_interp, output every 12 steps (14,400 s). KELP's own
W treatment: W is rebuilt from continuity of the stored u / v (kelp.readers.nemo.reader._read_nemo_cgrid_3d), the
forcing file's vovecrtz is NOT read. Compares the final record (t = 864,000 s) with F-B's final_state.npz per id and
counts BC9-style classes from KELP's own mesh / element lookup (kelp.core.mesh.find_nearest_nodes +
find_containing_elements on the mesh KELP's reader builds from the same mesh_mask file).
"""
import argparse, hashlib, json, time
from importlib import metadata
from pathlib import Path

import numpy as np
import xarray as xr
import yaml

import kelp
from kelp.core.config import load_config
from kelp.core.mesh import find_containing_elements, find_nearest_nodes
from kelp.readers import get_reader
from kelp.tracking import run_tracking

D = "/home/danliba/data/derived/p0"
F = f"{D}/forcing/w10/PSY4V3R1_peru_1d_20131001_20131011_grid_"
MESH = f"{D}/mesh/PSY4V3R1_peru_mesh_mask.nc"
SCR = "/home/danliba/oracle-scratch/p5o1b"
DT = 1200.0
N_STEPS = 720
M_PER_DEG_LAT = 111120.0          # CR3 / bench/parity_case2.py separation()
DEG2RAD = np.pi / 180.0
# F-B's bc9_counts as reported by P5-O1b run 2 (orchestra/reports/P5-O1b-oracle-keeper.md); reported, not recomputed
FB_BC9 = {"code_pairs": {"1/0": 81228, "3/1": 18771, "3/2": 1}, "land": 2,
          "open_edge_exit": {"S": 6073, "N": 6412, "W": 6287}, "outside_other": 0}


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    return h.hexdigest()


def separation(lon_a, lat_a, z_a, lon_b, lat_b, z_b):
    dx = (lon_a - lon_b) * M_PER_DEG_LAT * np.cos(lat_b * DEG2RAD)
    dy = (lat_a - lat_b) * M_PER_DEG_LAT
    return np.hypot(dx, dy), np.abs(z_a - z_b)


def stats(d):
    d = np.asarray(d, np.float64)
    d = d[np.isfinite(d)]
    if d.size == 0:
        return {"n": 0, "median": None, "p95": None, "max": None}
    return {"n": int(d.size), "median": float(np.median(d)), "p95": float(np.percentile(d, 95)), "max": float(d.max())}


def pairs(s, r):
    out = {}
    for a, b in zip(s.tolist(), r.tolist()):
        k = f"{a}/{b}"
        out[k] = out.get(k, 0) + 1
    return dict(sorted(out.items()))


def bc9(mesh, status, lon, lat, n_wet, ny):
    """BC9-style counts from KELP's own element lookup. Rows j / columns i are raster (T-cell) indices of the mesh file."""
    nn = find_nearest_nodes(mesh, lon, lat)
    elem, _ = find_containing_elements(mesh, lon, lat, nn)
    elem = np.asarray(elem, np.int64)
    ok = elem >= 0
    ji = np.full((lon.size, 2), -1, np.int64)
    ji[ok] = mesh._nemo_cgrid_elem_ji[elem[ok]]
    dry = ok & (elem >= n_wet)
    alive, outside = status == 1, status == 3
    land = alive & dry
    south = outside & ok & (ji[:, 0] == 1)
    north = outside & ok & ~south & (ji[:, 0] == ny - 1)
    west = outside & ok & ~south & ~north & (ji[:, 1] == 1)
    other = outside & ~(south | north | west)
    return {"alive": int(alive.sum()), "outside": int(outside.sum()), "alive_elem_minus1": int((alive & ~ok).sum()),
            "land_alive_in_dry_ring": int(land.sum()),
            "open_edge_exit": {"S": int(south.sum()), "N": int(north.sum()), "W": int(west.sum())},
            "outside_other": int(other.sum()), "outside_other_elem_minus1": int((other & ~ok).sum()),
            "outside_other_dry_ring": int((other & dry).sum())}, elem, ji


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    a = ap.parse_args()
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    rel = np.load(f"{SCR}/release_layout_c_100000.npz")
    fb = np.load(f"{SCR}/final_state.npz")
    n = rel["lon"].size
    assert np.all(rel["release_t"] == 0.0)
    assert np.array_equal(fb["particle_id"], np.arange(n))
    relfile = out / "release.txt"
    np.savetxt(relfile, np.column_stack([rel["lon"], rel["lat"], rel["z"]]), fmt="%.17g", header="lon lat z (t=0)")
    cfg = {
        "mode": {"Fdrift2D": False, "Fdrift3D": True, "time_dir": 1.0, "track_failure_reason": True},
        "numerics": {"dt": DT, "integrator": "rk4", "uv_interp": "nemo_cgrid", "temporal_interp": True, "output_freq": 12},
        "mesh": {"type": "nemo", "nemo_grid": "cgrid", "meshpath": MESH},
        "data": {"ncinput": F + "T.nc", "inicloud": str(relfile), "output_path": str(out / "kelp_traj.nc"),
                 "time_averaging": "instant"},
        "time": {"start_time_idx": 0, "n_steps": N_STEPS, "on_exhausted": "stop"},
    }
    cfgp = out / "kelp_config.yaml"
    cfgp.write_text(yaml.safe_dump(cfg, sort_keys=False))
    c = load_config(str(cfgp))
    t0 = time.time()
    run_tracking(c, verbose=True)
    wall = time.time() - t0
    print("RUN_WALL_S", wall, flush=True)

    with xr.open_dataset(out / "kelp_traj.nc", decode_times=False) as d:
        tt = d["time"].values
        tid = d["trajectory"].values
        st = d["status"].transpose("trajectory", "time").values
        lo = d["lon"].transpose("trajectory", "time").values
        la = d["lat"].transpose("trajectory", "time").values
        zz = d["z"].transpose("trajectory", "time").values
        fr = d["failure_reason"].transpose("trajectory", "time").values
    assert np.array_equal(tid, np.arange(n)), "trajectory ids are not 0..N-1"
    k_status, k_fr = st[:, -1].astype(np.int64), fr[:, -1].astype(np.int64)
    nan_final = ~(np.isfinite(lo[:, -1]) & np.isfinite(la[:, -1]) & np.isfinite(zz[:, -1]))
    # final position: the last record; where it is NaN, the last finite record (reported)
    fin = np.isfinite(lo) & np.isfinite(la) & np.isfinite(zz)
    last = np.where(fin.any(axis=1), fin.shape[1] - 1 - np.argmax(fin[:, ::-1], axis=1), 0)
    ar = np.arange(n)
    klon, klat, kz = lo[ar, last], la[ar, last], zz[ar, last]
    f_status, f_fr = fb["kelp_status"].astype(np.int64), fb["failure_reason"].astype(np.int64)

    res = {"kelp_version": getattr(kelp, "__version__", None), "kelp_dist_version": metadata.version("kelp-tracker"),
           "run_wall_s": wall, "n": int(n), "records": int(tt.size), "time_first_s": float(tt[0]),
           "time_last_s": float(tt[-1]), "time_span_s": float(tt[-1] - tt[0]),
           "n_nan_final_row": int(nan_final.sum()), "n_final_taken_from_earlier_row": int((last != tt.size - 1).sum()),
           "release_sha256": sha(f"{SCR}/release_layout_c_100000.npz"), "fb_final_state_sha256": sha(f"{SCR}/final_state.npz"),
           "mesh_sha256": sha(MESH), "config": cfg}
    try:
        res["kelp_direct_url"] = (metadata.distribution("kelp-tracker").read_text("direct_url.json"))
    except Exception as e:
        res["kelp_direct_url"] = repr(e)

    # 1. codes (identity mapping: kelp ParticleStatus / FailureReason ints = the fork's kelp_status / failure_reason)
    res["kelp_code_pairs"] = pairs(k_status, k_fr)
    res["fb_code_pairs"] = pairs(f_status, f_fr)
    dis = (k_status != f_status) | (k_fr != f_fr)
    res["agree"] = int((~dis).sum())
    res["disagree"] = int(dis.sum())
    res["disagree_first20"] = [{"id": int(i), "kelp": [int(k_status[i]), int(k_fr[i])], "fb": [int(f_status[i]), int(f_fr[i])],
                                "kelp_pos": [float(klon[i]), float(klat[i]), float(kz[i])],
                                "fb_pos": [float(fb["lon"][i]), float(fb["lat"][i]), float(fb["z"][i])]}
                               for i in np.flatnonzero(dis)[:20]]
    res["disagree_pair_table"] = {}
    for i in np.flatnonzero(dis):
        k = f"kelp {k_status[i]}/{k_fr[i]} fb {f_status[i]}/{f_fr[i]}"
        res["disagree_pair_table"][k] = res["disagree_pair_table"].get(k, 0) + 1

    # 2. BC9-style counts from KELP's own mesh / element lookup
    mesh = get_reader("nemo").load_mesh(c.mesh)
    ny, nx = mesh._structured_shape
    n_wet = int((mesh._nemo_cgrid_nlev > 0).sum())
    ji = mesh._nemo_cgrid_elem_ji
    res["mesh"] = {"ny": int(ny), "nx": int(nx), "n_elements": int(mesh.n_elements), "n_wet": n_wet,
                   "n_ring": int(mesh.n_elements - n_wet),
                   "wet_j_min_max": [int(ji[:n_wet, 0].min()), int(ji[:n_wet, 0].max())],
                   "wet_i_min_max": [int(ji[:n_wet, 1].min()), int(ji[:n_wet, 1].max())]}
    res["bc9_kelp_on_kelp"], _, kji = bc9(mesh, k_status, klon, klat, n_wet, ny)
    res["bc9_kelp_lookup_on_fb_state"], _, fji = bc9(mesh, f_status, fb["lon"], fb["lat"], n_wet, ny)
    res["bc9_fb_reported"] = FB_BC9
    # the same lookup on the start positions (sanity: every start must be in a wet element)
    nn0 = find_nearest_nodes(mesh, rel["lon"], rel["lat"])
    e0, _ = find_containing_elements(mesh, rel["lon"], rel["lat"], nn0)
    res["starts_not_in_wet_element"] = int((~((np.asarray(e0) >= 0) & (np.asarray(e0) < n_wet))).sum())

    # 3. h separation of ids ALIVE on both (KELP = a, F-B = b), CR3 formula
    both = (k_status == 1) & (f_status == 1)
    h, v = separation(klon[both], klat[both], kz[both], fb["lon"][both].astype(np.float64),
                      fb["lat"][both].astype(np.float64), fb["z"][both].astype(np.float64))
    res["alive_both"] = int(both.sum())
    res["h_m"], res["v_m"] = stats(h), stats(v)
    res["h_over"] = {t: int((h > t).sum()) for t in (1.0, 10.0, 100.0, 1000.0)}

    (out / "result.json").write_text(json.dumps(res, indent=1))
    np.savez(out / "kelp_final_state.npz", particle_id=ar, lon=klon, lat=klat, z=kz,
             kelp_status=k_status.astype(np.int8), failure_reason=k_fr.astype(np.int8))
    print(json.dumps(res, indent=1))


main()
