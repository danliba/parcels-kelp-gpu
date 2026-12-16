"""P5 G5.7 layout (c) parity (tolerances.yaml P5.G5.7 reference_content, boundary_parity; MERGE_SPEC v1.68 BC4, BC9, BC11, v1.75 GB8, v1.78 "F-B layout", D-163, D-176).

100,000 layout-(c) starts (coast and open-boundary bands, BC4, seed 20131001), all released at t = 0, 10 days on M31 records 0-10 (stop mode), continuity + fixw,
outputs every 4 h: the GPU build against fixture F-B2 (~/data/golden/p5x/cpu_boundary_fixw/, the fork's CPU build at tag gate-P4 on the same starts, continuity + fixw; TF44). Gated: the codes
(kelp_status, failure_reason) identical per particle_id at every output time (61 times, no margin exemption); the h and v separations of particles ALIVE on both at
t = 864,000 s within P4.G4.1 day10's thresholds (copied into tolerances.yaml P5.G5.7 boundary_parity). Reported: BC9's counts of both builds, every one computed
with `kelp_element_lookup` (GB8) inside the cached GPU run (_boundarylib.run_gpu), on the run's own set, before the set is deleted. The test computes no CPU
reference (v1.58 CR7); the release file is F-B's.

THE GB8 TESTS (second half of the file) USE NO F-B FILE: they run on a small W10 GPU run (_boundarylib.run_gb8), so they fail on the stubs and on a build without the
accessor, and are never skipped while F-B is absent. Their verdict is P5-B2's (the accessor is code under test of G5.7).

WHILE F-B IS ABSENT every test that uses the `fb` fixture SKIPs with a reason naming F-B and its path (D-163). Once F-B is there the file runs in full with no edit. At
the Phase 5 head a skip of any G5.7 test is a FAIL of G5.7 (gates.yaml; check.py counts a skipped expected test as not passed).
F-B's layout is fixed by v1.78 "F-B layout"; see _boundarylib's docstring.

reference_content is judged first (file order; boundary_parity's run asserts it before it compares anything).
"""
import copy
from pathlib import Path

import numpy as np
import pytest

import _boundarylib as B
import _gpulib as G
import _streamlib as S
import p2lib

HERE = Path(__file__).resolve().parent
T_REF = S.tol("P5", "G5.7", "reference_content")
T_PAR = S.tol("P5", "G5.7", "boundary_parity")


@pytest.fixture(scope="module")
def fb():
    if not B.fb_present():
        pytest.skip(B.ABSENT)
    import json
    files = B.find_files()
    prov = json.loads((B.FB_DIR / B.PROV_NAME).read_text())
    return {"prov": prov, "files": files}


@pytest.fixture(scope="module")
def mesh_arrays(fb):
    import xarray as xr
    m = p2lib.get_mesh()
    ds = xr.open_dataset(p2lib.PERU_MESH)
    return {"nlev": np.asarray(m.nlev), "zw": np.asarray(m.zw), "e3b": np.asarray(m.e3b),
            "glamu": np.asarray(ds["glamu"].values).reshape(m.nlev.shape), "gphiv": np.asarray(ds["gphiv"].values).reshape(m.nlev.shape)}


@pytest.fixture(scope="module")
def gpu(fb):
    """The GPU run on F-B's release file, after reference_content has been checked; its BC9 counts (of the GPU's and of F-B's state and rows) are made inside the run
    with kelp_element_lookup."""
    problems = B.reference_problems(fb["prov"], fb["files"])
    assert not problems, f"F-B does not satisfy reference_content (judged before boundary_parity): {problems[:5]}"
    rel = B.load_release(fb["files"]["release"])
    assert len(rel["lon"]) == B.N_STARTS, f"the release file holds {len(rel['lon'])} starts, not {B.N_STARTS}"
    r = B.run_gpu("g57", rel["lon"].tobytes(), rel["lat"].tobytes(), rel["z"].tobytes(), str(fb["files"]["state"]), str(fb["files"]["rows"]))
    assert r["device"] == "cuda"
    return r


@pytest.fixture(scope="module")
def reference(fb):
    return {"rows": G.read_rows(fb["files"]["rows"]), "state": B.state_npz(fb["files"]["state"])}


# ------------------------------------------------------------------------------------------------------------- reference_content
def test_reference_content_the_provenance_and_every_file_of_f_b_verify(fb, record_property):
    problems = B.reference_problems(fb["prov"], fb["files"])
    record_property("n_files", len(B.fb_files()))
    assert not problems, problems


def test_reference_content_the_tolerance_entries_are_as_the_contract_says(fb):
    assert T_REF["metric"].startswith("boolean")
    assert T_PAR["thresholds"] == G.thresholds("day10"), "boundary_parity's thresholds are P4.G4.1 day10's, copied"
    assert T_PAR["rel"] == 0.0 and str(T_PAR["exact_expected"]).lower().startswith("false")


def test_reference_content_this_suite_computes_no_cpu_reference(fb):
    sources = {p.name: p.read_text() for p in (HERE / "test_g57_boundary_parity.py", HERE / "_boundarylib.py")}
    assert not B.cpu_reference_scan(sources), B.cpu_reference_scan(sources)
    planted = "import parcels.gpu.step.interfaces as si\nsi.kelp_rk4_step(1)\nx = 'PARCELS_KELP_' + 'DEVICE'\ny = 'PARCELS_KELP_DEVICE'\n"
    assert len(B.cpu_reference_scan({"plant": planted})) == 2


def test_reference_content_the_checks_report_planted_defects(fb, tmp_path):
    prov, files = fb["prov"], fb["files"]
    assert not B.reference_problems(prov, files), "the fixture itself must hold before the planted copies mean anything"
    bad_commit = {**prov, "code": {**prov.get("code", {}), "commit": "0" * 40}}
    assert any("gate-P4" in p for p in B.reference_problems(bad_commit, files))
    only_code = {"code": prov.get("code")}
    assert not B.bc9_count_entries(only_code), "a provenance without the counts must hold no count entries"
    assert any("BC9" in p for p in B.reference_problems(only_code, files)), "a PROVENANCE without BC9 counts is reported"
    assert any("sampler" in p for p in B.reference_problems(only_code, files)), "a PROVENANCE without the sampler is reported"
    assert any("sha256" in p for p in B.reference_problems(only_code, files)), "a PROVENANCE without the release sha256 is reported"
    same_commit = copy.deepcopy(prov)
    same_commit["sampler"]["commit"] = prov["code"]["commit"]
    assert any("sampler.commit" in p for p in B.reference_problems(same_commit, files)), "gate-P4's commit is not the sampler's"
    bad_seed = copy.deepcopy(prov)
    bad_seed["sampler"]["seed"] = 1
    assert any("seed" in p for p in B.reference_problems(bad_seed, files))
    bad_count = copy.deepcopy(prov)
    bad_count["bc9_counts"]["land"] += 1
    bad_count["bc9_counts"]["outside_other"] += 1
    assert any("self-check" in p for p in B.reference_problems(bad_count, files)), "the OUTSIDE self-check of bc9_counts"
    bad_sum = copy.deepcopy(prov)
    key = next(iter(bad_sum["bc9_counts"]["code_pairs"]))
    bad_sum["bc9_counts"]["code_pairs"][key] += 1
    assert any("code_pairs sum" in p for p in B.reference_problems(bad_sum, files)), "the code_pairs self-check of bc9_counts"


def test_reference_content_the_directory_check_reports_planted_layout_defects(tmp_path):
    for name in (B.REL_NAME, B.ROWS_NAME, B.STATE_NAME, B.PROV_NAME):
        (tmp_path / name).write_bytes(b"x")
    assert B.find_files(tmp_path)["problems"] == []
    (tmp_path / "PROVENANCE.md").write_bytes(b"x")
    assert B.find_files(tmp_path)["problems"] == [], "PROVENANCE.md is optional"
    (tmp_path / "stray.txt").write_bytes(b"x")
    assert any("other than" in p for p in B.find_files(tmp_path)["problems"])
    (tmp_path / "stray.txt").unlink()
    (tmp_path / B.ROWS_NAME).unlink()
    assert any(B.ROWS_NAME in p for p in B.find_files(tmp_path)["problems"])


def test_reference_content_the_bc9_form_check_reports_planted_defects():
    ok = {"method": "BC9, GB8, gate-P4 functions", "t_s": 864000.0, "code_pairs": {"1/0": 99990, "3/1": 6, "3/2": 4}, "land": 10,
          "open_edge_exit": {"south": 3, "north": 2, "west": 1}, "outside_other": 4, "partial_bottom_at_t": 7, "partial_bottom_entries": 9}
    assert B.bc9_problems(ok) == []
    cases = {"missing key": ({k: v for k, v in ok.items() if k != "land"}, "lacks the key"),
             "pairs sum": ({**ok, "code_pairs": {"1/0": 99991, "3/1": 6, "3/2": 4}}, "code_pairs sum"),
             "outside sum": ({**ok, "outside_other": 5}, "OUTSIDE pairs"),
             "float count": ({**ok, "land": 10.5}, "non-integer"),
             "wrong time": ({**ok, "t_s": 1.0}, "t_s"),
             "no method": ({**ok, "method": "counts"}, "method")}
    missed = [n for n, (bc, key) in cases.items() if not any(key in p for p in B.bc9_problems(bc))]
    assert not missed, missed


# ------------------------------------------------------------------------------------------------------------- BC4
def test_bc4_every_start_of_the_release_file_lies_in_a_band_column_and_the_partial_bottom_fraction_is_reported(fb, mesh_arrays, record_property):
    rel = B.load_release(fb["files"]["release"])
    r = B.band_problems(rel, mesh_arrays["nlev"], mesh_arrays["zw"], mesh_arrays["e3b"], mesh_arrays["glamu"], mesh_arrays["gphiv"])
    record_property("n_starts", r["n"])
    record_property("fraction_partial_bottom", r["fraction_partial"])
    assert r["n"] == B.N_STARTS
    assert not r["problems"], r["problems"]


def test_bc4_the_band_membership_check_reports_a_planted_start_outside_the_band(fb, mesh_arrays):
    ma = mesh_arrays
    band = B.band_mask(ma["nlev"])
    assert band.any() and (~band & (ma["nlev"] >= 1)).any(), "the band must be a proper subset of the wet columns"
    jj, ii = np.nonzero(~band & (ma["nlev"] >= 1))
    k = len(jj) // 2
    j, i = int(jj[k]), int(ii[k])
    lon = 0.5 * (ma["glamu"][j, i - 1] + ma["glamu"][j, i])
    lat = 0.5 * (ma["gphiv"][j - 1, i] + ma["gphiv"][j, i])
    rel = {"lon": np.array([lon]), "lat": np.array([lat]), "z": np.array([1.0])}
    r = B.band_problems(rel, ma["nlev"], ma["zw"], ma["e3b"], ma["glamu"], ma["gphiv"])
    assert any("outside the BC4 band" in p for p in r["problems"]), r


def test_bc4_the_partial_bottom_starts_of_the_release_file_are_the_accessors_partial_bottom_starts(fb, gpu, mesh_arrays):
    rel = B.load_release(fb["files"]["release"])
    r = B.band_problems(rel, mesh_arrays["nlev"], mesh_arrays["zw"], mesh_arrays["e3b"], mesh_arrays["glamu"], mesh_arrays["gphiv"])
    assert int(gpu["release_partial"].sum()) == r["n_partial"], (int(gpu["release_partial"].sum()), r["n_partial"])


def test_bc4_the_partial_bottom_rule_is_cv4s_not_a_bare_inequality():
    nlev = np.array([[3, 3]])
    zw = np.array([0.0, 10.0, 20.0, 30.0])
    e3b = np.array([[10.0 * (1.0 - 5e-5), 10.0 * (1.0 - 2e-4)]])        # within 1e-4 of full: not partial; beyond: partial
    got = B.cv4_partial(nlev, zw, e3b, np.array([0, 0]), np.array([0, 1]))
    assert got.tolist() == [False, True]


# ------------------------------------------------------------------------------------------------------------- BC11: boundary_parity
def test_bc11_the_gpu_run_has_a_row_for_every_start_at_every_output_time(fb, gpu, reference):
    for name, rows in (("GPU", gpu["rows"]), ("F-B", reference["rows"])):
        a = S.rows_by_time(rows, B.N_STARTS, B.TIMES)
        assert a["n_unmatched"] == 0 and a["present"].all(), f"{name}: {int((~a['present']).sum())} missing rows, {a['n_unmatched']} rows at other times"
        assert a["n_rows"] == B.N_STARTS * len(B.TIMES)


def test_bc11_the_codes_are_identical_per_particle_id_at_every_output_time(fb, gpu, reference, record_property):
    a = S.rows_by_time(gpu["rows"], B.N_STARTS, B.TIMES)
    b = S.rows_by_time(reference["rows"], B.N_STARTS, B.TIMES)
    problems = S.code_problems(a, b, B.TIMES)
    record_property("n_code_mismatches", int(((a["status"] != b["status"]) | (a["reason"] != b["reason"])).sum()))
    assert not problems, problems + ["a code flip goes to the human with the case (R-009; separations at the flip are in the rows)"]


def test_bc11_the_separations_of_particles_alive_on_both_builds_at_day_10_are_within_the_thresholds(fb, gpu, reference, record_property):
    import parcels.kelp.run.interfaces as ri
    g, r = gpu["state"], reference["state"]
    assert np.array_equal(g["particle_id"], r["particle_id"]) and len(g["particle_id"]) == B.N_STARTS, "the particle ids of the two states differ"
    alive = (np.asarray(g["kelp_status"]) == int(ri.KelpStatus.ALIVE)) & (np.asarray(r["kelp_status"]) == int(ri.KelpStatus.ALIVE))
    record_property("n_alive_on_both", int(alive.sum()))
    assert alive.sum() > 0
    lon_g, lat_g, z_g = (np.asarray(g[k], np.float64)[alive] for k in ("lon", "lat", "z"))
    lon_r, lat_r, z_r = (np.asarray(r[k], np.float64)[alive] for k in ("lon", "lat", "z"))
    assert not G.nonfinite_problems(lon_g, lat_g, z_g) and not G.nonfinite_problems(lon_r, lat_r, z_r)
    h, v = p2lib.separation(lon_g, lat_g, z_g, lon_r, lat_r, z_r)
    s = G.stats_hv(h, v)
    for q in ("h", "v"):
        for stat in ("median", "p95", "max"):
            record_property(f"{q}_{stat}_m", float(s[q][stat]))
    assert not G.threshold_problems(s, T_PAR["thresholds"]), G.threshold_problems(s, T_PAR["thresholds"])


def test_bc11_a_scratch_copy_of_the_gpu_result_with_one_code_changed_fails_naming_the_id(fb, gpu, reference):
    a = S.rows_by_time(gpu["rows"], B.N_STARTS, B.TIMES)
    b = S.rows_by_time(reference["rows"], B.N_STARTS, B.TIMES)
    assert not S.code_problems(a, b, B.TIMES), "the planted copy is only meaningful against equal codes"
    planted = {k: (np.array(v) if isinstance(v, np.ndarray) else v) for k, v in a.items()}
    pid, ti = 12345, 30
    planted["status"][ti, pid] = 1 if planted["status"][ti, pid] != 1 else 3
    found = S.code_problems(planted, b, B.TIMES)
    assert found and str(pid) in found[0] and str(float(B.TIMES[ti])) in found[0], found


# ------------------------------------------------------------------------------------------------------------- BC9 (reported; every count by kelp_element_lookup)
def test_bc9_the_boundary_counts_of_both_builds_are_reported_and_equal_when_the_codes_are_equal(fb, gpu, record_property):
    cg, cr = gpu["bc9"]["gpu"], gpu["bc9"]["fb"]
    for k, v in cg.items():
        record_property(f"gpu_{k}", v)
    for k, v in cr.items():
        record_property(f"fb_{k}", v)
    record_property("fb_provenance_counts", B.bc9_count_entries(fb["prov"]))
    assert cg["code_pairs"] == cr["code_pairs"], (cg["code_pairs"], cr["code_pairs"])
    assert cg["outside"] == cr["outside"] and sum(cg["code_pairs"].values()) == B.N_STARTS


def test_bc9_the_counts_of_f_b_s_state_are_listed_against_its_provenance_counts(fb, gpu, record_property):
    """Reported for the human, not gated (BC9): the test's counts of F-B's state beside F-B's PROVENANCE bc9_counts, by the same rules. The code pairs are codes, not
    positions, so they must agree; a difference in the position-dependent counts is recorded."""
    mine, prov = gpu["bc9"]["fb"], fb["prov"]["bc9_counts"]
    assert mine["code_pairs"] == prov["code_pairs"], (mine["code_pairs"], prov["code_pairs"])
    diffs = {k: (mine[k], prov[k]) for k in ("land", "outside_other", "partial_bottom_at_t") if mine[k] != prov[k]}
    diffs.update({f"open_edge_exit_{e}": (mine["open_edge_exit"][e], prov["open_edge_exit"][e]) for e in ("south", "north", "west")
                  if mine["open_edge_exit"][e] != prov["open_edge_exit"][e]})
    entries = gpu["entries"]["fb"]["partial_bottom_entries"]
    if entries != prov["partial_bottom_entries"]:
        diffs["partial_bottom_entries"] = (entries, prov["partial_bottom_entries"])
    record_property("differences_to_provenance", repr(diffs))


def test_bc9_the_partial_bottom_entries_and_counts_per_output_time_are_reported(fb, gpu, record_property):
    eg, er = gpu["entries"]["gpu"], gpu["entries"]["fb"]
    record_property("gpu_partial_bottom_entries", eg["partial_bottom_entries"])
    record_property("fb_partial_bottom_entries", er["partial_bottom_entries"])
    assert len(eg["partial_by_time"]) == len(B.TIMES) == len(er["partial_by_time"])
    record_property("gpu_partial_at_last_time_rows_vs_state", (int(eg["partial_by_time"][-1]), gpu["bc9"]["gpu"]["partial_bottom_at_t"]))
    assert eg["partial_bottom_entries"] >= int(eg["partial_by_time"].max()) > 0, "a layout (c) run has particles in partial bottom cells (BC4 band)"


def test_bc9_the_counting_functions_follow_the_contracts_order_and_rules():
    ny = 10
    look = {"j": np.array([1, 9, 5, 1, 5, 5, -1, 3]), "i": np.array([5, 5, 1, 1, 5, 5, -1, 5]), "dry_ring": np.array([0, 0, 0, 0, 1, 1, 0, 0], bool),
            "partial_bottom": np.array([1, 0, 0, 0, 0, 1, 0, 1], bool)}
    status = np.array([3, 3, 3, 3, 1, 3, 3, 1])
    reason = np.array([1, 1, 2, 1, 0, 2, 2, 0])
    c = B.bc9_counts(look, status, reason, ny)
    assert c["open_edge_exit"] == {"south": 2, "north": 1, "west": 1}, c      # the corner (j == 1, i == 1) counts once, as south
    assert c["land"] == 1 and c["outside_other"] == 2 and c["outside"] == 6 and c["partial_bottom_at_t"] == 3
    assert sum(c["code_pairs"].values()) == 8 and c["code_pairs"]["3/1"] == 3
    e = B.partial_entries({"partial_bottom": np.array([True, False, True, True])}, np.array([4, 4, 5, 4]), np.array([0.0, 14400.0, 14400.0, 28800.0]))
    assert e["partial_bottom_entries"] == 2 and e["partial_by_time"][:3].tolist() == [1, 1, 1] and e["partial_by_time"].sum() == 3


# ------------------------------------------------------------------------------------------------------------- GB8 (no F-B file; a small W10 GPU run)
GB8_CHECKS = ["shapes_and_dtypes", "contract_properties", "elem_is_find_elements", "j_i_follow_elem", "release_k_and_partial_follow_the_rules", "dry_ring_points",
              "non_finite_and_outside_points", "partial_bottom_cell", "full_bottom_cell", "levels_at_interfaces_above_and_below", "value_errors"]


@pytest.fixture(scope="module")
def gb8():
    """GB8's answers on a W10 set that has run, asked inside the run. No `fb`: this fails on a build without the accessor (never skips)."""
    r = B.run_gb8()
    assert r["device"] == "cuda"
    return {"run": r, "problems": B.gb8_problems(r)}


@pytest.mark.parametrize("check", GB8_CHECKS)
def test_gb8_the_accessor_follows_its_rules_on_the_set_of_a_w10_run(gb8, check):
    assert check in gb8["problems"], sorted(gb8["problems"])
    assert not gb8["problems"][check], gb8["problems"][check]


def test_gb8_the_probe_sets_are_not_vacuous(gb8):
    pr, m = gb8["run"]["probes"], gb8["run"]["mesh"]
    assert all("look" in p for p in pr.values()), f"the accessor raised on probes {[n for n, p in pr.items() if 'look' not in p]}"
    assert len(pr["release"]["lon"]) == p2lib.N_PART
    for name in ("partial_bottom", "full_bottom", "dry_ring"):
        assert len(m["picks"][name]) > 0, f"the Peru mesh offers no {name} element to probe"
    assert (gb8["run"]["want_elem"]["no_element"] == -1).all()


def _synthetic_gb8() -> dict:
    """A tiny consistent GB8 data set (mesh: zw 0..40 step 10, a full 4-level column, a 3-level partial column, a dry-ring element) for the planted-defect test."""
    zw = np.array([0.0, 10.0, 20.0, 30.0, 40.0])
    nlev = np.array([[0, 0, 0], [0, 4, 3], [0, 0, 0]])
    e3b = np.array([[0.0, 0.0, 0.0], [0.0, 10.0, 5.0], [0.0, 0.0, 0.0]])
    ji = np.array([[1, 1], [1, 2], [0, 1]])
    n_wet = 2

    def mk(elem, z):
        elem = np.asarray(elem, np.int64)
        z = np.asarray(z, np.float64)
        wet = (elem >= 0) & (elem < n_wet)
        j, i = np.where(elem >= 0, ji[np.maximum(elem, 0), 0], -1), np.where(elem >= 0, ji[np.maximum(elem, 0), 1], -1)
        nl = np.where(wet, nlev[np.maximum(j, 0), np.maximum(i, 0)], 0)
        k = np.where(wet & np.isfinite(z), np.minimum(nl - 1, np.maximum(0, np.searchsorted(zw, np.where(np.isfinite(z), z, 0.0), side="right") - 1)), -1)
        pb = (k >= 0) & (k == nl - 1) & (e3b[np.maximum(j, 0), np.maximum(i, 0)] < np.diff(zw)[np.maximum(k, 0)] * (1.0 - 1e-4))
        return {"elem": elem, "dry_ring": elem >= n_wet, "j": j.astype(np.int64), "i": i.astype(np.int64), "k": k.astype(np.int64), "partial_bottom": pb}

    spec = {"release": ([0, 1, 2, 0], [5.0, 22.0, 5.0, 35.0]), "partial_bottom": ([1], [22.0]), "full_bottom": ([0], [35.0]), "dry_ring": ([2], [5.0]),
            "nonfinite_lon": ([-1] * 3, [5.0] * 3), "nonfinite_lat": ([-1] * 3, [5.0] * 3), "nonfinite_z": ([0, 0], [np.nan, np.inf]),
            "no_element": ([-1, -1], [1.0, 1.0]), "interfaces": ([0] * 4, [0.0, 10.0, 20.0, 30.0]), "above_and_below": ([0] * 3, [-5.0, 70.0, 30.0])}
    probes = {n: {"lon": np.zeros(len(e)), "lat": np.zeros(len(e)), "z": np.asarray(z, np.float64), "look": mk(e, z), "unmodified": True, "deterministic": True}
              for n, (e, z) in spec.items()}
    errors = {n: {"raised": True, "type": "ValueError", "message": f"argument {a} is wrong", "argument": a}
              for n, a in (("float32_lon", "lon"), ("float32_lat", "lat"), ("float32_z", "z"), ("two_dimensional_lon", "lon"), ("unequal_lengths", None),
                           ("set_has_not_run", None))}
    return {"probes": probes, "errors": errors, "want_elem": {n: p["look"]["elem"].copy() for n, p in probes.items()},
            "mesh": {"n_wet": n_wet, "ny": 3, "elem_ji": ji, "nlev": nlev, "zw": zw, "e3b": e3b, "picks": {"partial_bottom": np.array([1]), "full_bottom": np.array([0]),
                                                                                                     "dry_ring": np.array([2])}}}


def test_gb8_the_checks_hold_on_a_consistent_data_set_and_report_each_planted_defect():
    g = _synthetic_gb8()
    assert all(not v for v in B.gb8_problems(g).values()), B.gb8_problems(g)

    def planted(edit):
        h = copy.deepcopy(g)
        edit(h)
        return B.gb8_problems(h)

    def set_k(h):
        h["probes"]["release"]["look"]["k"][1] = 1

    def ring_partial(h):
        h["probes"]["dry_ring"]["look"]["partial_bottom"][0] = True
        h["probes"]["dry_ring"]["look"]["k"][0] = 0

    def nonfinite_found(h):
        h["probes"]["nonfinite_lon"]["look"]["elem"][0] = 0

    def other_elem(h):
        h["want_elem"]["release"][0] = 1

    def partial_flag(h):
        h["probes"]["partial_bottom"]["look"]["partial_bottom"][0] = False

    def full_flag(h):
        h["probes"]["full_bottom"]["look"]["partial_bottom"][0] = True

    def not_raised(h):
        h["errors"]["float32_lon"] = {"raised": False, "argument": "lon"}

    def levels(h):
        h["probes"]["interfaces"]["look"]["k"][:] = 0

    def dtype(h):
        h["probes"]["release"]["look"]["dry_ring"] = h["probes"]["release"]["look"]["dry_ring"].astype(np.int64)

    def modified(h):
        h["probes"]["release"]["unmodified"] = False

    def wrong_ji(h):
        h["probes"]["release"]["look"]["j"][0] = 2

    def raised(h):
        h["probes"]["interfaces"].pop("look")
        h["probes"]["interfaces"]["error"] = {"raised": True, "type": "NotImplementedError", "message": ""}

    cases = {"accessor raised (elem check)": (raised, "elem_is_find_elements"), "accessor raised (j, i check)": (raised, "j_i_follow_elem"),
             "accessor raised (ring check)": (raised, "dry_ring_points"), "accessor raised (properties)": (raised, "contract_properties"),
             "release k": (set_k, "release_k_and_partial_follow_the_rules"), "ring partial": (ring_partial, "dry_ring_points"),
             "non-finite found": (nonfinite_found, "non_finite_and_outside_points"), "other elem": (other_elem, "elem_is_find_elements"),
             "partial flag": (partial_flag, "partial_bottom_cell"), "full flag": (full_flag, "full_bottom_cell"), "no ValueError": (not_raised, "value_errors"),
             "levels": (levels, "levels_at_interfaces_above_and_below"), "dtype": (dtype, "shapes_and_dtypes"), "modified": (modified, "contract_properties"),
             "j": (wrong_ji, "j_i_follow_elem")}
    missed = [n for n, (edit, key) in cases.items() if not planted(edit)[key]]
    assert not missed, missed
