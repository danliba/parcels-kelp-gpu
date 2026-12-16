"""G2.1 trajectory_main and trajectory_edge (tolerances.yaml P2.G2.1 trajectory_main, trajectory_edge; MERGE_SPEC v1.16 T6,
v1.24 K5, K7).

The run goes through the Parcels front end: ParticleSet(fieldset, x, y, z from the release set, default Particle class) and
ParticleSet.execute(AdvectionRK4_3D_KELP, dt = 1200 s) in 60 segments of 14400 s, run config {mesh_path, w_source =
continuity, w_surface = residual, parity = true} (TOML file named by PARCELS_KELP_CONFIG, written by the parity helper; class KX,
OPEN-125 (b), v1.81 TF20: a KELP multi-step parity record on uncorrected W, labelled); after each segment the float64 state is read
with kelp_state and matched BY TIME VALUE with the KELP golden ~/data/golden/p0/kelp/w10_10k (KELP has no t = 0 record;
the fork's t = 0 is covered by test_g21_soa (5), the first step of the run is covered by per_step).

trajectory_main (9000 main particles at 300 m): median, p95, max of h and v gated against {h: 0.01 / 0.1 / 1.0 m,
v: 0.001 / 0.01 / 0.1 m} at t = 86400 s (day 1) and t = 864000 s (day 10), codes identical at every one of the 60 matched
times, all 60 times reported. trajectory_edge (edge_surface 500 at 10 m, edge_bottom 500 at 10 m above the floor): codes
identical at every matched time (gated); median, p95, max of h and v reported per set and time, not gated.

This is the long test of the suite (10 000 particles, 720 steps); the run is made once and shared by the tests below.
"""
import functools

import numpy as np
import pytest

import p0lib
import p2lib
import parcels.kelp.run.interfaces as ri

N_SEG = 60
THRESHOLDS = {"h": {"median": 0.01, "p95": 0.1, "max": 1.0}, "v": {"median": 0.001, "p95": 0.01, "max": 0.1}}
GATED = {1: 86400.0, 10: 864000.0}              # day -> time value, s


@functools.cache
def golden():
    """KELP golden by particle index = particle_id: times (60,), lon, lat, z (10000, 60), status, failure_reason."""
    p2lib.need(p2lib.GOLDEN_TRAJ, what="p0 KELP golden kelp_traj.nc")
    with p0lib.nc(p2lib.GOLDEN_TRAJ) as d:
        order = np.argsort(np.asarray(d["trajectory"][...]))
        out = {"time": np.asarray(d["time"][...])}
        for v in ("lon", "lat", "z", "status", "failure_reason"):
            out[v] = np.asarray(d[v][...])[order]
    return out


@functools.cache
def fork_run():
    """The 60-segment run -> {time_s: dict(lon, lat, z, kelp_status, failure_reason, particle_id)} in particle_id order."""
    import tempfile
    from pathlib import Path
    rel = p2lib.release_set()
    pset = p2lib.make_pset(p2lib.shared_fieldset(), rel[:, 0], rel[:, 1], rel[:, 2])
    states = {}
    with tempfile.TemporaryDirectory() as tmp:
        cfg = p2lib.parity_config(Path(tmp))
        with p2lib.kelp_env(config=cfg):
            for seg in range(1, N_SEG + 1):
                pset.execute([ri.AdvectionRK4_3D_KELP], dt=p2lib.DT, runtime=p2lib.SEGMENT_S, verbose_progress=False)
                soa = ri.kelp_state(pset)
                order = np.argsort(soa.particle_id)
                states[seg * p2lib.SEGMENT_S] = {
                    "lon": soa.lon[order].copy(), "lat": soa.lat[order].copy(), "z": soa.z[order].copy(),
                    "kelp_status": soa.kelp_status[order].copy(), "failure_reason": soa.failure_reason[order].copy(),
                    "particle_id": soa.particle_id[order].copy()}
    return states


def _match(t):
    """(fork state at time value t, golden record index), matched by value (T6): an unmatched time is a failure."""
    g, f = golden(), fork_run()
    idx = np.nonzero(g["time"] == t)[0]
    assert len(idx) == 1, f"no KELP record at t = {t} s"
    assert t in f, f"no fork state at t = {t} s"
    assert np.array_equal(f[t]["particle_id"], np.arange(p2lib.N_PART))
    return f[t], int(idx[0])


def _separation(t):
    f, k = _match(t)
    g = golden()
    return p2lib.separation(f["lon"], f["lat"], f["z"], g["lon"][:, k], g["lat"][:, k], g["z"][:, k])


def _codes_equal(t):
    f, k = _match(t)
    g = golden()
    return (f["kelp_status"] == g["status"][:, k]) & (f["failure_reason"] == g["failure_reason"][:, k])


def test_matched_times_are_the_golden_output_times():
    """The fork's segment end times equal the 60 KELP output times by value (T6): no unmatched time."""
    g, f = golden(), fork_run()
    assert sorted(f) == [float(t) for t in g["time"]]


@pytest.mark.parametrize("day", sorted(GATED), ids=[f"day{d}" for d in sorted(GATED)])
def test_trajectory_main_separation_at_day_1_and_day_10(day, record_property):
    t = GATED[day]
    h, v = _separation(t)
    m = p2lib.subset_masks()["main"]
    fails = []
    for q, name, arr in (("h", "horizontal_m", h[m]), ("v", "vertical_m", v[m])):
        s = p0lib.stats(arr)
        for stat in ("median", "p95", "max"):
            record_property(f"main.day{day}.{q}.{stat}", s[stat])
            if s[stat] > THRESHOLDS[q][stat]:
                fails.append(f"{q} {stat} {s[stat]:.4g} m > {THRESHOLDS[q][stat]} m")
    record_property(f"main.day{day}.n", int(m.sum()))
    assert not fails, f"main set at t = {t:.0f} s: " + "; ".join(fails)


def test_trajectory_main_all_matched_times_reported(record_property):
    """All 60 matched times: median / p95 / max of h and v of the main set reported, no NaN in the ALIVE positions."""
    m = p2lib.subset_masks()["main"]
    f = fork_run()
    for seg in range(1, N_SEG + 1):
        t = seg * p2lib.SEGMENT_S
        h, v = _separation(t)
        for q, arr in (("h", h[m]), ("v", v[m])):
            s = p0lib.stats(arr)
            record_property(f"main.t{int(t)}.{q}", {k: s[k] for k in ("median", "p95", "max")})
        alive = f[t]["kelp_status"] == 1
        assert np.isfinite(f[t]["lon"][alive]).all() and np.isfinite(f[t]["lat"][alive]).all() \
            and np.isfinite(f[t]["z"][alive]).all(), f"non-finite ALIVE position at t = {t:.0f} s"


@pytest.mark.parametrize("subset", ["main", "edge_surface", "edge_bottom"])
def test_codes_identical_at_every_matched_time(subset, record_property):
    """kelp_status and failure_reason identical to KELP's at every one of the 60 matched times, for the main set and
    (OPEN-15 (a), D-042) both edge sets."""
    m = p2lib.subset_masks()[subset]
    bad = {}
    for seg in range(1, N_SEG + 1):
        t = seg * p2lib.SEGMENT_S
        n = int((~_codes_equal(t)[m]).sum())
        if n:
            bad[int(t)] = n
    record_property(f"{subset}.n_times_with_code_mismatch", len(bad))
    assert not bad, f"{subset}: code mismatches (time -> count): {dict(list(bad.items())[:5])}"


@pytest.mark.parametrize("subset", ["edge_surface", "edge_bottom"])
def test_trajectory_edge_separation_reported_not_gated(subset, record_property):
    """Median, p95, max of h and v of the edge sets at every matched time, day 1 and day 10 highlighted: recorded only."""
    m = p2lib.subset_masks()[subset]
    for seg in range(1, N_SEG + 1):
        t = seg * p2lib.SEGMENT_S
        h, v = _separation(t)
        for q, arr in (("h", h[m]), ("v", v[m])):
            s = p0lib.stats(arr)
            record_property(f"{subset}.t{int(t)}.{q}", {k: s[k] for k in ("median", "p95", "max")})
    for day, t in GATED.items():
        h, v = _separation(t)
        record_property(f"{subset}.day{day}.h_max", float(h[m].max()))
        record_property(f"{subset}.day{day}.v_max", float(v[m].max()))
