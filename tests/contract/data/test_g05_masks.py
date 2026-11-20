"""G0.5 mask_consistency (tolerances.yaml P0.G0.5): NaN pattern of the raw forcing vs the masks derived from the raw and from the
derived mbathy. Expected mismatch set between the raw finite pattern and the DERIVED masks is exactly E = E_T + E_U + E_V
(the rule-4 points); never widened. Record 0 over all crop cells and levels; record 10 on the edge lines and the last two
columns (where all of E lives). Counts and the R list are reported. SKIPs while derived data are absent."""
import json

import numpy as np
import pytest

from p0lib import decode_fill, DERIVED, GRID_OF, KRNG, RAW_FORCING, nc, raw_forcing_origin, require


def raw_finite(crop, name, rec):
    y0, x0 = raw_forcing_origin()
    with nc(RAW_FORCING[name]) as d:
        a = decode_fill(d[name][rec, :, crop.ys - y0:crop.ye - y0 + 1, crop.xs - x0:crop.xe - x0 + 1], d[name])
    return np.isfinite(a)


def mask_of(level, shape_kjl=None):
    return np.arange(KRNG)[:, None, None] < level[None]


def e_mask(crop):
    E = crop.E_points()
    out = {}
    for w in "TUV":
        m = np.zeros((KRNG, crop.ny, crop.nx), bool)
        p = E[w]
        m[p[:, 0], p[:, 1], p[:, 2]] = True
        out[w] = m
    return out


NAMES = {"T": "votemper", "U": "vozocrtx", "V": "vomecrty"}


def test_raw_consistency_and_derived_mismatch_is_exactly_E(crop, record_property):
    c = crop
    require(c.mesh_path)
    E = e_mask(c)
    nE = {w: int(E[w].sum()) for w in "TUV"}
    record_property("E_T", nE["T"]); record_property("E_U", nE["U"]); record_property("E_V", nE["V"])
    record_property("R_columns_from_raw_zgr", [int(j) for j in c.R])
    fails = []
    for w in "TUV":
        fin = raw_finite(c, NAMES[w], 0)
        m_raw, m_der = mask_of(c.levels(w, "raw")), mask_of(c.levels(w, "der"))
        n_raw = int((fin != m_raw).sum())                       # (1) raw consistency, expected 0
        M = fin != m_der                                        # (2) derived mismatch set
        out_of_E = int((M & ~E[w]).sum())
        E_not_M = int((E[w] & ~M).sum())
        sub = int((m_der & ~m_raw).sum())                       # (3) derived <= raw
        record_property(f"{w}.raw_mismatch", n_raw)
        record_property(f"{w}.M_outside_E", out_of_E)
        record_property(f"{w}.E_outside_M", E_not_M)
        record_property(f"{w}.derived_wet_not_raw_wet", sub)
        record_property(f"{w}.n_wet_raw", int(m_raw.sum()))
        if n_raw or out_of_E or E_not_M or sub:
            fails.append(f"{w}: raw mismatch {n_raw}, M outside E {out_of_E}, E outside M {E_not_M}, derived wet but raw land {sub}")
    assert not fails, "; ".join(fails)


def test_derived_tmask_columns_and_R_vs_provenance(crop, record_property):
    c = crop
    require(c.mesh_path)
    tm = c.mv("tmask").astype(bool)
    assert np.array_equal(tm, mask_of(c.mbathy)), "mesh tmask != (k < mbathy)"
    raw_t = mask_of(c.lev_t_raw)
    assert not (tm & ~raw_t).any(), "derived tmask wet where raw tmask is land"
    cols = np.argwhere((raw_t != tm).any(axis=0))
    assert sorted(map(tuple, cols.tolist())) == sorted((int(j), c.nx - 1) for j in c.R), \
        "columns where derived and raw T masks differ are not exactly R"
    if c.last_col_is_forcing_edge:
        prov = json.loads((DERIVED / "PROVENANCE.json").read_text()) if (DERIVED / "PROVENANCE.json").exists() else None
        if prov is None:
            pytest.skip("PROVENANCE.json not present yet")
        landed = {(int(e["j0"]) - c.ys, int(e["i0"]) - c.xs) for e in prov["crop_rule4_landed"]}
        assert landed == {(int(j), c.nx - 1) for j in c.R}, "R in PROVENANCE.json != R from the raw zgr"
        record_property("R_list", prov["crop_rule4_landed"])


def test_record10_edges_and_rule4(crop, record_property):
    c = crop
    require(c.mesh_path)
    if c.nrec <= 10:
        pytest.skip("dataset has fewer than 11 records (piece): record 10 is checked on the Peru crop")
    jc0, ic0 = c.edge_lines()
    cells = np.zeros((c.ny, c.nx), bool)
    cells[[0, 1, c.ny - 1], :] = True
    cells[:, [0, 1, c.nx - 2, c.nx - 1]] = True
    cells[jc0, :] = True
    cells[:, ic0] = True
    E = e_mask(c)
    fails = []
    for w in "TUV":
        fin = raw_finite(c, NAMES[w], 10)
        M = fin != mask_of(c.levels(w, "der"))
        outside = int((M & ~E[w] & cells[None]).sum())
        e_not_m = int((E[w] & ~M).sum())
        record_property(f"{w}.rec10_M_outside_E_on_edges", outside)
        record_property(f"{w}.rec10_E_outside_M", e_not_m)
        if outside or e_not_m:
            fails.append(f"{w}: record 10 mismatch outside E {outside}, E outside M {e_not_m}")
    assert not fails, "; ".join(fails)
