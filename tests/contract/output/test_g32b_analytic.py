"""G3.2b analytic_interior (tolerances.yaml P3.G3.2b analytic_interior; MERGE_SPEC v1.40 SC4, SC5, SC6, as amended 2026-11-28
(P3-T1f, D-078, OPEN-47 option (2): fac in SC5, lon_m, K = 6 layout, float64 stock run); fixture F-A, v1.43).

Fixture ~/data/golden/p3/analytic_sphere (rebuilt by the oracle-keeper, P3-T3d). The whole module SKIPS cleanly while any file of
the fixture is missing; once it is there the PROVENANCE script sha256 rule of v1.43 is checked (the recorded script_sha256 and the
sha256 of every producing script equal the file at the test commit; a changed script FAILS, it never skips).

Runs (default config: continuity + fixw written explicitly, TF33 (F-A's continuity W is 0.0 at every interface, so no value moves); mesh_path = the F-A mesh; the F-A fieldset is built as oracle/golden_parcels.py builds
its own: nemo_to_sgrid with glamf / gphif, U / V / W with fillna(0.0), from_sgrid_conventions):
  - the fork, KELP path, 60 execute segments of 14400 s from t = 0 (dt 1200 s) of the 60 particles of release_set.txt with
    [AdvectionRK4_3D_KELP, DeleteOnError] (oracle/golden_parcels.py's recovery kernel, copied below); `kelp_state` after each
    segment (float64 lon, lat, z) is the gated state; the deletion list is kept;
  - the same, one execute of 10 days with an output file (outputdt 14400 s): the rows give the counts.
Gated: (1) counts: at every write time T the fork's count of (ALIVE 1, NONE 0) == the stock row count == 60, both deletion logs empty,
every id has a row at every write in both files (at T = 0 the fork's pair is (NOT_RELEASED 4, NONE 0) for the 60 ids by v1.39 O3 /
v1.40 SC1; see the report: SC4 (1) says "at every write time"); (2) fork float64 positions vs the closed form of SC5 (closed_form.npz
lon, lat, z; index 0 = the release set): horizontal h max <= 1e-5 m, vertical v max <= 1e-6 m, h and v as P2 defines them, 61 x 60
compared points, all finite (SC6). Reported (G3.2c, record_property, not gated): (a) stock float64 vs lon_m (SC5 with fac = 1);
(b) fork vs stock; (c) KELP (kelp_traj.nc) vs the closed form; each median / p95 / max of h and v over ALL points and the count.
Also: SC5's closed form recomputed here in exactly SC5's evaluation order equals closed_form.npz (lon with fac, lon_m with fac = 1).
"""
import functools
import json
import tempfile
from pathlib import Path

import numpy as np
import pytest

import _out as O
import p2lib
import parcels
import parcels.kelp.run.interfaces as ri
from p0lib import REPO

T_GRID = np.arange(61) * 14400.0
FA_FILES = [O.FA_DIR / n for n in ("PROVENANCE.json", "mesh_mask.nc", "release_set.txt", "closed_form.npz", "stock_traj.parquet",
                                    "stock_deletions.csv", "kelp_traj.nc")] + [
    O.FA_DIR / f"analytic_1d_20131001_20131011_grid_{k}.nc" for k in "TUVW"]
M = 111120.0
RA = 6371229.0
D2R = np.pi / 180.0
U0 = float(np.float32(0.1))


@pytest.fixture(scope="module", autouse=True)
def fixture_present():
    miss = O.missing(*FA_FILES)
    if miss:
        pytest.skip(f"F-A fixture not built yet (oracle-keeper, P3-T3d): missing {miss[0]}" + (f" (+{len(miss) - 1} more)" if len(miss) > 1 else ""))


# ------------------------------------------------------------------------------------------------- fixture content
@functools.cache
def closed():
    with np.load(O.FA_DIR / "closed_form.npz", allow_pickle=False) as z:
        return {k: z[k] for k in z.files}


@functools.cache
def release():
    return np.loadtxt(O.FA_DIR / "release_set.txt", comments="#")


@functools.cache
def stock_rows():
    cols = O.read_pq(O.FA_DIR / "stock_traj.parquet")[2]
    order = np.lexsort((cols["particle_id"], cols["t"]))
    return {k: v[order] for k, v in cols.items()}


def stock_grid(name):
    """(61, 60) array of a stock column in (T, id) order; None if the row count is not 61 x 60."""
    r = stock_rows()
    return r[name].reshape(61, 60) if len(r["t"]) == 61 * 60 else None


def fa_fieldset():
    import xarray as xr
    F = str(O.FA_DIR / "analytic_1d_20131001_20131011_grid_")

    def load(kind, var):
        return xr.open_dataset(F + kind + ".nc")[var].fillna(0.0)

    coords = xr.open_dataset(O.FA_DIR / "mesh_mask.nc")[["glamf", "gphif"]]
    ds = parcels.convert.nemo_to_sgrid(fields={"U": load("U", "vozocrtx"), "V": load("V", "vomecrty"), "W": load("W", "vovecrtz")},
                                       coords=coords)
    return parcels.FieldSet.from_sgrid_conventions(ds)


DELETIONS = []


def DeleteOnError(particles, fieldset):               # noqa: N802 (copy of oracle/golden_parcels.py's recovery kernel)
    err = particles.state >= parcels.StatusCode.Error
    if np.any(err):
        for pid, st in zip(np.asarray(particles.particle_id)[err], np.asarray(particles.state)[err]):
            DELETIONS.append((int(pid), int(st)))
    particles.state = np.where(err, parcels.StatusCode.Delete, particles.state)


@functools.cache
def fork_run():
    DELETIONS.clear()
    rel = release()
    fs = fa_fieldset()
    res = {"states": []}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        cfg = p2lib.write_config(tmp / "fa.toml", mesh_path=O.FA_DIR / "mesh_mask.nc", **p2lib.DEFAULT)
        K = [ri.AdvectionRK4_3D_KELP, DeleteOnError]
        pset = O.pset_of(rel[:, 0], rel[:, 1], rel[:, 2], fieldset=fs)
        for seg in range(60):
            O.execute(pset, K, 14400.0, config=cfg)
            soa = ri.kelp_state(pset)
            order = np.argsort(soa.particle_id)
            res["states"].append({"lon": soa.lon[order].copy(), "lat": soa.lat[order].copy(), "z": soa.z[order].copy(),
                                  "id": soa.particle_id[order].copy()})
        res["deleted_segments"] = list(DELETIONS)
        DELETIONS.clear()
        pset2 = O.pset_of(rel[:, 0], rel[:, 1], rel[:, 2], fieldset=fs)
        out = tmp / "fork_fa.parquet"
        O.execute(pset2, K, 10 * O.DAY, out=out, outputdt=14400.0, config=cfg)
        res["deleted_unbroken"] = list(DELETIONS)
        DELETIONS.clear()
        res["rows"] = O.read_pq(out)[2]
    return res


def fork_grid():
    """lon, lat, z (60, 61): index 0 = the release set, 1..60 = kelp_state after each segment."""
    r, rel = fork_run(), release()
    assert "kelp_status" in r["rows"], "the SC4 run's output file has no kelp_status / failure_reason column"
    lon = np.column_stack([rel[:, 0]] + [s["lon"] for s in r["states"]])
    lat = np.column_stack([rel[:, 1]] + [s["lat"] for s in r["states"]])
    z = np.column_stack([rel[:, 2]] + [s["z"] for s in r["states"]])
    return lon, lat, z


# ------------------------------------------------------------------------------------------------- provenance
def test_provenance_script_sha256_rule():
    prov = json.loads((O.FA_DIR / "PROVENANCE.json").read_text())
    scripts = list(prov["producing_scripts"]) + [{"path": prov["script"], "sha256": prov["script_sha256"]}]
    assert scripts
    for s in scripts:
        here = REPO / "oracle" / Path(s["path"]).name
        assert here.exists(), f"producing script {here} is not in this checkout"
        assert O.sha256_of(here) == s["sha256"], f"{here.name} differs from the script the fixture was made by (v1.43)"
    assert "6befcc70" in json.dumps(prov["code"]) and "kelp" in json.dumps(prov["code"]).lower()


# ------------------------------------------------------------------------------------------------- fixture self-consistency
def test_stock_run_has_60_rows_at_each_of_the_61_writes_float64_and_no_deletions():
    pf, schema, cols = O.read_pq(O.FA_DIR / "stock_traj.parquet")
    assert [str(schema.field(n).type) for n in ("x", "y", "z")] == ["double"] * 3, "the stock run uses get_default_particle(np.float64)"
    assert pf.num_row_groups == 61 and len(cols["t"]) == 61 * 60
    for t in T_GRID:
        assert (cols["t"] == t).sum() == 60, f"stock rows at T = {t}"
    ids = stock_grid("particle_id")
    assert ids is not None and (ids == np.arange(60)[None, :]).all(), "every id at every write"
    lines = (O.FA_DIR / "stock_deletions.csv").read_text().strip().splitlines()
    assert len(lines) == 1, f"stock deletion log has {len(lines) - 1} rows (header only expected)"


def test_closed_form_recomputed_in_sc5_order_equals_the_fixture():
    z, rel = closed(), release()
    lon0, lat0 = rel[:, 0][:, None], rel[:, 1][:, None]
    fac = (RA * D2R) / M
    assert abs(float(z["fac"]) - fac) <= 1e-15 * fac
    t = T_GRID[None, :]
    lon = lon0 + ((t * U0) * fac) / (M * np.cos(lat0 * D2R))
    lon_m = lon0 + (t * U0) / (M * np.cos(lat0 * D2R))
    for got, name in ((lon, "lon"), (lon_m, "lon_m")):
        h, _ = O.separation(got, np.broadcast_to(lat0, got.shape), 0 * got, z[name], np.broadcast_to(lat0, got.shape), 0 * got)
        assert np.isfinite(h).all() and h.max() <= 1e-9, f"{name}: closed_form.npz differs from SC5 recomputed by {h.max():.3g} m"
    assert np.array_equal(z["lat"], np.broadcast_to(rel[:, 1][:, None], z["lat"].shape))
    assert np.array_equal(z["z"], np.broadcast_to(rel[:, 2][:, None], z["z"].shape))
    assert z["lon"].shape == (60, 61) and np.array_equal(z["t"], T_GRID)


# ------------------------------------------------------------------------------------------------- SC4 gated
def test_sc4_1_counts_fork_equals_stock_row_count_at_every_write_and_deletion_logs_are_empty(record_property):
    r = fork_run()
    rows = r["rows"]
    assert "kelp_status" in rows, "the output file has no kelp_status / failure_reason column"
    st, fr = O.pairs_at(rows, np.arange(60), np.zeros(60), T_GRID)
    assert not O.sc1_problems(st, fr), "a missing row (every id has a row at every write) or a pair outside v1.12"
    cnt = O.counts_of(st, fr)
    n_stock = np.array([(stock_rows()["t"] == t).sum() for t in T_GRID])
    assert (n_stock == 60).all()
    assert (cnt[1:, 1, 0] == n_stock[1:]).all() and (cnt[1:, 1, 0] == 60).all(), "count of (ALIVE, NONE) per write time T > 0"
    assert cnt[0, 4, 0] == 60 and cnt[0, 1, 0] == 0, "T = 0: every pair is (NOT_RELEASED, NONE), v1.39 O3 / v1.40 SC1"
    assert (cnt.sum(axis=(1, 2)) == 60).all()
    for t in T_GRID:
        assert (rows["t"] == t).sum() == 60, f"fork rows at T = {t}"
    assert r["deleted_segments"] == [] and r["deleted_unbroken"] == [], "the fork's deletion logs must be empty"
    record_property("n_writes", int(len(T_GRID)))


def _hv_fork_vs_closed():
    lon, lat, z = fork_grid()
    c = closed()
    for a, n in ((lon, "lon"), (lat, "lat"), (z, "z")):
        assert np.isfinite(a).all(), f"non-finite fork {n} (SC6)"
    return O.separation(lon, lat, z, c["lon"], c["lat"], c["z"])


def test_sc4_2_horizontal_fork_float64_state_vs_closed_form_with_fac(record_property):
    h, _ = _hv_fork_vs_closed()
    s = O.stats_all(h)
    for k, v in s.items():
        record_property(f"h.{k}", v)
    assert s["n"] == 60 * 61, "compared points"
    assert s["max"] <= 1e-5, f"h max {s['max']:.4g} m > 1e-5 m (median {s['median']:.3g}, p95 {s['p95']:.3g})"


def test_sc4_2_vertical_fork_float64_state_vs_closed_form(record_property):
    _, v = _hv_fork_vs_closed()
    s = O.stats_all(v)
    for k, x in s.items():
        record_property(f"v.{k}", x)
    assert s["n"] == 60 * 61
    assert s["max"] <= 1e-6, f"v max {s['max']:.4g} m > 1e-6 m"


# ------------------------------------------------------------------------------------------------- SC4 reported (G3.2c)
def _report(record_property, name, h, v):
    for q, a in (("h", h), ("v", v)):
        s = O.stats_all(a)
        for k, x in s.items():
            record_property(f"{name}.{q}.{k}", x)
    return O.stats_all(h)["n"]


def test_sc4_reported_a_stock_float64_vs_lambda_m(record_property):
    c = closed()
    x, y, z = stock_grid("x"), stock_grid("y"), stock_grid("z")
    assert x is not None
    for a in (x, y, z):
        assert np.isfinite(a).all()
    h, v = O.separation(x.T, y.T, z.T, c["lon_m"], c["lat"], c["z"])
    assert _report(record_property, "stock_vs_lambda_m", h, v) == 60 * 61


def test_sc4_reported_b_fork_vs_stock_is_kelps_metric_factor(record_property):
    lon, lat, z = fork_grid()
    x, y, zz = stock_grid("x"), stock_grid("y"), stock_grid("z")
    assert x is not None
    h, v = O.separation(lon, lat, z, x.T, y.T, zz.T)
    assert np.isfinite(h).all() and np.isfinite(v).all()
    assert _report(record_property, "fork_vs_stock", h, v) == 60 * 61


def test_sc4_reported_c_kelp_vs_the_closed_form(record_property):
    c = closed()
    k = O.read_kelp_traj(O.FA_DIR / "kelp_traj.nc")
    record_property("kelp_traj_readable", k is not None)
    if k is None:
        return
    tix = {float(t): i for i, t in enumerate(T_GRID)}
    cols = [tix[float(t)] for t in k["time"]]
    h, v = O.separation(k["lon"], k["lat"], k["z"], c["lon"][:, cols], c["lat"][:, cols], c["z"][:, cols])
    assert np.isfinite(h).all()
    assert _report(record_property, "kelp_vs_closed_form", h, v) == 60 * len(cols)
