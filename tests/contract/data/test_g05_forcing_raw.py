"""G0.5 forcing_raw_month (tolerances.yaml P0.G0.5): every variable of the M31 and W10 crops (T votemper/vosaline, U vozocrtx,
V vomecrty, W vovecrtz which KELP never reads) and time_counter vs the RAW month files at the same global cells; W10 ==
M31 records 0-10 bit for bit. Exact; NaN == NaN; on rule-4 points the crop holds the raw finite values. Subsets edges,
interior, rule4 (p0lib.sample_points, month=True gives M31 records {0, 15, 30}). SKIPs while derived data are absent.
The piece dataset (ORCHESTRA_P0_DATASET=piece) is checked against raw the same way (its own forcing files)."""
import numpy as np
import pytest

import p0lib
from p0lib import GRID_OF, RAW_FORCING, forcing_paths, gather, jsonable_sample, nc, raw_forcing_origin, require, sample_points

SUBSETS = ["edges", "interior", "rule4"]
VARNAMES = list(GRID_OF)


def _bits_equal(a, b):
    a, b = np.asarray(a, np.float32), np.asarray(b, np.float32)
    return a.shape == b.shape and np.array_equal(a.view(np.uint32), b.view(np.uint32))


def _check_kind(crop, kind, month, record_property):
    paths = forcing_paths(kind)
    require(*paths.values())
    y0, x0 = raw_forcing_origin()
    samples = sample_points(crop, SUBSETS, month=month)
    k_rule4 = samples["_rule4_kind"]
    record_property("kind", kind)
    for sub in SUBSETS:
        rec, k, j, i = samples[sub]
        record_property(f"{sub}.n_points", int(len(rec)))
        record_property(f"{sub}.sample_indices_rec_k_j_i", jsonable_sample({sub: samples[sub]})[sub])
    fails = []
    for name in VARNAMES:
        got_path = paths[GRID_OF[name]]
        for sub in SUBSETS:
            rec, k, j, i = samples[sub]
            if len(rec) == 0:
                if sub == "rule4" and len(crop.R) == 0:
                    continue
                fails.append(f"{name}/{sub}: empty sample")
                continue
            got = gather(got_path, name, rec, k, j, i, 0, 0)
            raw = gather(RAW_FORCING[name], name, rec, k, j, i, crop.ys - y0, crop.xs - x0)
            ok = _bits_equal(got, raw)
            bad = int(((got != raw) & ~(np.isnan(got) & np.isnan(raw))).sum())
            record_property(f"{name}.{sub}.n_compared", int(len(rec)))
            record_property(f"{name}.{sub}.n_fail", bad)
            if not ok and bad:
                fails.append(f"{name}/{sub}: {bad} of {len(rec)} points differ")
            elif not ok:
                fails.append(f"{name}/{sub}: values equal but NaN payload/sign differs")
            if sub == "rule4" and name != "vovecrtz":
                want = {"votemper": 0, "vosaline": 0, "vozocrtx": 1, "vomecrty": 2}[name]
                m = k_rule4 == want
                if not np.isfinite(got[m]).all():
                    fails.append(f"{name}/rule4: crop holds NaN where the raw value is finite (forcing must not carry rule 4)")
    assert not fails, "; ".join(fails)


def _check_axes(crop, kind, nrec, record_property):
    paths = forcing_paths(kind)
    require(*paths.values())
    with nc(RAW_FORCING["votemper"]) as r:
        rt = np.asarray(r["time_counter"][:nrec])
        runits = r["time_counter"].getncattr("units")
    y0, x0 = raw_forcing_origin()
    for g, p in paths.items():
        with nc(p) as d:
            t = np.asarray(d["time_counter"][:])
            assert t.shape == (nrec,), f"grid_{g}: {t.shape[0]} records, expected {nrec}"
            assert np.array_equal(t, rt), f"grid_{g}: time_counter differs from raw records 0-{nrec - 1}"
            assert d["time_counter"].getncattr("units") == runits
            assert np.array_equal(np.asarray(d["x"][:]), crop.x1) and np.array_equal(np.asarray(d["y"][:]), crop.y1), \
                f"grid_{g}: x/y coordinates differ from the mesh file"
    import netCDF4
    with nc(paths["T"]) as d:
        t0 = netCDF4.num2date(np.asarray(d["time_counter"][0:1])[0], d["time_counter"].getncattr("units"),
                              only_use_cftime_datetimes=False, only_use_python_datetimes=True)
    assert (t0.year, t0.month, t0.day, t0.hour, t0.minute) == (2013, 10, 1, 12, 0), f"time_counter[0] = {t0}"
    record_property("time_counter_0", str(t0))


def test_w10_or_piece_vs_raw(crop, record_property):
    _check_kind(crop, crop.forc_kind, False, record_property)


def test_w10_or_piece_time_and_axes(crop, record_property):
    _check_axes(crop, crop.forc_kind, crop.nrec, record_property)


def test_m31_vs_raw(crop_peru, record_property):
    _check_kind(crop_peru, "m31", True, record_property)


def test_m31_time_and_axes(crop_peru, record_property):
    _check_axes(crop_peru, "m31", 31, record_property)


def test_w10_equals_m31_records_0_10_bitwise(crop_peru, record_property):
    w, m = forcing_paths("w10"), forcing_paths("m31")
    require(*w.values(), *m.values())
    for g in "TUVW":
        names = [n for n in VARNAMES if GRID_OF[n] == g]
        for name in names:
            with nc(w[g]) as dw, nc(m[g]) as dm:
                assert dw[name].shape[0] == 11 and dm[name].shape[0] == 31
                for r in range(11):
                    a, b = np.asarray(dw[name][r]), np.asarray(dm[name][r])
                    assert a.dtype == np.float32 and b.dtype == np.float32
                    assert _bits_equal(a, b), f"{name} record {r}: W10 differs from M31"
        with nc(w[g]) as dw, nc(m[g]) as dm:
            assert np.array_equal(np.asarray(dw["time_counter"][:]), np.asarray(dm["time_counter"][:11]))
    record_property("n_variables", len(VARNAMES))
