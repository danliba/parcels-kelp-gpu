"""P2-T2 fixtures kelp_step/{static,start_hHHH}.npz + PROVENANCE.json (MERGE_SPEC v1.28 F-S, F-P). Oracle env only.

  orchestra/bin/run-oracle python /home/danliba/parcels-gpu/oracle/fixture_kelp_step.py [--out-dir DIR]

Unmodified KELP; helpers in oracle/p2_common.py. Mesh set up as run_tracking set up the p0 golden mesh (exact_nearest,
occupancy grid-hash cell). F-P start states: t = 0 from the golden's release values, t = 24..240 h from the p0 golden
records by value. Payload via KELP's _resolve_time_bracket + _build_vel_payload, step via rk4_step. Self-checks stop
the script (assert). No fork code is imported.
"""
import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import p2_common as C  # noqa: E402

SELF = os.path.abspath(__file__)
COMMON = os.path.join(os.path.dirname(SELF), "p2_common.py")
SEED = 20131001


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=f"{C.G}/p2/kelp_step")
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)
    from kelp.core.mesh import find_containing_elements, find_nearest_nodes

    S = C.setup()
    mesh, ny, nx = S.mesh, S.ny, S.nx
    checks = {}
    assert S.exact_nearest is True and S.rule == "occupancy"
    gold = C.read_golden()
    assert gold["attrs"]["exact_nearest"] == 1 and abs(gold["attrs"]["grid_hash_cell"] - S.grid_hash_cell) < 1e-12
    checks["mesh_setup"] = dict(exact_nearest=S.exact_nearest, grid_hash_cell=S.grid_hash_cell, rule=S.rule,
                                golden_attr_exact_nearest=int(gold["attrs"]["exact_nearest"]),
                                golden_attr_grid_hash_cell=float(gold["attrs"]["grid_hash_cell"]),
                                grid_hash_cell_equals_golden_bitwise=bool(
                                    S.grid_hash_cell == float(gold["attrs"]["grid_hash_cell"])))

    # ------------------------------------------------------------------ F-S
    nlev = np.asarray(mesh._nemo_cgrid_nlev_raster)
    elem_ji = np.asarray(mesh._nemo_cgrid_elem_ji).astype(np.int64)
    cor = np.asarray(mesh._nemo_cgrid_corners)
    n_wet = int((nlev > 0).sum())
    assert (nlev[elem_ji[:n_wet, 0], elem_ji[:n_wet, 1]] > 0).all()
    assert (nlev[elem_ji[n_wet:, 0], elem_ji[n_wet:, 1]] == 0).all()
    corner_lon = np.asarray(mesh.nodes_lon[cor], np.float64)
    corner_lat = np.asarray(mesh.nodes_lat[cor], np.float64)
    p1 = np.load(C.P1_STATIC)
    assert np.array_equal(elem_ji[:n_wet], p1["elem_ji"]) and int(p1["n_wet"]) == n_wet
    for q in range(4):
        assert np.array_equal(corner_lon[:n_wet, q], p1[f"F{q}_lon"]) and np.array_equal(corner_lat[:n_wet, q], p1[f"F{q}_lat"])
    checks["wet_rows_equal_p1_static"] = dict(n_wet=n_wet, n_elements=int(elem_ji.shape[0]), n_ring=int(elem_ji.shape[0] - n_wet),
                                              elem_ji="equal", corners_F0_F3="equal bitwise", p1=C.P1_STATIC)
    # corner order SW, SE, NE, NW
    assert (corner_lon[:, 0] < corner_lon[:, 1]).all() and (corner_lat[:, 0] < corner_lat[:, 3]).all()

    r = C.r007()
    glamf, gphif = r.pop("glamf"), r.pop("gphif")
    checks["r007_rule"] = dict(r, glamf_col256_constant=True)
    rng = np.random.default_rng(SEED)
    # --- F nodes (bitwise): 400 at wet-adjacent nodes, 160 anywhere, plus the lower node of the R-007 edge
    has_elem = np.zeros((ny, nx), bool)
    has_elem[elem_ji[:, 0], elem_ji[:, 1]] = True
    wetT = nlev > 0
    adj = np.zeros((ny, nx), bool)  # F(j, i) touches T(j, i), T(j, i+1), T(j+1, i), T(j+1, i+1)
    adj[:-1, :-1] = wetT[:-1, :-1] | wetT[:-1, 1:] | wetT[1:, :-1] | wetT[1:, 1:]
    aj, ai = np.nonzero(adj)
    sel = rng.choice(aj.size, 400, replace=False)
    fn = list(zip(aj[sel].tolist(), ai[sel].tolist()))
    fn += [(int(rng.integers(0, ny)), int(rng.integers(0, nx))) for _ in range(160)]
    j_star = r["j_star"]
    fn.append((j_star - 1, C.R007_COL))  # lower node of the R-007 edge
    lon_nodes = np.array([glamf[j, i] for j, i in fn])
    lat_nodes = np.array([gphif[j, i] for j, i in fn])
    # --- midpoints of shared element edges (both elements exist): vertical edge F(j-1, i)-F(j, i) between T(j, i), T(j, i+1);
    #     horizontal edge F(j, i-1)-F(j, i) between T(j, i), T(j+1, i)
    both = []
    for (jj_, ii_) in rng.permutation(elem_ji[:n_wet])[:6000]:
        jj_, ii_ = int(jj_), int(ii_)
        if ii_ + 1 < nx and has_elem[jj_, ii_ + 1]:
            both.append(("v", jj_, ii_))
        if jj_ + 1 < ny and has_elem[jj_ + 1, ii_]:
            both.append(("h", jj_, ii_))
    both = [both[k] for k in rng.permutation(len(both))[:640]]
    mlon, mlat = [], []
    for kind, j, i in both:
        if kind == "v":
            mlon.append(float(glamf[j, i]))  # bitwise node value (column constant)
            mlat.append((float(gphif[j - 1, i]) + float(gphif[j, i])) / 2.0)
        else:
            mlon.append((float(glamf[j, i - 1]) + float(glamf[j, i])) / 2.0)
            mlat.append(float(gphif[j, i]))  # bitwise node value (row constant)
    # --- random interior points of random wet elements
    ie = rng.integers(0, n_wet, 640)
    uu, vv = rng.uniform(0.05, 0.95, 640), rng.uniform(0.05, 0.95, 640)
    cl, ca = corner_lon[ie], corner_lat[ie]
    ilon = (1 - vv) * ((1 - uu) * cl[:, 0] + uu * cl[:, 1]) + vv * ((1 - uu) * cl[:, 3] + uu * cl[:, 2])
    ilat = (1 - vv) * ((1 - uu) * ca[:, 0] + uu * ca[:, 1]) + vv * ((1 - uu) * ca[:, 3] + uu * ca[:, 2])
    # --- points within 0.1 cell outside the outermost elements (ring)
    olon, olat = [], []
    edges = []
    for (j, i) in elem_ji:
        j, i = int(j), int(i)
        if j - 1 < 0 or not has_elem[j - 1, i]:
            edges.append(("S", j, i))
        if j + 1 >= ny or not has_elem[j + 1, i]:
            edges.append(("N", j, i))
        if i - 1 < 0 or not has_elem[j, i - 1]:
            edges.append(("W", j, i))
        if i + 1 >= nx or not has_elem[j, i + 1]:
            edges.append(("E", j, i))
    for k in rng.permutation(len(edges))[:240]:
        side, j, i = edges[k]
        s, f = rng.uniform(0.01, 0.1), rng.uniform(0.1, 0.9)
        w_, h_ = glamf[j, i] - glamf[j, i - 1], gphif[j, i] - gphif[j - 1, i]  # cell width / height (deg)
        if side == "S":
            olon.append(glamf[j - 1, i - 1] + f * w_); olat.append(gphif[j - 1, i] - s * h_)
        elif side == "N":
            olon.append(glamf[j, i - 1] + f * w_); olat.append(gphif[j, i] + s * h_)
        elif side == "W":
            olon.append(glamf[j, i - 1] - s * w_); olat.append(gphif[j - 1, i] + f * h_)
        else:
            olon.append(glamf[j, i] + s * w_); olat.append(gphif[j - 1, i] + f * h_)
    # --- the R-007 edge point
    plon = np.concatenate([lon_nodes, mlon, ilon, olon, [r["x"]]]).astype(np.float64)
    plat = np.concatenate([lat_nodes, mlat, ilat, olat, [r["y"]]]).astype(np.float64)
    grp = np.concatenate([np.full(len(lon_nodes), 0), np.full(len(mlon), 1), np.full(len(ilon), 2),
                          np.full(len(olon), 3), [4]])
    nn = find_nearest_nodes(mesh, plon, plat)
    pe, in_dom = find_containing_elements(mesh, plon, plat, nn)
    pe = np.where(in_dom, pe, -1).astype(np.int64)
    Q = plon.size
    assert Q >= 2000 and (grp == 0).sum() >= 500 and (grp == 1).sum() >= 500 and (grp == 2).sum() >= 500 and (grp == 3).sum() >= 200
    # bitwise node values for the F-node probes
    chk_nodes = all(lon_nodes[k] == glamf[j, i] and lat_nodes[k] == gphif[j, i] for k, (j, i) in enumerate(fn))
    assert chk_nodes
    assert (pe[grp == 2] >= 0).all(), "interior probes must lie in an element"
    k_r007 = Q - 1
    k_low = len(fn) - 1
    assert plon[k_low] == r["x"] and plat[k_low] == r["node_lat"]
    checks["probes"] = dict(Q=int(Q), n_F_nodes=int((grp == 0).sum()), n_edge_midpoints=int((grp == 1).sum()),
                            n_interior=int((grp == 2).sum()), n_outside_ring=int((grp == 3).sum()),
                            n_with_element=int((pe >= 0).sum()), outside_ring_with_element=int((pe[grp == 3] >= 0).sum()),
                            r007_probe_index=int(k_r007), r007_probe_elem=int(pe[k_r007]),
                            r007_lower_node_probe_index=int(k_low), r007_lower_node_probe_elem=int(pe[k_low]),
                            r007_elem_ji=elem_ji[pe[k_r007]].tolist() if pe[k_r007] >= 0 else None,
                            F_node_bitwise_equal_glamf_gphif=chk_nodes)
    info = dict(kelp_version=S.kelp.__version__, kelp_commit=C.KELP_COMMIT,
                attributes_read=["mesh._nemo_cgrid_elem_ji", "mesh._nemo_cgrid_corners", "mesh.nodes_lon", "mesh.nodes_lat",
                                 "mesh._nemo_cgrid_nlev_raster", "mesh._structured_shape", "mesh.metadata['exact_nearest']",
                                 "mesh._gh_cell_size"],
                mesh_options=dict(nemo_grid="cgrid", nemo_partial_cells="shrunk"),
                mesh_setup=dict(exact_nearest=S.exact_nearest, grid_hash_cell=S.grid_hash_cell, grid_hash_cell_rule=S.rule,
                                calls="set_exact_nearest(mesh, True); apply_grid_hash_cell_rule(mesh, 'occupancy') (tracking.py:3056-3077)"),
                r007_edge_point=dict(x=r["x"], y=r["y"], j_star=j_star, node_lat=r["node_lat"], upper_node_lat=r["upper_node_lat"],
                                     rule="v1.12 'R-007 edge point'", probe_index=int(k_r007), lower_node_probe_index=int(k_low)),
                probe_groups="0 F nodes, 1 shared-edge midpoints, 2 random interior, 3 outside ring, 4 R-007 edge point (probe_group not stored; "
                             "index ranges: F nodes [0, %d), midpoints [%d, %d), interior [%d, %d), outside [%d, %d), R-007 %d)"
                             % (len(fn), len(fn), len(fn) + len(mlon), len(fn) + len(mlon), len(fn) + len(mlon) + len(ilon),
                                len(fn) + len(mlon) + len(ilon), Q - 1, Q - 1),
                rng=f"numpy default_rng({SEED})", corner_order="SW, SE, NE, NW (KELP corners F(j-1,i-1), F(j-1,i), F(j,i), F(j,i-1))")
    np.savez(f"{a.out_dir}/static.npz", elem_ji=elem_ji, n_wet=np.int64(n_wet), corner_lon=corner_lon, corner_lat=corner_lat,
             probe_lon=plon, probe_lat=plat, probe_elem=pe, info=json.dumps(info))

    # ------------------------------------------------------------------ F-P
    P = gold["lon"].shape[0]
    tg = gold["t"]
    rel = np.loadtxt(C.GOLD_RELEASE, comments="#")
    assert np.array_equal(rel[:, 0], gold["release_lon"]) and np.array_equal(rel[:, 1], gold["release_lat"]) and \
        np.array_equal(rel[:, 2], gold["release_z"]), "release_set.txt != golden release_*"
    cache = C.new_cache(S)
    files = {}
    wet0_counts = {}

    def start_state(hours):
        t = 3600.0 * hours
        if hours == 0:
            return t, gold["release_lon"].copy(), gold["release_lat"].copy(), gold["release_z"].copy(), \
                np.full(P, 1, np.int32), np.zeros(P, np.int8), -1
        k = np.flatnonzero(tg == t)
        assert k.size == 1, (hours, t)
        k = int(k[0])
        return t, gold["lon"][:, k].copy(), gold["lat"][:, k].copy(), gold["z"][:, k].copy(), \
            gold["status"][:, k].astype(np.int32), gold["failure_reason"][:, k].astype(np.int8), k

    for hours in range(0, 241, 24):
        t, lon, lat, z, st_, fr_, krec = start_state(hours)
        state = C.make_state(lon, lat, z, st_, fr_)
        vel, vnext, dtn, rec = C.payload(S, cache, t)
        out = C.step(S, state, vel, vnext, dtn)
        nn0 = find_nearest_nodes(mesh, lon, lat)
        e0, ind0 = find_containing_elements(mesh, lon, lat, nn0)
        e0 = np.where(ind0, e0, -1).astype(np.int64)
        assert np.isfinite(out.lon).all() and np.isfinite(out.lat).all() and np.isfinite(out.z).all(), f"NaN out h{hours}"
        assert out.lon.dtype == np.float64
        if hours == 240:
            assert rec["idx_a"] == rec["idx_b"] == 10 and rec["idx_vel"] == 10 and rec["idx_vel_next"] == -1 \
                and rec["dt_to_next"] == 0.0, rec
        elif hours == 0:
            assert rec["idx_vel"] == 0 and rec["idx_vel_next"] == 1 and rec["dt_to_next"] == 86400.0 and not rec["lerp"]
        else:
            assert not rec["lerp"] and rec["idx_vel"] == hours // 24 and rec["idx_vel_next"] == hours // 24 + 1
        info_p = dict(hours=hours, golden_record_index=krec, payload=rec, kelp_version=S.kelp.__version__,
                      mesh_setup=info["mesh_setup"], reader_dtype="float64 (default Fdrift3D reader, as run_tracking)",
                      step_call="kelp.numerics.integrators.rk4_step(state, vel, mesh, 1200.0, 1.0, uv_interp='nemo_cgrid', "
                                "vel_next=..., dt_to_next=...); start nearest_node = -1",
                      start_state_source=("golden release_lon/lat/z (ALIVE, NONE)" if hours == 0 else
                                          "p0 golden kelp_traj.nc record with time == t by value; status, failure_reason as stored"),
                      n_alive=int((st_ == 1).sum()), n_outside=int((st_ == 3).sum()),
                      out_status_counts={int(k): int(v) for k, v in zip(*np.unique(out.status, return_counts=True))},
                      out_failure_reason_counts={int(k): int(v) for k, v in zip(*np.unique(out.failure_reason, return_counts=True))})
        fn_ = f"{a.out_dir}/start_h{hours:03d}.npz"
        np.savez(fn_, t=np.float64(t), step_i=np.int64(round(t / 1200.0)), lon=lon, lat=lat, z=z, status=st_.astype(np.int32),
                 failure_reason=fr_.astype(np.int8), elem0=e0, idx_vel=np.int64(rec["idx_vel"]),
                 idx_vel_next=np.int64(rec["idx_vel_next"]), dt_to_next=np.float64(rec["dt_to_next"]), dt=np.float64(1200.0),
                 time_dir=np.float64(1.0), out_lon=np.asarray(out.lon, np.float64), out_lat=np.asarray(out.lat, np.float64),
                 out_z=np.asarray(out.z, np.float64), out_status=np.asarray(out.status, np.int32),
                 out_failure_reason=np.asarray(out.failure_reason, np.int8), out_u=np.asarray(out.u, np.float64),
                 out_v=np.asarray(out.v, np.float64), out_w=np.asarray(out.w, np.float64), info=json.dumps(info_p))
        wet0_counts[hours] = info_p["out_status_counts"]
    checks["F-P_start_states_equal_golden_by_value"] = "t=0 release values; t=24..240 h golden record with time == t (bitwise lon/lat/z by construction of the read; verified below on reload)"
    # (1) start states equal golden records bit for bit (reload)
    for hours in range(0, 241, 24):
        z_ = np.load(f"{a.out_dir}/start_h{hours:03d}.npz")
        if hours == 0:
            assert np.array_equal(z_["lon"], gold["release_lon"]) and np.array_equal(z_["lat"], gold["release_lat"]) \
                and np.array_equal(z_["z"], gold["release_z"])
        else:
            k = int(np.flatnonzero(tg == 3600.0 * hours)[0])
            for nm in ("lon", "lat", "z"):
                assert np.array_equal(z_[nm].view(np.uint64), gold[nm][:, k].view(np.uint64)), (hours, nm)
            assert np.array_equal(z_["status"], gold["status"][:, k]) and np.array_equal(z_["failure_reason"], gold["failure_reason"][:, k])
    checks["check1_start_states_bitwise"] = "pass (11 files, lon/lat/z bit for bit, status and failure_reason equal)"
    # (2) 12 consecutive fixture-style steps from t = 0 reproduce the golden record at t = 14400 s
    k12 = int(np.flatnonzero(tg == 14400.0)[0])
    cache2 = C.new_cache(S)
    res = {}
    for variant in ("carry_state", "reset_nearest_node_each_step"):
        state = C.make_state(gold["release_lon"], gold["release_lat"], gold["release_z"])
        for n in range(12):
            vel, vnext, dtn, rec = C.payload(S, cache2, n * 1200.0)
            assert rec["idx_vel"] == 0 and rec["idx_vel_next"] == 1
            if variant != "carry_state":
                state = state.replace(nearest_node=np.full(P, -1, np.int32))
            state = C.step(S, state, vel, vnext, dtn)
        ok = {}
        for nm, g_ in (("lon", gold["lon"][:, k12]), ("lat", gold["lat"][:, k12]), ("z", gold["z"][:, k12])):
            ok[nm] = bool(np.array_equal(np.asarray(getattr(state, nm), np.float64).view(np.uint64), g_.view(np.uint64)))
        ok["status"] = bool(np.array_equal(state.status, gold["status"][:, k12]))
        ok["failure_reason"] = bool(np.array_equal(state.failure_reason, gold["failure_reason"][:, k12]))
        res[variant] = ok
        assert all(ok.values()), (variant, ok)
    checks["check2_12_steps_equal_golden_t14400_bitwise"] = dict(res, golden_record_index=k12, n_particles=P)
    # (3) no NaN in out_lon / out_lat / out_z
    for hours in range(0, 241, 24):
        z_ = np.load(f"{a.out_dir}/start_h{hours:03d}.npz")
        assert np.isfinite(z_["out_lon"]).all() and np.isfinite(z_["out_lat"]).all() and np.isfinite(z_["out_z"]).all()
    checks["check3_no_nan_out_lon_lat_z"] = "pass (11 files)"
    # (4) dtypes and shapes
    z_ = np.load(f"{a.out_dir}/start_h024.npz")
    exp = dict(t="f8", step_i="i8", lon="f8", lat="f8", z="f8", status="i4", failure_reason="i1", elem0="i8", idx_vel="i8",
               idx_vel_next="i8", dt_to_next="f8", dt="f8", time_dir="f8", out_lon="f8", out_lat="f8", out_z="f8",
               out_status="i4", out_failure_reason="i1", out_u="f8", out_v="f8", out_w="f8")
    for k_, d_ in exp.items():
        assert z_[k_].dtype == np.dtype(d_), (k_, z_[k_].dtype)
        assert z_[k_].shape == ((P,) if k_ not in ("t", "step_i", "idx_vel", "idx_vel_next", "dt_to_next", "dt", "time_dir") else ()), k_
    zs = np.load(f"{a.out_dir}/static.npz")
    assert zs["elem_ji"].dtype == np.int64 and zs["elem_ji"].shape[1] == 2 and zs["corner_lon"].shape == (zs["elem_ji"].shape[0], 4)
    assert zs["probe_elem"].dtype == np.int64 and zs["probe_lon"].shape == (Q,) and zs["n_wet"].dtype == np.int64
    checks["check4_dtypes_shapes"] = "pass"

    for f in sorted(os.listdir(a.out_dir)):
        if f.endswith(".npz"):
            files[f] = dict(bytes=os.path.getsize(f"{a.out_dir}/{f}"), sha256=C.sha(f"{a.out_dir}/{f}"))
    cmd = "/home/danliba/parcels-gpu/orchestra/bin/run-oracle python /home/danliba/parcels-gpu/oracle/fixture_kelp_step.py"
    inputs = C.input_list([C.GOLD_NC, C.GOLD_CFG, C.GOLD_RELEASE, C.P1_STATIC])
    C.provenance(a.out_dir, "P2-T2 kelp_step (F-S, F-P)", SELF, [COMMON], inputs, cmd, checks, files,
                 dict(info=info, functions_called=[
                     "kelp.core.config.load_config", "kelp.readers.get_reader(...).load_mesh", "kelp.core.mesh.set_exact_nearest",
                     "kelp.core.mesh.apply_grid_hash_cell_rule", "kelp.readers._open_run_dataset", "kelp.readers._prepare_dataset",
                     "kelp.readers.extract_time_info", "kelp.tracking._VelCache", "kelp.tracking._resolve_time_bracket",
                     "kelp.tracking._build_vel_payload", "kelp.numerics.integrators.rk4_step", "kelp.core.mesh.find_nearest_nodes",
                     "kelp.core.mesh.find_containing_elements"],
                      reader_options="default float64 reader (velocity_float32 False), Fdrift3D, nemo_partial_cells shrunk",
                      seed=SEED))
    print(json.dumps(checks, indent=1, default=str))
    print("written", a.out_dir)


if __name__ == "__main__":
    main()
