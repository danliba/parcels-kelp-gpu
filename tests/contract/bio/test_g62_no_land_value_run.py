"""G6.2 no_land_value_run (tolerances.yaml P6.G6.2 no_land_value_run: abs 0, rel 0; MERGE_SPEC v1.85 TS2, TS4, v1.93 VG1a;
D-273 M4, the human's coast / bottom test at run level). DRAFT (P6-T2d), not frozen.

The F-T coastal_bottom release table (coastal_bottom_release.npz: lon, lat, z, release_time 0; 2880 larvae) is run on the CPU
build (the KELP path, continuity + fixw written explicitly, WD5) with `[biology]` of neutral settings (BASE_SETTINGS: growth
C1 = 0.1 mm/d, C2 = 0.02, no lethal limit, beaching false, vmax 0 so no migration, Kz 0 so no random walk), 72 steps of 1200 s
with outputdt = dt, twice: RUN A with the W10 grid_T crop as temperature_file, RUN B with a scratch copy of it that holds
999.0 at every land cell (k >= nlev of the column, the dry ring and the rule-4 cells R, every record). Metric (all must be 0):
  - the mismatch count between the two runs over every column of the output at every step boundary (bitwise: bio_temperature
    as uint32, floats as uint64, integers by value; z, kelp_status, failure_reason included);
  - the count of bio_temperature values >= 900 degC or equal to the file's _FillValue in either run;
  - NaN bio_temperature only in the failure state (bits 0x7FC00000): their number at the steps after release (rows of an ALIVE
    larva, t > 0) equals `kelp_biology_counts(pset).n_nan_t_steps` of the run (TEST READING of "their number equal to
    bio_nan_t_steps": rows of status ALIVE after a step; the t = 0 rows are the release state).
TEST INPUTS: 72 steps, the table above, the scratch copy in tmp_path (the W10 crop is never written), `_biolib.bio_table()`.
"""
from __future__ import annotations

import shutil

import numpy as np
import pytest

import p2lib
import parcels.gpu.bio.interfaces as bi
import _biolib as B

STEPS = 72


def _scratch_999(dst):
    """Copy the W10 grid_T crop to `dst` and write 999.0 into every land cell of every record of votemper."""
    import netCDF4
    src = B.w10_temperature_file()
    shutil.copyfile(src, dst)
    land = B.land_mask()
    with netCDF4.Dataset(str(dst), "r+") as d:
        d.set_auto_maskandscale(False)
        v = d["votemper"]
        for rec in range(v.shape[0]):
            a = np.asarray(v[rec], np.float32)
            a[land] = np.float32(B.LAND_999)
            v[rec] = a
    return str(dst)


def _run(tmp_path, tag, temperature_file):
    d = tmp_path / tag
    d.mkdir()
    rel = B.load_release()
    cfg = B.write_run_config(d / "run.toml", biology=B.bio_table(temperature_file=temperature_file))
    pset = B.release_pset(rel["lon"], rel["lat"], rel["z"], t0=float(rel["release_time"][0]))
    out = d / "traj.parquet"
    B.run_kelp(pset, cfg, steps=STEPS, out=out)
    schema, cols = B.read_pq(out)
    return pset, schema, cols


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    p2lib.need(p2lib.PERU_MESH, *p2lib.W10.values(), B.CB_RELEASE_FILE, what="derived mesh / W10 forcing / release table")
    tmp = tmp_path_factory.mktemp("g62_no_land_value_run")
    a = _run(tmp, "a_file", B.w10_temperature_file())
    scratch = _scratch_999(tmp / "grid_T_land999.nc")
    b =_run(tmp, "b_land999", scratch)
    return a, b


def _order(cols):
    return np.lexsort((cols["t"], cols["particle_id"]))


def _same(x, y) -> bool:
    if x.dtype != y.dtype or x.shape != y.shape:
        return False
    if x.dtype.kind == "f":
        v = {4: np.uint32, 8: np.uint64}[x.dtype.itemsize]
        return bool((np.ascontiguousarray(x).view(v) == np.ascontiguousarray(y).view(v)).all())
    return bool((x == y).all())


def test_no_land_value_run_coast_bottom(runs):
    """The two runs (W10 crop vs the 999.0-at-land scratch copy) of the 2880-larva coastal_bottom release table give the same
    output at every step boundary, column by column (mismatch count 0); no bio_temperature value is >= 900 degC or equal to
    the _FillValue; NaN bio_temperature occurs only with bits 0x7FC00000 and its number at the steps after release equals
    n_nan_t_steps of each run."""
    (pa, sa, ca), (pb, sb, cb) = runs
    assert sa is not None and sb is not None, "a run wrote no output"
    assert sorted(ca) == sorted(cb), "different columns"
    n = len(ca["t"])
    assert n == len(cb["t"]) and n >= B.CB_N_POINTS * STEPS, f"rows {n} / {len(cb['t'])}, expected >= {B.CB_N_POINTS * STEPS}"
    oa, ob = _order(ca), _order(cb)
    mismatch = {c: int(not _same(ca[c][oa], cb[c][ob])) for c in ca}
    for c in ("bio_temperature", "z", "kelp_status", "failure_reason", "bio_length_mm"):
        assert c in ca, f"column {c} missing"
    assert not any(mismatch.values()), f"columns that differ between the runs: {[c for c, v in mismatch.items() if v]}"
    row_mismatch = 0
    for c in ca:
        x, y = ca[c][oa], cb[c][ob]
        if x.dtype.kind == "f":
            v = {4: np.uint32, 8: np.uint64}[x.dtype.itemsize]
            row_mismatch += int((np.ascontiguousarray(x).view(v) != np.ascontiguousarray(y).view(v)).sum())
        else:
            row_mismatch += int((x != y).sum())
    assert row_mismatch == 0, f"{row_mismatch} mismatching values between the two runs"
    fill = float(B.t_fill_value())
    for tag, cols in (("A", ca), ("B", cb)):
        T = cols["bio_temperature"].astype(np.float64)
        finite = T[np.isfinite(T)]
        assert int(((finite >= 900.0) | (finite == fill)).sum()) == 0, f"run {tag}: a land value in bio_temperature"
        nan = np.isnan(cols["bio_temperature"])
        assert (B.bits32(cols["bio_temperature"][nan]) == B.NAN32_BITS).all(), f"run {tag}: a NaN other than 0x7FC00000"
    for tag, cols, pset in (("A", ca, pa), ("B", cb, pb)):
        # TS4 reading (i) (confirmed 2026-12-17, P6-T1g, D-276 Q5): failure-state steps are the rows of a larva with t > ITS release
        # time, kelp_status ALIVE 1 and bio_temperature bits 0x7FC00000 (outputdt = dt: one row per step, so the number equals
        # n_nan_t_steps); a row at t_release holds the release value NaN of BS11 and is not a failure step
        pid = cols["particle_id"]
        t_rel = np.empty(len(pid), np.float64)
        for p in np.unique(pid):
            rows = pid == p
            t_rel[rows] = cols["t"][rows].min()
        stepped = (cols["t"] > t_rel) & (cols["kelp_status"] == B.ALIVE)
        is_const = B.bits32(cols["bio_temperature"]) == B.NAN32_BITS
        assert (np.isnan(cols["bio_temperature"][stepped]) == is_const[stepped]).all(), "a NaN other than 0x7FC00000 after release"
        n_nan = int((stepped & is_const).sum())
        counts = bi.kelp_biology_counts(pset)
        assert n_nan == counts.n_nan_t_steps, f"run {tag}: {n_nan} NaN rows vs n_nan_t_steps {counts.n_nan_t_steps}"
