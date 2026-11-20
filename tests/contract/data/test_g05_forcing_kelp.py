"""G0.5 forcing_kelp (tolerances.yaml P0.G0.5): u, v, temp, salt as returned by KELP's NemoReader on the W10 crop (peru) or the
piece forcing vs the RAW month files at forcing-local (jc + ys - 1117, ic + xs - 2125), same record and level.
Exact (abs = rel = 0), nan_rule of the contract. Sampled subsets edges, coast, partial_bottom, interior, rule4
(p0lib.sample_points, RNG seed 20131001). SKIPs while the derived data are absent."""
import numpy as np
import pytest

import p0lib
from p0lib import RAW_FORCING, gather, jsonable_sample, raw_forcing_origin

VARS = {"u": "vozocrtx", "v": "vomecrty", "t": "votemper", "s": "vosaline"}
SUBSETS = ["edges", "coast", "partial_bottom", "interior", "rule4"]


@pytest.fixture(scope="module")
def raw_vals(crop, kelp_forcing):
    y0, x0 = raw_forcing_origin()
    kf = kelp_forcing
    return {v: gather(RAW_FORCING[name], name, kf["rec"], kf["k"], kf["j"], kf["i"], crop.ys - y0, crop.xs - x0)
            for v, name in VARS.items()}


@pytest.mark.parametrize("subset", SUBSETS)
def test_forcing_kelp_vs_raw(subset, crop, kelp_forcing, raw_vals, record_property):
    kf = kelp_forcing
    lo, hi = kf["bounds"][subset]
    sl = slice(lo, hi)
    rec, k, j, i = (kf[n][sl] for n in ("rec", "k", "j", "i"))
    if subset == "rule4" and len(crop.R) == 0:
        pytest.skip("this dataset's crop does not reach the last forcing column: no rule-4 cells (E is empty)")
    assert len(rec) > 0, f"subset {subset} is empty"
    kind = kf["samples"]["_rule4_kind"] if subset == "rule4" else None
    levU, levV, levT = crop.levels("U", "der"), crop.levels("V", "der"), crop.levels("T", "der")
    el = crop.element()
    record_property("subset", subset)
    record_property("n_points", int(len(rec)))
    record_property("sample_indices_rec_k_j_i", jsonable_sample({subset: kf["samples"][subset]})[subset])
    failures = []
    for v in "uvts":
        if kind is not None and v in "ts":
            sel = kind == 0
        elif kind is not None:
            sel = kind == ("uv".index(v) + 1)
        else:
            sel = np.ones(len(rec), bool)
        r, kk, jj, ii = rec[sel], k[sel], j[sel], i[sel]
        got = kf["vals"][v][sl][sel].astype(np.float64)
        raw = raw_vals[v][sl][sel].astype(np.float64)
        if v in "uv":
            wet = kk < (levU if v == "u" else levV)[jj, ii]
            expect = np.where(wet, raw, 0.0)
            bad_nan_wet = wet & np.isnan(raw)
            zeroed_finite = int((~wet & np.isfinite(raw)).sum())
        else:
            wet = (kk < levT[jj, ii]) & el[jj, ii]
            expect = np.where(wet, raw, np.nan)
            bad_nan_wet = wet & np.isnan(raw)
            zeroed_finite = int((~wet & np.isfinite(raw)).sum())
        # a raw NaN at a derived wet point is a failure; KELP must return finite values for u/v, NaN for T/S on land
        ok = (got == expect) | (np.isnan(got) & np.isnan(expect))
        ok &= ~bad_nan_wet
        d = np.abs(got - expect)
        record_property(f"{v}.n_compared", int(sel.sum()))
        record_property(f"{v}.n_fail", int((~ok).sum()))
        record_property(f"{v}.max_abs_diff", float(np.nanmax(d)) if d.size and np.isfinite(d).any() else 0.0)
        record_property(f"{v}.median_abs_diff", float(np.nanmedian(d)) if d.size and np.isfinite(d).any() else 0.0)
        record_property(f"{v}.n_raw_finite_masked_by_derived_mesh", zeroed_finite)
        record_property(f"{v}.n_wet", int(wet.sum()))
        if (~ok).any():
            b = np.nonzero(~ok)[0][:3]
            failures.append(f"{v}: {int((~ok).sum())} of {len(ok)} differ, e.g. (rec,k,j,i)="
                            f"{[(int(r[q]), int(kk[q]), int(jj[q]), int(ii[q])) for q in b]} "
                            f"got {got[b].tolist()} expected {expect[b].tolist()} raw {raw[b].tolist()}")
    assert not failures, "; ".join(failures)
    if subset == "rule4" and len(crop.R):
        assert (kind == 0).any() and (kind == 1).any() and (kind == 2).any(), "rule-4 sets E_T, E_U, E_V must be non-empty"


def test_forcing_kelp_rule4_masked_values(crop_peru, kelp_forcing, raw_vals, record_property):
    """On E_U / E_V the raw value is finite and KELP returns 0.0; on E_T raw is finite and KELP returns NaN."""
    kf = kelp_forcing
    lo, hi = kf["bounds"]["rule4"]
    sl = slice(lo, hi)
    kind = kf["samples"]["_rule4_kind"]
    for v, kd in (("u", 1), ("v", 2), ("t", 0), ("s", 0)):
        sel = kind == kd
        raw = raw_vals[v][sl][sel]
        got = kf["vals"][v][sl][sel]
        assert sel.any()
        assert np.isfinite(raw).all(), f"{v}: raw must be finite on the rule-4 points (forcing is not modified by rule 4)"
        if v in "uv":
            assert (got == 0.0).all(), f"{v}: KELP must return 0.0 on the rule-4 faces"
        else:
            assert np.isnan(got).all(), f"{v}: KELP must return NaN on the rule-4 T points"
        record_property(f"{v}.n_rule4_points", int(sel.sum()))
