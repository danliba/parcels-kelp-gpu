"""G6.1 temperature_no_land_value (tolerances.yaml P6.G6.1 temperature_no_land_value: abs 0, rel 0; MERGE_SPEC v1.85 TS2, TS4,
v1.93 VG1a; D-273 M4, the human's test: "larvae next to the coast and at / near the bottom, and check that no land value ever
appears, at any weight"). DRAFT (P6-T2d), not frozen.

Test subject: the CPU twin `sample_temperature` at every point of the F-T group coastal_bottom (2880 points: sub-groups
cb_floor_full, cb_thick_deep, cb_H, cb_iface, cb_edge, cb_node, cb_rule4, cb_dry_adjacent; class counts W 1692, KD1 387, KD2 300,
KD3 58, KD4 206, KD5 237), for W10 records 0 and 10 and alpha_end in {0, 0.37, 1} (bracket records 0 and 10 as the test's
input: mode A, BLEND, mode B), once on the records as read and once each with EVERY land cell of both records (k >= nlev of the
column, every level of the dry ring and of the rule-4 cells R) set to NaN, +inf, the file's _FillValue and 999.0.

COUNT OF LAND-VALUE APPEARANCES (the metric; must be 0): any bitwise difference of a poisoned result from the unpoisoned one;
any non-finite T where nlev_e >= 1; any bits other than 0x7FF8000000000000 where nlev_e = 0 or there is no element.
Also: alpha 0 equals F-T t_contract[record 0] and alpha 1 equals t_contract[record 10], bitwise; the BLEND result equals the
Python float expression of TS3 on the water values; a result is never 999.0 or the fill value.
No assert on which cases exist is hidden: the sub-group / class counts are in the failure messages.
"""
from __future__ import annotations

import numpy as np
import pytest

import p2lib
import _biolib as B

NAN_BITS = np.uint64(B.NAN64_BITS)
ALPHAS = (0.0, 0.37, 1.0)
BRACKET = (0, 10)                                        # test input: the two W10 records the twin blends


@pytest.fixture(scope="module")
def cb():
    p2lib.need(p2lib.PERU_MESH, p2lib.W10["T"], B.FT_FILE, what="derived mesh / W10 T / F-T")
    ft = B.load_ft()
    m = ft["group_name"] == "coastal_bottom"
    pts = {k: ft[k][m] for k in ("lon", "lat", "z", "nlev_e", "kelp_ok", "names", "subgroup_name", "k_kelp",
                                 "elem_j", "elem_i")}
    pts["t_contract"] = ft["t_contract"][:, m]
    pts["n"] = int(m.sum())
    return pts


def _run(cb, ta_arr, tb_arr, alpha):
    ta, tb = B.tracer(BRACKET[0], ta_arr), B.tracer(BRACKET[1], tb_arr)
    return np.asarray(B.twin_temperature(ta, tb, B.temp_scalars(BRACKET[0], BRACKET[1], alpha), cb["lon"], cb["lat"], cb["z"]))


def _appearances(cb, got, base) -> dict:
    water = (cb["nlev_e"] >= 1) & cb["kelp_ok"]
    return {
        "differs_from_unpoisoned": int((B.f64_bits(got) != B.f64_bits(base)).sum()),
        "non_finite_at_water": int((~np.isfinite(got[water])).sum()),
        "wrong_bits_without_water": int((B.f64_bits(got[~water]) != NAN_BITS).sum()),
        "is_999_or_fill": int(((got == B.LAND_999) | (got == float(B.t_fill_value()))).sum()),
    }


def test_no_land_value_coast_bottom(cb):
    """The human's test (D-273 M4), group coastal_bottom: for records 0 and 10 and alpha_end in {0, 0.37, 1}, the result on
    each of the four poisoned record pairs is bitwise equal to the result on the records as read, T is finite wherever the
    element has a water cell, the NaN constant by bits elsewhere, and never 999.0 / the fill value: the count of land-value
    appearances is 0. The unpoisoned result also equals t_contract at alpha 0 (record 0) and alpha 1 (record 10)."""
    assert cb["n"] == B.CB_N_POINTS, cb["n"]
    base_a, base_b = B.t_as_read(BRACKET[0]), B.t_as_read(BRACKET[1])
    base = {a: _run(cb, base_a, base_b, a) for a in ALPHAS}
    counts = B.class_counts(cb["names"])
    # reference of the unpoisoned result
    assert (B.f64_bits(base[0.0]) == B.f64_bits(cb["t_contract"][0])).all(), "alpha 0 != t_contract record 0; " + str(counts)
    assert (B.f64_bits(base[1.0]) == B.f64_bits(cb["t_contract"][1])).all(), "alpha 1 != t_contract record 10; " + str(counts)
    water = (cb["nlev_e"] >= 1) & cb["kelp_ok"]
    k = np.maximum(np.minimum(cb["k_kelp"], cb["nlev_e"] - 1), 0)
    j, i = np.where(water, cb["elem_j"], 0), np.where(water, cb["elem_i"], 0)
    xa = B.raw_t(BRACKET[0])[k, j, i].astype(np.float64)
    xb = B.raw_t(BRACKET[1])[k, j, i].astype(np.float64)
    ref = np.where(water, B.ts3_reference(xa, xb, 0.37, 2), np.uint64(B.NAN64_BITS).view(np.float64))
    assert (B.f64_bits(base[0.37]) == B.f64_bits(ref)).all(), "alpha 0.37 != TS3 on the water values; " + str(counts)
    # poisons
    total = {}
    for poison in B.POISONS:
        pa, pb = B.t_poisoned(BRACKET[0], poison), B.t_poisoned(BRACKET[1], poison)
        for alpha in ALPHAS:
            got = _run(cb, pa, pb, alpha)
            total[(poison, alpha)] = _appearances(cb, got, base[alpha])
    appear = {key: v for key, v in total.items() if any(v.values())}
    assert not appear, f"land-value appearances (poison, alpha): {appear}; counts per class {counts}"


@pytest.mark.parametrize("record", [0, 10])
def test_no_land_value_single_record_each_poison(cb, record):
    """Records 0 and 10 each as a single-record bracket (mode A, idx_a == idx_b): every poison gives the unpoisoned result
    bitwise at the coastal_bottom points, and that result equals F-T t_contract for the record."""
    ri = (0, 10).index(record)
    tr = B.tracer(record, B.t_as_read(record))
    sc = B.temp_scalars(record, record, 0.0)
    base = np.asarray(B.twin_temperature(tr, tr, sc, cb["lon"], cb["lat"], cb["z"]))
    assert (B.f64_bits(base) == B.f64_bits(cb["t_contract"][ri])).all(), "unpoisoned != t_contract; " + str(B.class_counts(cb["names"]))
    for poison in B.POISONS:
        tp = B.tracer(record, B.t_poisoned(record, poison))
        got = np.asarray(B.twin_temperature(tp, tp, sc, cb["lon"], cb["lat"], cb["z"]))
        assert _appearances(cb, got, base) == {"differs_from_unpoisoned": 0, "non_finite_at_water": 0,
                                               "wrong_bits_without_water": 0, "is_999_or_fill": 0}, (record, poison)


def test_no_land_value_in_every_subgroup_and_class(cb):
    """The same rule per sub-group of coastal_bottom: for each sub-group (cb_floor_full, cb_thick_deep, cb_H, cb_iface,
    cb_edge, cb_node, cb_rule4, cb_dry_adjacent), the 999.0 poison at alpha 0.37 changes no bit; every sub-group is non-empty
    (counts per sub-group reported on failure). Sub-group cb_dry_adjacent (KD4) and cb_rule4 (KD5 where found) end in the NaN
    constant."""
    base_a, base_b = B.t_as_read(BRACKET[0]), B.t_as_read(BRACKET[1])
    base = _run(cb, base_a, base_b, 0.37)
    got = _run(cb, B.t_poisoned(BRACKET[0], "999"), B.t_poisoned(BRACKET[1], "999"), 0.37)
    sub = cb["subgroup_name"]
    names = sorted(set(sub.tolist()))
    sizes = {n: int((sub == n).sum()) for n in names}
    assert set(names) >= {"cb_floor_full", "cb_thick_deep", "cb_H", "cb_iface", "cb_edge", "cb_node", "cb_rule4", "cb_dry_adjacent"}, sizes
    for n in names:
        m = sub == n
        assert (B.f64_bits(got[m]) == B.f64_bits(base[m])).all(), f"sub-group {n}: a poisoned value changed T; sizes {sizes}"
    dry = sub == "cb_dry_adjacent"
    assert (B.f64_bits(got[dry & (cb["nlev_e"] < 1)]) == NAN_BITS).all()
