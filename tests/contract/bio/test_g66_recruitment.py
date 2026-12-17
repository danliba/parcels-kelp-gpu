"""G6.6 recruitment_synthetic (tolerances.yaml P6.G6.6 recruitment_synthetic: exact; MERGE_SPEC v1.91 RC1-RC6, BO7).
DRAFT (P6-T2b), not frozen.

CONTRACT GAP G-RC (for the conductor / architect): RC1-RC6 name `tools/recruitment.py` ("function + CLI") but fix no
function names, signatures, settings-file keys, CLI arguments, result layout or Ichthyop variable names ("variable names
come from Ichthyop's documentation and are checked on the IR runs", RC4). `tools/recruitment.py` is not in
src/ and has no interface stub, so the tests cannot read a public interface. They therefore state their ASSUMED interface
in ONE place (the ADAPTER block below): module loaded by path, four names, one settings dict, one result layout. When the
integration-engineer's interface is known, only the adapter lines change. Every test FAILS while the module does not exist.

ASSUMED INTERFACE (adapter):
  point_in_polygon(lon, lat, polygon) -> bool array          polygon: sequence of (lon, lat) vertices, planar (RC6)
  recruited_ids(table, settings)      -> array of particle ids recruited at some output time (RC2)
  report(table, settings)             -> {"header": str, "rows": [{"release_date": "YYYY-MM-DD", "area": str,
                                          "n_released": int, "n_recruited": int, "percent": float}]}   (RC3, RC5)
  read_ichthyop(path)                 -> table (the same long-table layout as a fork file, RC4)
  table: dict of equal-length arrays with the fork file's column names t, x, y, z, particle_id, bio_stage, bio_length_mm,
         bio_age_s, bio_cause (BO7); settings: {"criterion", "length_mm", "age_days", "nurseries", "release_areas",
         "output_interval_s", "t_origin"} (X mm, Y d, polygons and areas are the script's own settings, RC2).

TEST INPUTS (recorded): X = 5.0 mm, Y = 15 d; one square nursery (-80, -10)-(-79, -9) in (lon, lat) degrees; release areas
A (-82..-81, -10..-9) and B (-81..-80.5, -10..-9); output interval 14400 s; clock origin 2013-10-01T12:00:00. Six larvae:
  id0 alive inside, L 6.0, age 10 d (length rule only);          id1 inside only after death (stage 0), L 7.0, age 30 d;
  id2 alive inside, L 3.0, age 20 d (age rule only);             id3 alive OUTSIDE, L 6.0, age 30 d;
  id4 alive on the nursery EDGE, L 6.0, age 16 d (both rules);    id5 alive on a VERTEX, L 6.0, age 10 d (length rule only).
  ids 0-2 released at t = 0 in A (UTC date 2013-10-01), ids 3-5 at t = 86400 s in B (2013-10-02); rows at the release time
  and two later output times.
Expected (computed by hand): length: A 1/3 (id0), B 2/3 (id4, id5); age: A 1/3 (id2), B 1/3 (id4); length_or_age: A 2/3, B 2/3.
"""
from __future__ import annotations

import ast
import importlib.util
import json
from pathlib import Path

import numpy as np
import pytest

import p0lib

REPO = p0lib.REPO
TOOL = REPO / "tools" / "recruitment.py"

SQUARE = [(-80.0, -10.0), (-79.0, -10.0), (-79.0, -9.0), (-80.0, -9.0)]
AREA_A = [(-82.0, -10.0), (-81.0, -10.0), (-81.0, -9.0), (-82.0, -9.0)]
AREA_B = [(-81.0, -10.0), (-80.5, -10.0), (-80.5, -9.0), (-81.0, -9.0)]
X_MM, Y_DAYS = 5.0, 15.0
DAY = 86400.0
SETTINGS = {"criterion": "length", "length_mm": X_MM, "age_days": Y_DAYS, "nurseries": {"N": SQUARE},
            "release_areas": {"A": AREA_A, "B": AREA_B}, "output_interval_s": 14400.0, "t_origin": "2013-10-01T12:00:00"}


# ------------------------------------------------------------------------------------------------- ADAPTER
def tool():
    assert TOOL.is_file(), "tools/recruitment.py does not exist (RC1; contract gap G-RC: its interface is not in the contract)"
    spec = importlib.util.spec_from_file_location("p6_recruitment_tool", TOOL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ------------------------------------------------------------------------------------------------- the synthetic table
def _table():
    rows = []                                   # (id, t, x, y, stage, length, age_d)
    # release areas: ids 0-2 start in A at t = 0; ids 3-5 start in B at t = 86400
    start = {0: (0.0, -81.5, -9.5), 1: (0.0, -81.5, -9.5), 2: (0.0, -81.5, -9.5),
             3: (DAY, -80.8, -9.5), 4: (DAY, -80.8, -9.5), 5: (DAY, -80.8, -9.5)}
    later = {                                    # per id: two later outputs (stage, length, age_d, x, y)
        0: [(1, 5.5, 5.0, -90.0, -9.5), (1, 6.0, 10.0, -79.5, -9.5)],
        1: [(1, 4.0, 4.0, -90.0, -9.5), (0, 7.0, 30.0, -79.5, -9.5)],          # inside only after death
        2: [(1, 2.5, 10.0, -90.0, -9.5), (1, 3.0, 20.0, -79.5, -9.5)],
        3: [(1, 5.5, 20.0, -90.0, -9.5), (1, 6.0, 30.0, -78.0, -9.5)],         # outside
        4: [(1, 5.5, 10.0, -90.0, -9.5), (1, 6.0, 16.0, -79.0, -9.5)],         # on the east edge
        5: [(1, 5.5, 5.0, -90.0, -9.5), (1, 6.0, 10.0, -80.0, -10.0)],         # on the vertex (-80, -10)
    }
    for pid, (t0, x0, y0) in start.items():
        rows.append((pid, t0, x0, y0, 1, 1.0, 0.0))
        for k, (st, ln, ag, x, y) in enumerate(later[pid], start=1):
            rows.append((pid, t0 + k * 14400.0, x, y, st, ln, ag))
    a = np.array(rows, dtype=np.float64)
    return {"t": a[:, 1].copy(), "x": a[:, 2].astype(np.float32), "y": a[:, 3].astype(np.float32), "z": np.zeros(len(a), np.float32),
            "particle_id": a[:, 0].astype(np.int64), "bio_stage": a[:, 4].astype(np.int8),
            "bio_length_mm": a[:, 5].copy(), "bio_age_s": a[:, 6] * DAY, "bio_cause": np.zeros(len(a), np.int8)}


def _table64():
    t = _table()
    t["x"], t["y"] = t["x"].astype(np.float64), t["y"].astype(np.float64)       # exactly representable values: same numbers
    return t


EXPECTED = {   # criterion -> {(date, area): (n_released, n_recruited)}
    "length": {("2013-10-01", "A"): (3, 1), ("2013-10-02", "B"): (3, 2)},
    "age": {("2013-10-01", "A"): (3, 1), ("2013-10-02", "B"): (3, 1)},
    "length_or_age": {("2013-10-01", "A"): (3, 2), ("2013-10-02", "B"): (3, 2)},
}
EXPECTED_IDS = {"length": {0, 4, 5}, "age": {2, 4}, "length_or_age": {0, 2, 4, 5}}


def _settings(criterion):
    return {**SETTINGS, "criterion": criterion}


# ------------------------------------------------------------------------------------------------- RC1
def test_rc1_the_script_exists_runs_on_the_host_and_imports_no_cuda_module():
    """RC1: tools/recruitment.py exists and (AST of every import) names no parcels.gpu.cuda, numba.cuda or numba module
    (NumPy / pyarrow on the host only; never in the kernel)."""
    tool()
    tree = ast.parse(TOOL.read_text())
    names = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            names += [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom):
            names.append(n.module or "")
    bad = [m for m in names if m.startswith(("parcels.gpu.cuda", "numba", "cupy", "cuda"))]
    assert not bad, f"RC1: imports {bad}"


# ------------------------------------------------------------------------------------------------- RC2
@pytest.mark.parametrize("criterion", ["length", "age", "length_or_age"])
def test_rc2_criterion_alive_and_inside_at_some_output_time(criterion):
    """RC2: recruited iff at some output time the larva is alive (stage 1-3), meets the criterion (length >= X; age >= Y d;
    either) and is inside the nursery polygon. id1 (inside only after death) is never recruited; id3 (outside) never; edge
    and vertex points count."""
    got = set(int(i) for i in tool().recruited_ids(_table(), _settings(criterion)))
    assert got == EXPECTED_IDS[criterion], (criterion, got)


def test_rc2_unknown_criterion_is_refused():
    with pytest.raises(ValueError):
        tool().recruited_ids(_table(), _settings("weekly"))
    assert EXPECTED_IDS, "test input"


# ------------------------------------------------------------------------------------------------- RC3, RC5
@pytest.mark.parametrize("criterion", ["length", "age", "length_or_age"])
def test_rc3_percent_by_release_day_and_area_with_integer_counts(criterion):
    """RC3 (recruitment_synthetic, exact): the result has one row per (UTC release date, release area) with the integer
    number released and recruited (denominator = larvae released) and the percentage = 100 * recruited / released, computed
    from the integers; the known answers above."""
    rep = tool().report(_table(), _settings(criterion))
    got = {(r["release_date"], r["area"]): (int(r["n_released"]), int(r["n_recruited"])) for r in rep["rows"]}
    assert got == EXPECTED[criterion], got
    for r in rep["rows"]:
        assert float(r["percent"]) == 100.0 * int(r["n_recruited"]) / int(r["n_released"])


def test_rc5_the_header_states_the_output_interval():
    """RC5: the result's header states the output interval (14400 s, i.e. 4 h)."""
    h = tool().report(_table(), _settings("length"))["header"]
    assert "14400" in h or "4 h" in h or "4h" in h, h


# ------------------------------------------------------------------------------------------------- RC6
def test_rc6_even_odd_point_in_polygon_inside_outside_edge_vertex_and_a_concave_polygon():
    """RC6: planar even-odd rule in (lon, lat), float64; a point on an edge counts as inside; a vertex too; a point just
    outside does not; a concave (L-shaped) polygon's notch is outside; a polygon with the points given in the opposite
    winding gives the same answers."""
    pip = tool().point_in_polygon
    lon = np.array([-79.5, -78.0, -79.0, -80.0, -79.5, -79.5, -78.9999999, -80.0000001, -79.5])
    lat = np.array([-9.5, -9.5, -9.5, -10.0, -9.0, -10.0, -9.5, -9.5, -8.9999999])
    want = np.array([True, False, True, True, True, True, False, False, False])
    assert np.array_equal(np.asarray(pip(lon, lat, SQUARE), bool), want)
    assert np.array_equal(np.asarray(pip(lon, lat, SQUARE[::-1]), bool), want)
    ell = [(0.0, 0.0), (2.0, 0.0), (2.0, 1.0), (1.0, 1.0), (1.0, 2.0), (0.0, 2.0)]
    px = np.array([0.5, 1.5, 0.5, 1.5, 1.0, 2.0, 2.5])
    py = np.array([0.5, 0.5, 1.5, 1.5, 1.5, 0.5, 0.5])
    assert np.array_equal(np.asarray(pip(px, py, ell), bool), np.array([True, True, True, False, True, True, False]))


# ------------------------------------------------------------------------------------------------- RC4
def _write_ichthyop(path, table):
    """A synthetic Ichthyop-format NetCDF (ASSUMED layout, contract gap G-RC): dimensions (time, drifter); variables time (s),
    lon, lat, depth (m, positive down), length (mm), stage (0 dead .. 3), age (s), release_time (s) per drifter."""
    import netCDF4
    ids = np.unique(table["particle_id"])
    times = np.unique(table["t"])
    with netCDF4.Dataset(str(path), "w") as d:
        d.createDimension("time", len(times))
        d.createDimension("drifter", len(ids))
        d.createVariable("time", "f8", ("time",))[:] = times
        for name, key, dt in (("lon", "x", "f8"), ("lat", "y", "f8"), ("depth", "z", "f8"), ("length", "bio_length_mm", "f8"),
                              ("stage", "bio_stage", "i1"), ("age", "bio_age_s", "f8")):
            arr = np.full((len(times), len(ids)), np.nan if dt == "f8" else -1, dt)
            v = d.createVariable(name, dt, ("time", "drifter"), fill_value=None)
            for r in range(len(table["t"])):
                arr[np.searchsorted(times, table["t"][r]), np.searchsorted(ids, table["particle_id"][r])] = table[key][r]
            v[:] = arr
        d.createVariable("drifter_id", "i8", ("drifter",))[:] = ids
        d.setncattr("t_origin", SETTINGS["t_origin"])


def test_rc4_the_adapter_reads_an_ichthyop_format_file_into_the_same_table_and_the_same_result(tmp_path):
    """RC4: a synthetic Ichthyop-format file made from the same larvae gives the same recruited ids and the same result table
    as the fork table, through the shared criterion code. (The Ichthyop variable names are an ASSUMED layout, gap G-RC.)"""
    mod = tool()
    t64 = _table64()
    f = tmp_path / "ichthyop.nc"
    _write_ichthyop(f, t64)
    ich = mod.read_ichthyop(f)
    for crit in ("length", "age", "length_or_age"):
        a = mod.report(t64, _settings(crit))
        b = mod.report(ich, _settings(crit))
        assert json.dumps(a["rows"], sort_keys=True) == json.dumps(b["rows"], sort_keys=True), crit
        assert set(int(i) for i in mod.recruited_ids(ich, _settings(crit))) == EXPECTED_IDS[crit]
