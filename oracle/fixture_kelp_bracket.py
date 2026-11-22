"""P2-T2 fixture kelp_bracket/bracket.npz + PROVENANCE.json (MERGE_SPEC v1.28 F-B). Oracle env only.

  orchestra/bin/run-oracle python /home/danliba/parcels-gpu/oracle/fixture_kelp_bracket.py [--out-dir DIR]

KELP's _resolve_time_bracket and _build_vel_payload (unmodified) for >= 1000 queries. The payload of the bulk queries is
built with KELP's own _VelCache and _build_vel_payload over a reader shim that returns tiny VelocityField placeholders
(only the indices, dt_to_next and the object identity matter here; no velocities are read). The spot check against the
run-loop path (real records, real _VelCache, 20 times) and against the F-P files proves the payload equals what the
step fixtures used. No fork code is imported.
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
SEED = 20131002


class _Shim:
    """Reader stand-in: read_velocities returns a tiny placeholder VelocityField (identity is what is tracked)."""

    def read_velocities(self, ds, idx, mesh, mode, **kw):
        from kelp.core.io import VelocityField
        return VelocityField(u=np.zeros(1), v=np.zeros(1), eta=np.zeros(1), t=float(idx))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=f"{C.G}/p2/kelp_bracket")
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)
    import kelp.tracking as kt

    S = C.setup()
    ft_w10 = np.arange(11, dtype=np.float64) * 86400.0
    assert np.array_equal(S.file_times, ft_w10)
    ft_one = np.array([0.0])
    rng = np.random.default_rng(SEED)
    T_END = 864000.0
    snaps = ft_w10
    q = []  # (t, direction, mode, times)

    def add(t, times, modes=("stop", "cycle"), dirs=(1, -1)):
        for m in modes:
            for d in dirs:
                q.append((float(t), d, m, times))

    for t in snaps:
        add(t, "w10")
    for t in rng.uniform(0.0, T_END, 400):
        add(t, "w10")
    add(T_END, "w10", modes=("stop",))
    for t in rng.uniform(T_END, T_END + 3 * 86400.0, 40):
        add(t, "w10")
    add(T_END + 3 * 86400.0, "w10")
    for t in rng.uniform(-3 * 86400.0, 0.0, 40):
        add(t, "w10")
    add(-1e-3, "w10")
    for t in snaps:
        for eps in (-1e-5, -1e-7, 1e-7, 1e-5):
            add(t + eps, "w10")
    for t in (0.0, 1200.0, 86400.0, -1200.0, 1e-7, -1e-7, 1e-5, 12345.678, 3 * 86400.0):
        add(t, "one", modes=("cycle",))
    Qn = len(q)
    assert Qn >= 1000, Qn

    cache = C.new_cache(S)  # only for the class settings; replaced per query below
    shim = _Shim()
    res = dict(t=[], direction=[], mode=[], times=[], none=[], idx_a=[], idx_b=[], t_a=[], t_b=[], t_wrapped=[],
               idx_vel=[], idx_vel_next=[], dt_to_next=[])
    n_alpha1_backward = 0
    for (t, d, m, tm) in q:
        ft = ft_w10 if tm == "w10" else ft_one
        n = ft.size
        br = kt._resolve_time_bracket(t, ft, n, m, direction=d)
        res["t"].append(t); res["direction"].append(d); res["mode"].append(m); res["times"].append(tm)
        if br is None:
            assert m == "stop"
            res["none"].append(True)
            for k in ("idx_a", "idx_b", "idx_vel", "idx_vel_next"):
                res[k].append(-1)
            for k in ("t_a", "t_b", "t_wrapped"):
                res[k].append(np.nan)
            res["dt_to_next"].append(0.0)
            continue
        vc = kt._VelCache(velocity_float32=False, prefetch_size=1, direction=d, n_time=n, cycle=(m == "cycle"), shared=None)
        vel, vnext, dtn, fidx = kt._build_vel_payload(br, vc, shim, None, None, None, diffusion=None, sample_vars=None,
                                                      direction=d, keep_extra=None)
        inext = -1
        if vnext is not None:
            hits = [k for k, v in vc._cache.items() if v is vnext]
            assert len(hits) == 1
            inext = int(hits[0])
        res["none"].append(False)
        res["idx_a"].append(int(br[0])); res["idx_b"].append(int(br[1]))
        res["t_a"].append(float(br[2])); res["t_b"].append(float(br[3])); res["t_wrapped"].append(float(br[4]))
        res["idx_vel"].append(int(fidx)); res["idx_vel_next"].append(inext)
        res["dt_to_next"].append(0.0 if dtn is None else float(dtn))
        if d < 0 and br[0] != br[1] and not type(vel).__name__ == "LazyLerpField":
            n_alpha1_backward += 1
    arr = dict(
        file_times_w10=ft_w10, file_times_one=ft_one,
        t=np.array(res["t"], np.float64), direction=np.array(res["direction"], np.int8),
        mode=np.array(res["mode"], "U5"), times=np.array(res["times"], "U3"), none=np.array(res["none"], bool),
        idx_a=np.array(res["idx_a"], np.int64), idx_b=np.array(res["idx_b"], np.int64),
        t_a=np.array(res["t_a"], np.float64), t_b=np.array(res["t_b"], np.float64),
        t_wrapped=np.array(res["t_wrapped"], np.float64), idx_vel=np.array(res["idx_vel"], np.int64),
        idx_vel_next=np.array(res["idx_vel_next"], np.int64), dt_to_next=np.array(res["dt_to_next"], np.float64))
    np.savez(f"{a.out_dir}/bracket.npz", **arr)

    # ---- self-checks
    checks = {}
    z = np.load(f"{a.out_dir}/bracket.npz")
    Q = z["t"].size
    exp = dict(file_times_w10="f8", file_times_one="f8", t="f8", direction="i1", mode="U5", times="U3", none="?", idx_a="i8",
               idx_b="i8", t_a="f8", t_b="f8", t_wrapped="f8", idx_vel="i8", idx_vel_next="i8", dt_to_next="f8")
    for k, d_ in exp.items():
        assert z[k].dtype == np.dtype(d_), (k, z[k].dtype)
    assert np.array_equal(z["file_times_w10"], np.arange(11) * 86400.0) and z["file_times_one"].tolist() == [0.0]
    checks["Q"] = int(Q)
    checks["counts"] = dict(w10=int((z["times"] == "w10").sum()), one=int((z["times"] == "one").sum()),
                            none=int(z["none"].sum()), cycle=int((z["mode"] == "cycle").sum()),
                            collapsed_idx_a_eq_idx_b=int(((z["idx_a"] == z["idx_b"]) & ~z["none"]).sum()),
                            idx_vel_next_minus1=int(((z["idx_vel_next"] == -1) & ~z["none"]).sum()))
    # payload semantics (v1.16): idx_vel = idx_a; idx_vel_next = idx_b forward / idx_a backward; -1 when collapsed
    ok = ~z["none"]
    assert (z["idx_vel"][ok] == z["idx_a"][ok]).all()
    col = ok & (z["idx_a"] == z["idx_b"])
    nonc = ok & ~col
    assert (z["idx_vel_next"][col] == -1).all() and (z["dt_to_next"][col] == 0.0).all()
    fw = nonc & (z["direction"] == 1)
    bw = nonc & (z["direction"] == -1)
    # backward-defensive degrade (dt_to_prev <= 1e-6): idx_vel_next -1; others idx_a
    assert (z["idx_vel_next"][fw] == z["idx_b"][fw]).all()
    assert (np.isin(z["idx_vel_next"][bw], [-1]) | (z["idx_vel_next"][bw] == z["idx_a"][bw])).all()
    assert np.allclose(z["dt_to_next"][fw], (z["t_b"] - z["t_wrapped"])[fw], rtol=0, atol=0)
    bwn = bw & (z["idx_vel_next"] >= 0)
    assert np.array_equal(z["dt_to_next"][bwn], (z["t_wrapped"] - z["t_a"])[bwn])
    checks["payload_semantics"] = dict(idx_vel_eq_idx_a="all", forward_next_eq_idx_b="all", backward_next_eq_idx_a="all except the "
                                       "defensive degrade (idx_vel_next -1)", backward_degraded_count=int((bw & (z["idx_vel_next"] == -1)).sum()),
                                       dt_forward="t_b - t_wrapped, bitwise", dt_backward="t_wrapped - t_a, bitwise")
    # coverage
    snapq = np.isin(z["t"], ft_w10) & (z["times"] == "w10")
    for m in ("stop", "cycle"):
        for d in (1, -1):
            assert (snapq & (z["mode"] == m) & (z["direction"] == d)).sum() >= 11, (m, d)
    assert ((z["t"] == T_END) & (z["mode"] == "stop") & (z["direction"] == 1)).any() and \
        ((z["t"] == T_END) & (z["mode"] == "stop") & (z["direction"] == -1)).any()
    assert (z["none"] == ((z["mode"] == "stop") & ((z["t"] < -1e-6) | (z["t"] > T_END + 1e-6)))).all(), "none flags != stop-out-of-range"
    assert ((z["t"] > T_END + 1e-6) & (z["mode"] == "cycle") & ~z["none"]).any() and ((z["t"] < 0) & (z["mode"] == "cycle") & ~z["none"]).any()
    one_ = z["times"] == "one"
    assert (z["mode"][one_] == "cycle").all() and (~z["none"][one_]).all() and ((z["times"] == "one") & (z["mode"] != "cycle")).sum() == 0
    off = np.zeros(Q, bool)
    for eps in (1e-7, 1e-5):
        for s in (-1, 1):
            off |= np.isin(z["t"], ft_w10 + s * eps) & (z["times"] == "w10")
    assert off.sum() >= 4 * 11 * 4 - 8
    checks["coverage"] = dict(snapshot_queries_per_mode_direction=11, last_record_stop_both_directions=True,
                              cycle_wraps_after_end_and_before_start=True, one_record_cycle=int((z["times"] == "one").sum()),
                              offset_queries_1em7_1em5=int(off.sum()), none_flags_equal_stop_out_of_range=True)
    checks["tolerance_band_note"] = "KELP's 1e-6 s range / on-snapshot tolerance: +-1e-7 s are treated as on the snapshot, +-1e-5 s as off it"

    # spot check: 20 stop-mode w10 times inside the records, forward and backward, vs the run-loop path with real
    # records (a real _VelCache + the real reader) and the F-P files (idx_vel, idx_vel_next, dt_to_next at t = 24 h * k)
    wmask = (z["times"] == "w10") & (z["mode"] == "stop") & ~z["none"]
    pick = rng.choice(np.flatnonzero(wmask & (z["direction"] == 1)), 20, replace=False)
    pick = pick[np.argsort(z["t"][pick])]
    rc = C.new_cache(S)
    mism = []
    for k in pick:
        _, _, _, rec = C.payload(S, rc, float(z["t"][k]), direction=1, mode="stop")
        got = (z["idx_vel"][k], z["idx_vel_next"][k], z["dt_to_next"][k], z["idx_a"][k], z["idx_b"][k], z["t_a"][k], z["t_b"][k],
               z["t_wrapped"][k])
        want = (rec["idx_vel"], rec["idx_vel_next"], rec["dt_to_next"], rec["idx_a"], rec["idx_b"], rec["t_a"], rec["t_b"], rec["t_wrapped"])
        if got != want:
            mism.append((float(z["t"][k]), got, want))
    assert not mism, mism
    # backward on a few snapshots through the real cache as well
    rcb = C.new_cache(S)
    for k in np.flatnonzero(wmask & (z["direction"] == -1))[:20]:
        _, _, _, rec = C.payload(S, rcb, float(z["t"][k]), direction=-1, mode="stop")
        assert (rec["idx_vel"], rec["idx_vel_next"], rec["dt_to_next"]) == (z["idx_vel"][k], z["idx_vel_next"][k], z["dt_to_next"][k])
    checks["spot_check_real_cache_forward_20_random_times"] = "pass (idx_vel, idx_vel_next, dt_to_next, idx_a, idx_b, t_a, t_b, t_wrapped equal)"
    checks["spot_check_real_cache_backward_20_queries"] = "pass"
    for h in range(0, 241, 24):
        zf = np.load(f"{C.G}/p2/kelp_step/start_h{h:03d}.npz")
        k = np.flatnonzero((z["t"] == 3600.0 * h) & (z["times"] == "w10") & (z["mode"] == "stop") & (z["direction"] == 1))
        assert k.size >= 1
        k = int(k[0])
        assert (int(zf["idx_vel"]), int(zf["idx_vel_next"]), float(zf["dt_to_next"])) == \
            (int(z["idx_vel"][k]), int(z["idx_vel_next"][k]), float(z["dt_to_next"][k])), h
    checks["equals_F-P_payload_at_the_11_start_times"] = "pass (forward, stop)"
    # observation for the report: backward on a snapshot has alpha = 1 (vel is record idx_b in KELP) while idx_vel = idx_a
    bsnap = ok & (z["direction"] == -1) & snapq & (z["idx_a"] != z["idx_b"])
    checks["observation_backward_on_snapshot"] = dict(
        n=int(bsnap.sum()),
        note="backward query on a snapshot: bracket [t_k-1, t_k], alpha = 1, KELP's vel is record idx_b (vel_step = vel_b, "
             "alpha within 1e-12 of 1) while file_idx = idx_a = idx_vel and vel_next = record idx_a; the contract's "
             "idx_vel = idx_a is stored as specified")
    files = {"bracket.npz": dict(bytes=os.path.getsize(f"{a.out_dir}/bracket.npz"), sha256=C.sha(f"{a.out_dir}/bracket.npz"))}
    cmd = "/home/danliba/parcels-gpu/orchestra/bin/run-oracle python /home/danliba/parcels-gpu/oracle/fixture_kelp_bracket.py"
    inputs = C.input_list()
    C.provenance(a.out_dir, "P2-T2 kelp_bracket (F-B)", SELF, [COMMON], inputs, cmd, checks, files,
                 dict(functions_called=["kelp.tracking._resolve_time_bracket", "kelp.tracking._build_vel_payload",
                                        "kelp.tracking._VelCache (shim reader for the bulk queries; real reader for the spot checks)"],
                      seed=SEED,
                      info="payload stored as v1.28 F-B: idx_vel = file_idx = idx_a; idx_vel_next = idx_b forward, idx_a backward, "
                           "-1 for None; dt_to_next as returned, 0.0 for None; none rows: idx -1, times NaN, dt_to_next 0.0"))
    print(json.dumps(checks, indent=1, default=str))
    print("written", a.out_dir)


if __name__ == "__main__":
    main()
