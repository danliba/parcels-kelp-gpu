"""Tests for bench/identity_case2.py (D-196), small planted directories, no GPU."""
import sys
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import identity_case2 as ic  # noqa: E402

N = 50


def _dump(rng):
    return {"particle_id": np.arange(N, dtype=np.int64), "lon": rng.random(N), "lat": rng.random(N), "z": rng.random(N),
            "kelp_status": rng.integers(0, 3, N).astype(np.int8), "failure_reason": np.zeros(N, dtype=np.int8)}


def _table(rng):
    return {"trajectory": np.repeat(np.arange(N, dtype=np.int64), 2), "time": rng.random(2 * N), "lon": rng.random(2 * N)}


def _make(path, dump, table):
    path.mkdir(parents=True, exist_ok=True)
    for d in (1, 10):
        np.savez(path / f"state_day{d:02d}.npz", **{k: v.copy() for k, v in dump.items()})
    pq.write_table(pa.table(table), path / "traj_day01.parquet")


def _pair(tmp_path, mutate_dump=None, mutate_table=None):
    rng = np.random.default_rng(1)
    dump, table = _dump(rng), _table(rng)
    _make(tmp_path / "ref", dump, table)
    d2 = {k: v.copy() for k, v in dump.items()}
    t2 = {k: v.copy() for k, v in table.items()}
    if mutate_dump:
        mutate_dump(d2)
    if mutate_table:
        mutate_table(t2)
    _make(tmp_path / "cand", d2, t2)
    if mutate_dump:                                  # the mutation applies to the day-10 dump only through the same dict; fine
        pass
    return tmp_path / "ref", tmp_path / "cand"


def _run(tmp_path, ref, cand):
    out = tmp_path / "o.json"
    rc = ic.main(["--ref-dir", str(ref), "--cand-dir", str(cand), "--out", str(out), "--md", str(tmp_path / "o.md")])
    return rc, ic.json.loads(out.read_text())


def test_identical(tmp_path):
    ref, cand = _pair(tmp_path)
    rc, rep = _run(tmp_path, ref, cand)
    assert rc == 0 and rep["verdict"] == "identical"


def test_nan_against_value_differs_and_nan_against_nan_equal(tmp_path):
    def m(d):
        d["lon"][3] = np.nan
    ref, cand = _pair(tmp_path, mutate_dump=m)
    rc, rep = _run(tmp_path, ref, cand)
    assert rc == 1 and rep["dumps"]["1"]["fields"]["lon"]["n_differ"] == 1
    rc, rep = _run(tmp_path, cand, cand)             # NaN against the same NaN: identical (NaN-safe)
    assert rc == 0


def test_one_bit_flipped(tmp_path):
    def m(d):
        d["lat"][7] = np.nextafter(d["lat"][7], 2.0)
    ref, cand = _pair(tmp_path, mutate_dump=m)
    rc, rep = _run(tmp_path, ref, cand)
    assert rc == 1 and rep["verdict"] == "differs"
    f = rep["dumps"]["1"]["fields"]
    assert f["lat"]["n_differ"] == 1 and f["lat"]["first"][0]["particle_id"] == 7
    assert f["lon"]["n_differ"] == 0 and rep["dumps"]["10"]["fields"]["lat"]["n_differ"] == 1


def test_missing_row(tmp_path):
    def m(t):
        for k in t:
            t[k] = t[k][:-1]
    ref, cand = _pair(tmp_path, mutate_table=m)
    rc, rep = _run(tmp_path, ref, cand)
    assert rc == 1 and rep["outputs"]["traj_day01.parquet"]["identical"] is False


def test_missing_id_in_dump(tmp_path):
    rng = np.random.default_rng(1)
    dump, table = _dump(rng), _table(rng)
    _make(tmp_path / "ref", dump, table)
    short = {k: v[1:] for k, v in dump.items()}
    _make(tmp_path / "cand", short, table)
    rc, rep = _run(tmp_path, tmp_path / "ref", tmp_path / "cand")
    assert rc == 1 and rep["dumps"]["1"]["ids_only_ref"] == [0]


def test_reordered_row(tmp_path):
    def m(t):
        for k in t:
            t[k][[4, 5]] = t[k][[5, 4]]
    ref, cand = _pair(tmp_path, mutate_table=m)
    rc, rep = _run(tmp_path, ref, cand)
    assert rc == 1
    cols = rep["outputs"]["traj_day01.parquet"]["columns"]
    assert cols["time"]["n_differ"] == 2 and cols["time"]["first"][0]["row"] == 4
