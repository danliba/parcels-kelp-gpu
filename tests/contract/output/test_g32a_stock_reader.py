"""G3.2a stock_reader (tolerances.yaml P3.G3.2a stock_reader; MERGE_SPEC v1.39 O10). Exact.

A KELP-path file written by the fork (100 release-set particles, 1 day, dt = 1200 s, outputdt = 14400 s, default Particle) is
opened in the ORACLE env (orchestra/bin/run-oracle, stock Parcels 4.0.4.dev7) by tests/contract/output/scripts/oracle_read.py:
parcels.read_particlefile(path) (decode_times True) and read_particlefile(path, decode_times=False) and pyarrow.parquet.read_table.
The dump (column names, dtypes, row count, decoded first and last t, sha256 of every column's values) is compared with the
fork-env pyarrow read. The stock reference short_1k_1d goes through the same script for the decoding of the same t values.
"""
import json
import pathlib

import numpy as np
import pytest

import _out as O
import p2lib
import parcels.kelp.run.interfaces as ri


@pytest.fixture(scope="module")
def fork_file(tmp_path_factory):
    d = tmp_path_factory.mktemp("g32a_reader")
    p2lib.need(O.SHORT_RELEASE, p2lib.PERU_MESH, *p2lib.W10.values(), what="release set / derived data")
    rel = np.loadtxt(O.SHORT_RELEASE, comments="#")[:100]
    cfg = O.default_cfg(d)
    pset = O.pset_of(rel[:, 0], rel[:, 1], rel[:, 2])
    out = d / "kelp.parquet"
    O.execute(pset, [ri.AdvectionRK4_3D_KELP], O.DAY, out=out, outputdt=14400.0, config=cfg)
    return out


def _dump(path, tmp):
    out = pathlib.Path(tmp) / (pathlib.Path(path).stem + ".json")
    r = O.run_oracle_python([O.ORACLE_READ, path, out])
    d = json.loads(out.read_text()) if out.exists() else {"ok": False, "error": r["log"][-2000:]}
    return d


@pytest.fixture(scope="module")
def dumps(fork_file, tmp_path_factory):
    d = tmp_path_factory.mktemp("g32a_reader_dump")
    return {"fork": _dump(fork_file, d), "ref": _dump(O.SHORT_REF, d)}


def test_the_file_has_the_two_extra_columns_and_every_row(fork_file):
    pf, schema, cols = O.read_pq(fork_file)
    assert schema.names == ["t", "z", "y", "x", "particle_id", "kelp_status", "failure_reason"], schema.names
    assert pf.num_row_groups == 7 and len(cols["t"]) == pf.metadata.num_rows > 0


def test_stock_read_particlefile_decode_times_true_and_false_open_the_file(fork_file, dumps):
    assert "kelp_status" in O.read_pq(fork_file)[1].names, "a KELP-path file (with the two extra columns) is required"
    d = dumps["fork"]
    assert d["ok"], d.get("error")
    _, schema, cols = O.read_pq(fork_file)
    for key in ("decoded", "raw"):
        assert d[key]["columns"] == schema.names, (key, d[key]["columns"])
        assert d[key]["n_rows"] == len(cols["t"]), key
    assert d["decoded"]["t_first"].startswith("2013-10-01T12:00:00"), "t = 0 decodes to 2013-10-01T12:00:00"
    assert float(d["raw"]["t_first"]) == 0.0 and float(d["raw"]["t_last"]) == 86400.0


def test_decoded_last_t_equals_the_stock_references_decoding_of_the_same_value(fork_file, dumps):
    assert "kelp_status" in O.read_pq(fork_file)[1].names, "a KELP-path file (with the two extra columns) is required"
    f, r = dumps["fork"], dumps["ref"]
    assert f["ok"] and r["ok"], (f.get("error"), r.get("error"))
    assert float(f["raw"]["t_last"]) == float(r["raw"]["t_last"]) == 86400.0
    assert f["decoded"]["t_last"] == r["decoded"]["t_last"]
    assert f["decoded"]["t_first"] == r["decoded"]["t_first"]
    assert f["decoded"]["t_unique"] == r["decoded"]["t_unique"], "the same 7 write times decode to the same datetimes"


def test_pyarrow_in_the_oracle_env_gives_the_same_columns_dtypes_rows_and_bytes(fork_file, dumps):
    assert "kelp_status" in O.read_pq(fork_file)[1].names, "a KELP-path file (with the two extra columns) is required"
    d = dumps["fork"]
    assert d["ok"], d.get("error")
    pf, schema, cols = O.read_pq(fork_file)
    oc = d["pyarrow"]
    assert oc["columns"] == schema.names and oc["types"] == [str(t) for t in schema.types]
    assert oc["n_rows"] == pf.metadata.num_rows
    for n in schema.names:
        assert oc["sha256"][n] == O.col_hash(cols[n]), f"column {n}: the bytes differ between the two environments"
