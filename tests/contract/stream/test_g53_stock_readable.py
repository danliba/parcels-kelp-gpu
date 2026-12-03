"""P5 G5.3 stock_readable (tolerances.yaml P5.G5.3 stock_readable; MERGE_SPEC v1.72 AO7, v1.39 O10, OPEN-89 (a)). Boolean: the file opens and the tables are equal.

The async file of async_equals_sync (i) (W10, 1 day, the p0 10k set, outputs every 4 h) is read by the STOCK reader (parcels.read_particlefile, decoded and raw,
and pyarrow.parquet.read_table) in the oracle environment (orchestra/bin/run-oracle subprocess; the G3.2a script tests/contract/output/scripts/oracle_read.py is
reused read-only). The dump is compared with the dump of the sync file read the same way, and with this environment's pyarrow read of the async file.
The async run is only the object of the test if it was an async run: its mode is checked first (AO2 / AO8).
"""
import pytest

import _asynclib as A
import _streamlib as S

T = S.tol("P5", "G5.3", "stock_readable")


@pytest.fixture(scope="module")
def dumps(tmp_path_factory):
    asy, sync = A.run("i", "async"), A.run("i", "sync")
    assert asy["resolved"] == "async" and asy["stats"]["mode"] == "async", (asy["resolved"], asy["stats"]["mode"])
    d = tmp_path_factory.mktemp("g53_stock")
    return {"async": A.oracle_dump(asy["path"], d / "async.json"), "sync": A.oracle_dump(sync["path"], d / "sync.json"),
            "fork": A.column_hashes(asy["path"]), "async_path": asy["path"]}


def test_the_tolerance_entry_is_boolean_and_names_the_oracle_reader():
    assert T["metric"].startswith("boolean") and "stock read_particlefile" in T["quantity"] and "run-oracle" in T["quantity"]


def test_ao7_the_stock_reader_opens_the_async_file_decoded_and_raw(dumps):
    d = dumps["async"]
    assert d["ok"], d.get("error")
    for key in ("decoded", "raw"):
        assert d[key]["n_rows"] > 0 and "particle_id" in d[key]["columns"], (key, d[key]["columns"])
    assert float(d["raw"]["t_first"]) == 0.0 and float(d["raw"]["t_last"]) == 86400.0
    assert len(d["raw"]["t_unique"]) == A.CASES["i"]["writes"], d["raw"]["t_unique"]


def test_ao7_the_table_read_by_the_stock_tooling_equals_the_sync_files_table(dumps):
    a, s = dumps["async"], dumps["sync"]
    assert a["ok"] and s["ok"], (a.get("error"), s.get("error"))
    assert a["pyarrow"] == s["pyarrow"], {k: (a["pyarrow"][k], s["pyarrow"][k]) for k in a["pyarrow"] if a["pyarrow"][k] != s["pyarrow"][k]}
    for key in ("decoded", "raw"):
        assert a[key] == s[key], key


def test_ao7_the_oracle_environments_pyarrow_read_equals_this_environments_read_of_the_same_file(dumps):
    a, f = dumps["async"], dumps["fork"]
    assert a["ok"], a.get("error")
    oc = a["pyarrow"]
    assert oc["columns"] == f["columns"] and oc["types"] == f["types"] and oc["n_rows"] == f["n_rows"]
    assert oc["sha256"] == f["sha256"]
