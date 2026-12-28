"""G6.4 vertical random walk, constant Kz (tolerances.yaml P6.G6.4 rw_constant_zero_correction, rw_reflection,
rw_rng_keys, rw_substeps; MERGE_SPEC v1.89 RW1-RW7, KZ4 (floor), v1.83 BS13). DRAFT (P6-T2a2), not frozen.

CPU twin `bio_apply` (function level; no horizontal motion) against the independent NumPy references of _biolib.py
(SplitMix64 chain and uniforms of RW5, the Visser step of RW1 / RW2, the fold of RW6, the sub-step counts of RW4).
Growth, lethal, migration off (C1 = C2 = 0, no limits, vmax 0, stage 1 eggs unless said), constant Kz mode.

Fold reading (decided, D-276 Q3, MERGE_SPEC v1.97 RW6, aligned P6-T2f): fold(z) = z, bitwise and with no arithmetic, for
0 <= z <= H_e; outside that range the literal formula. ONE reading (_biolib.FOLD_VARIANTS); the earlier "either reading
uniformly" tolerance is gone. test_rw3_kc_zero_identity_arbitrary_z and test_rw6_in_range_z_is_returned_bitwise_unchanged
state the identity for arbitrary in-range z.

TEST INPUTS (recorded): dt 1200 s; columns deep / shelf / partial of the derived mesh (_biolib.columns()); Kc values
1.0e-3 (72 steps), 3.0e4 (reflection: displacement ~ 1.5e4 m per step), 2.0e-3 (RNG keys); sub-step counts 1, 2, 3 per
column (the array passed as kz_nsub_const), 64 for the key chain; seeds 20131001 and 2^64 - 1; step indices 0..3;
particle ids 0, 1, 2, 2^31, 2^53 + 1, 2^63 - 1, -1, -2^63 plus 56 random int64.
"""
from __future__ import annotations

from types import SimpleNamespace

import numpy as np

import parcels.gpu.bio.interfaces as bi
from parcels.gpu.rng import interfaces as rngi
import p2lib
import _biolib as B

DT = 1200.0


def _three(nper, rng, dyadic=False, nsub=(1, 2, 3)):
    """Larvae spread over the deep, shelf and partial columns: (Larvae, tracer, nsub array, H per larva, group index)."""
    cols = B.columns()
    names = ("deep", "shelf", "partial")
    field = B.empty_temp_field()
    lon, lat, z, hh, grp = [], [], [], [], []
    nsub_arr = B.const_nsub(1)
    for g, name in enumerate(names):
        j, i = cols[name]
        B.set_column_temp(field, j, i, np.full(field.shape[0], 15.0))
        H = float(B.column_depth(j, i))
        lo, la = B.elem_centre(B.elem_index(j, i))
        lon.append(np.full(nper, lo))
        lat.append(np.full(nper, la))
        zz = rng.uniform(0.0, H, nper)
        if dyadic:
            zz = np.floor(zz / 2.0 ** -10) * 2.0 ** -10
        z.append(zz)
        hh.append(np.full(nper, H))
        grp.append(np.full(nper, g))
        nsub_arr[j, i] = nsub[g]
    z, hh, grp = np.concatenate(z), np.concatenate(hh), np.concatenate(grp)
    n = len(z)
    lv = B.Larvae(np.concatenate(lon), np.concatenate(lat), z, B.make_bsoa(n, stage=1, length=1.0))
    return lv, bi.RecordTracer(0, field), nsub_arr, hh, grp, np.array(nsub)


def _st(kc, **over):
    base = dict(growth_c1_mm_per_day=0.0, growth_c2_mm_per_day_per_degc=0.0, kz_constant_m2_per_s=kc,
                length_init_mm=1.0, length_hatch_mm=2.0, length_feeding_mm=3.0)
    base.update(over)
    return B.settings(**base)


def test_rw3_kc_zero_no_mixing_z_bitwise_unchanged_72_steps():
    """P6.G6.4 rw_constant_zero_correction (bitwise): Kc = 0 -> s = 0, no mixing: z bitwise unchanged for 72 steps,
    10^4 larvae on the three columns (z on the dyadic grid so both readings of the fold agree, gap G-1)."""
    assert B.entry_is_exact("rw_constant_zero_correction")
    rng = np.random.default_rng(6206)
    lv, tracer, nsub, hh, grp, _ = _three(3334, rng, dyadic=True)
    z0 = lv.z.copy()
    run = B.Run(_st(0.0), DT, lv, tracer=tracer, nsub=nsub)
    for step in range(72):
        run.step(step)
        assert B.same_bits(lv.z, z0), f"step {step}: z changed with Kc = 0"
    assert (lv.status == B.ALIVE).all()


def test_rw3_kc_zero_identity_arbitrary_z():
    """RW3 text "Kc = 0 gives s = 0 and z_new = fold(z) = z (no mixing)" / test idea "Kc = 0: z bitwise unchanged", for
    ARBITRARY float64 z in [0, H]. RW6 (D-276 Q3) makes the fold the identity in range; an implementation that evaluates the
    literal formula for in-range z (H - (H - z) is not z when z is off the grid of ulp(H)) fails here."""
    rng = np.random.default_rng(6207)
    lv, tracer, nsub, hh, grp, _ = _three(2000, rng, dyadic=False)
    z0 = lv.z.copy()
    run = B.Run(_st(0.0), DT, lv, tracer=tracer, nsub=nsub)
    run.step(0)
    assert B.same_bits(lv.z, z0), f"{int(np.count_nonzero(lv.z != z0))} of {len(z0)} z values changed with Kc = 0"


def test_rw1_rw2_rw3_constant_kc_walk_matches_the_reference_72_steps(record_property):
    """P6.G6.4 rw_constant_zero_correction (a == 0.0, z* == z: K' = 0 exactly, so z_new = fold((z + 0.0) + R sqrt(6 Kc
    dt_s)) at every sub-step): 72 steps, 10^4 larvae, Kc = 1.0e-3, sub-step counts 1 / 2 / 3 per column, draws of RW5
    (seed 20131001, ids 0.., step_i = step); z bitwise equal to the NumPy reference after every step for one fold reading
    throughout."""
    rng = np.random.default_rng(6208)
    lv, tracer, nsub, hh, grp, nsub_g = _three(3334, rng)
    kc = 1.0e-3
    st = _st(kc)
    run = B.Run(st, DT, lv, tracer=tracer, nsub=nsub)
    ref = {v: lv.z.copy() for v in B.FOLD_VARIANTS}
    miss = {v: 0 for v in B.FOLD_VARIANTS}
    pid = lv.pid.copy()
    for step in range(72):
        run.step(step)
        for v in B.FOLD_VARIANTS:
            for g in range(3):
                sel = grp == g
                ref[v][sel] = B.walk_step(ref[v][sel], pid[sel], st.seed, step, float(hh[sel][0]), DT, int(nsub_g[g]), v,
                                          profile=None, kc=kc)
            miss[v] += int(np.count_nonzero(B.bits(lv.z) != B.bits(ref[v])))
    record_property("mismatches_by_fold_reading", miss)
    assert min(miss.values()) == 0, f"mismatches by fold reading: {miss}"
    assert (lv.z >= 0.0).all() and (lv.z <= hh).all()


def test_rw6_reflection_fold_of_large_displacements(record_property):
    """P6.G6.4 rw_reflection (bitwise): 10^6 random z over the three columns' H, Kc = 3.0e4 (displacement up to ~1.5e4 m,
    several floors / surfaces crossed in the shelf and partial columns), one sub-step: z_new bitwise equal to the Python
    fold of the unfolded position for one fold reading (outside [0, H] the literal formula is unambiguous: bitwise); the
    result lies in [0, H] exactly."""
    assert B.entry_is_exact("rw_reflection")
    rng = np.random.default_rng(6209)
    lv, tracer, nsub, hh, grp, _ = _three(333334, rng, nsub=(1, 1, 1))
    st = _st(3.0e4)
    run = B.Run(st, DT, lv, tracer=tracer, nsub=nsub)
    z0 = lv.z.copy()
    run.step(7)
    pid = lv.pid
    h = B.hash_chain(st.seed, pid, 7)
    r = B.sub_draw(h, 0)
    dts = DT / 1.0
    s = np.sqrt((6.0 * 3.0e4) * dts)
    w = (z0 + 0.0) + r * s
    ok, res = B.matches_any_variant(lv.z, lambda v: _fold_by_group(w, hh, grp, v))
    outside = (w < 0.0) | (w > hh)
    lit = _fold_by_group(w, hh, grp, "literal")
    assert B.same_bits(lv.z[outside], lit[outside]), "outside [0, H]: the literal fold (RW6) bitwise"
    record_property("fraction_outside", float(outside.mean()))
    assert ok, f"mismatches by fold reading: {res}"
    assert (lv.z >= 0.0).all() and (lv.z <= hh).all()


def test_rw6_in_range_z_is_returned_bitwise_unchanged(record_property):
    """P6.G6.4 rw_reflection, added row text (RW6 / D-276 Q3): every in-range z (0, H, the floats next to H and 0 and 10^6 random z in
    [0, H] off H's ulp grid) is returned bitwise unchanged. Observed through the CPU twin with Kc = 0 (s = 0, so z_new = fold(z + 0.0)
    must be z; z = -0.0 is left out because z + 0.0 turns it into +0.0 before the fold). Out-of-range z keeps the old formula (the
    large-displacement test above)."""
    assert B.entry_is_exact("rw_reflection")
    rng = np.random.default_rng(6291)
    lv, tracer, nsub, hh, grp, _ = _three(333334, rng, nsub=(1, 1, 1))
    for g in range(3):
        idx = np.nonzero(grp == g)[0]
        H = float(hh[idx[0]])
        special = np.array([0.0, H, np.nextafter(H, 0.0), np.nextafter(0.0, 1.0), 0.5 * H, np.nextafter(0.5 * H, 0.0)])
        lv.z[idx[: len(special)]] = special
    z0 = lv.z.copy()
    assert ((z0 >= 0.0) & (z0 <= hh)).all()
    off_grid = int(np.count_nonzero((hh - (hh - z0)) != z0))
    assert off_grid > 1000, "the sample must contain z that the literal formula would change"
    B.Run(_st(0.0), DT, lv, tracer=tracer, nsub=nsub).step(3)
    record_property("in_range_z_not_reproduced_by_the_literal_formula", off_grid)
    assert B.same_bits(lv.z, z0), f"{int(np.count_nonzero(B.bits(lv.z) != B.bits(z0)))} in-range z values changed"


def _fold_by_group(w, hh, grp, variant):
    out = np.empty_like(w)
    for g in np.unique(grp):
        sel = grp == g
        out[sel] = B.fold(w[sel], float(hh[sel][0]), variant)
    return out


def test_rw5_key_chain_4_steps_x_64_substeps_and_slot_independence(record_property):
    """P6.G6.4 rw_rng_keys (bitwise): h = G1 chain of (seed, 0, particle_id, step_i, 16), h_j = sm(h ^ j), u = u1 of h_j,
    R_j = 2u - 1 in (-1, 1): 64 sub-steps (kz_nsub 64), 4 steps (step_i 0..3), 64 ids (special values incl. negative ones
    cast to uint64) and two seeds (20131001, 2^64 - 1); z after each step equals the NumPy reference chain started from the
    step's own start z (one fold reading per step). The same ids at permuted slots / list order give the same z per id
    (RW5: the draws depend on the id and step only). BS13: component 16 differs from components 0 and 1."""
    assert B.entry_is_exact("rw_rng_keys")
    j, i = B.columns()["deep"]
    H = float(B.column_depth(j, i))
    ids = np.array([0, 1, 2, 2 ** 31, 2 ** 53 + 1, 2 ** 63 - 1, -1, -(2 ** 63)] +
                   list(np.random.default_rng(6210).integers(-(2 ** 63), 2 ** 63 - 1, 56)), np.int64)
    n = len(ids)
    z_start = np.full(n, 3000.0)
    # the Python chain equals the public hash (precondition of the reference)
    keys = np.stack([np.full(n, 20131001, np.uint64), np.zeros(n, np.uint64), ids.astype(np.uint64),
                     np.full(n, 3, np.uint64), np.full(n, 16, np.uint64)], axis=1)
    assert np.array_equal(B.hash_chain(20131001, ids, 3), rngi.rng_hash(keys)), "test reference chain != KELP hash"
    nsub = B.const_nsub(64)
    for seed in (20131001, 2 ** 64 - 1):
        st = _st(2.0e-3, seed=seed)
        field = B.empty_temp_field()
        B.set_column_temp(field, j, i, np.full(field.shape[0], 15.0))
        tr = bi.RecordTracer(0, field)
        lon, lat = B.elem_centre(B.elem_index(j, i))

        def fresh(order, slots):
            lv = B.Larvae(np.full(n, lon), np.full(n, lat), z_start[order], B.make_bsoa(n, stage=1), pid=ids[order])
            lv.slots = slots
            return lv

        lv1 = fresh(np.arange(n), np.arange(n, dtype=np.int64))
        perm = np.random.default_rng(6211).permutation(n)
        lv2 = fresh(perm, np.random.default_rng(6212).permutation(n).astype(np.int64))
        r1 = B.Run(st, DT, lv1, tracer=tr, nsub=nsub)
        r2 = B.Run(st, DT, lv2, tracer=tr, nsub=nsub)
        for step in range(4):
            prev = lv1.z.copy()
            r1.step(step)
            r2.step(step)
            ok, res = B.matches_any_variant(
                lv1.z, lambda v: B.walk_step(prev, ids, seed, step, H, DT, 64, v, profile=None, kc=2.0e-3))
            assert ok, f"seed {seed} step {step}: mismatches by fold reading {res}"
            inv = np.empty(n, np.int64)
            inv[perm] = np.arange(n)
            assert B.same_bits(lv2.z[inv], lv1.z), f"seed {seed} step {step}: permuted run differs per id"
        record_property(f"seed_{seed}_moved", int(np.count_nonzero(lv1.z != z_start)))
    for step in range(4):
        h = B.hash_chain(20131001, ids, step, 16)
        assert not np.array_equal(h, B.hash_chain(20131001, ids, step, 0))
        assert not np.array_equal(h, B.hash_chain(20131001, ids, step, 1))
        for jj in range(64):
            r = B.sub_draw(h, jj)
            assert (r > -1.0).all() and (r < 1.0).all()


def test_rw7_living_stages_1_to_3_mix_dead_larvae_do_not():
    """RW7: stages 1, 2 and 3 move with Kc > 0 (a stage-1 larva moves); stage 0 does not (z bitwise)."""
    j, i = B.columns()["deep"]
    z = np.full(4, 3000.0)
    lv = B.Larvae.in_column(j, i, z, B.make_bsoa(4, stage=np.array([1, 2, 3, 0]), length=5.0))
    field = B.empty_temp_field()
    B.set_column_temp(field, j, i, np.full(field.shape[0], 15.0))
    run = B.Run(_st(1.0e-2, length_hatch_mm=2.0, length_feeding_mm=3.0), DT, lv, tracer=bi.RecordTracer(0, field))
    run.step(0)
    assert (lv.z[:3] != 3000.0).all() and lv.z[3] == 3000.0


def _kz_curved_cases():
    p2lib.need(B.KZ_DIR / "kz_expected_curved.npy", what="F-KZ fixture")
    return [np.asarray(B.expected_clean("curved", r), np.float32) for r in (0, 1)]


def _compare_substeps(kz, c_curv, c_jump, n_max):
    n, capped = bi.kz_substeps(kz, B.mesh(), DT, c_curv, c_jump, n_max)
    nref, cref = B.substeps_reference(kz, DT, c_curv, c_jump, n_max)
    assert n.dtype == np.int32 and n.shape == nref.shape
    assert np.array_equal(n, nref), f"{int(np.count_nonzero(n != nref))} columns differ from the RW4 reference"
    assert int(capped) == cref
    return n, int(capped)


def test_rw4_substeps_curved_records_exact_integers(record_property):
    """P6.G6.4 rw_substeps (exact integers): `kz_substeps` on the cleaned F-KZ curved records vs the RW4 reference on every
    column. c_curv = 0.5, c_jump 1e9 (curvature term only), n_max 16: n > 1 where |K''| is large, 1 elsewhere; with c_jump
    0.5 and n_max 3 (jump term active, many capped columns): counts equal; dry columns n = 1."""
    assert B.entry_is_exact("rw_substeps")
    for rec, kz in enumerate(_kz_curved_cases()):
        n, capped = _compare_substeps(kz, 0.5, 1.0e9, 16)
        assert int(n.max()) > 1 and int(n.min()) == 1, "strong curvature must give n > 1 somewhere and 1 elsewhere"
        record_property(f"rec{rec}_max_n_curv_only", int(n.max()))
        n2, capped2 = _compare_substeps(kz, 0.5, 0.5, 3)
        assert capped2 > 0 and int(n2.max()) == 3
        record_property(f"rec{rec}_capped_columns_nmax3", capped2)
        assert (n2[B.mesh().nlev == 0] == 1).all()


def _scalar_n(zwc, kc, abs_dt, c_curv, c_jump, n_max):
    """RW4 read literally, one column, plain Python floats (float64, each operation rounded once in the order written, no fused
    multiply-add): zwc the W depths z_w[0..nlev] (z_w[nlev] = H_e), kc the K_k at them (K_nlev = 0.0)."""
    import math
    nl = len(zwc) - 1
    dz = [zwc[k + 1] - zwc[k] for k in range(nl)]
    s = [(kc[k + 1] - kc[k]) / dz[k] for k in range(nl)]
    kpp = [(s[k] - s[k - 1]) / (0.5 * (dz[k - 1] + dz[k])) for k in range(1, nl)]          # interior W points only
    inf = math.inf
    m = max((abs(x) for x in kpp), default=0.0)
    t_curv = c_curv / m if m > 0.0 else inf
    jumps = [(dz[k] * dz[k]) / max(kc[k], kc[k + 1]) if max(kc[k], kc[k + 1]) > 0.0 else inf for k in range(nl)]
    t_jump = c_jump * min(jumps)
    t = min(t_curv, t_jump)
    if math.isinf(t):
        return 1
    return min(n_max, max(1, math.ceil(abs_dt / t)))


def test_rw4_substeps_equal_the_literal_float64_scalar_reading(record_property):
    """RW4 "read literally" (confirmed 2026-12-17, P6-T1g, D-276 Q5): the sub-step count of a sample of columns (shelf, deep, partial,
    every nlev = 1 column up to 20, and 400 random wet columns) of the cleaned F-KZ curved records computed with plain Python float64
    scalars (K'' at the interior W points only, K_nlev = 0.0 (file mode), z_w[nlev] = H_e, no K'' at k = 0 or the floor point, n = 1 where
    dt_max is +inf) equals `kz_substeps` exactly, for two settings (c_curv 0.025 / c_jump 0.5 / n_max 256 and c_curv 0.5 / c_jump 1e9 /
    n_max 16). The mesh has no one-level column, so the one-level case is checked on a small synthetic mesh object (the fields
    `kz_substeps` reads: nlev, zw, e3b, e3t) against the same reference for both settings; the record holds 7.0 below the floor,
    which KZ4 does not read (changed 2026-12-28, P6-T2s, D-309 R2)."""
    m = B.mesh()
    cols = B.columns()
    wet = np.argwhere(m.nlev > 0)
    one = np.argwhere(m.nlev == 1)[:20]
    rng = np.random.default_rng(6292)
    pick = wet[rng.choice(len(wet), 400, replace=False)]
    sample = [tuple(int(v) for v in cols[n]) for n in ("deep", "shelf", "partial")] + [tuple(int(v) for v in x) for x in one] + \
             [tuple(int(v) for v in x) for x in pick]
    checked = 0
    settings = ((0.025, 0.5, 256), (0.5, 1.0e9, 16))
    for rec, kz in enumerate(_kz_curved_cases()):
        for c_curv, c_jump, n_max in settings:
            n, _ = bi.kz_substeps(kz, m, DT, c_curv, c_jump, n_max)
            for j, i in sample:
                nl = int(m.nlev[j, i])
                H = float(m.zw[nl - 1] + m.e3b[j, i])
                zwc = [float(m.zw[k]) for k in range(nl)] + [H]
                kc = [float(np.float32(kz[k, j, i])) for k in range(nl)] + [0.0]
                want = _scalar_n(zwc, kc, DT, c_curv, c_jump, n_max)
                assert int(n[j, i]) == want, f"record {rec} column ({j}, {i}) nlev {nl}: kz_substeps {int(n[j, i])} != literal reading {want}"
                checked += 1
    # one level: no interior W point (curvature term +inf), one jump term over the layer [0, H_e] with K_1 = 0.0 (KZ4)
    zw = np.array([0.0, 5.0, 10.0, 15.0])
    nlev = np.array([[1, 1, 1, 1, 0]], np.int32)                    # three wet one-level profiles, a capped one, a dry one
    e3b = np.array([[2.0, 4.5, 3.0, 1.0, 0.0]])                     # H_e = zw[0] + e3b
    synth = SimpleNamespace(nlev=nlev, zw=zw, e3b=e3b, e3t=np.full((3, 1, 5), 5.0))
    kz1 = np.full((3, 1, 5), 7.0, np.float32)
    kz1[0, 0] = (0.125, 0.0625, 0.0, 5.0, 0.0)                     # exact in float32 (no rounding at ceil)
    expected = {settings[0]: [75, 8, 1, 256, 1], settings[1]: [1, 1, 1, 1, 1]}
    for c_curv, c_jump, n_max in settings:
        n, _ = bi.kz_substeps(kz1, synth, DT, c_curv, c_jump, n_max)
        assert n.shape == nlev.shape
        for i in range(nlev.shape[1]):
            if nlev[0, i] == 0:
                want = 1
            else:
                want = _scalar_n([float(zw[0]), float(zw[0] + e3b[0, i])], [float(kz1[0, 0, i]), 0.0], DT, c_curv, c_jump, n_max)
            assert want == expected[(c_curv, c_jump, n_max)][i], f"reference on the synthetic column {i}: {want}"
            assert int(n[0, i]) == want, f"one-level column {i}: kz_substeps {int(n[0, i])} != literal reading {want}"
    record_property("columns_checked", checked)


def test_rw4_substeps_synthetic_profiles_and_constant_mode(record_property):
    """RW4 on synthetic profiles: (a) a (K, ny, nx) record with K = 1e-3 + 4e-2 * exp(-((z - 40) / 3)^2) of strong curvature
    at every wet W point; (b) a linear profile (K'' = 0 inside, the floor drop K_nlev = 0 gives the only curvature and jump
    terms); (c) constant mode (Kc at every W point, the floor included: RW3, D-309 R1), Kc = 1e-3 (K'' = 0, jump term only:
    n > 1 in the thin top layers) and Kc = 0 (every
    denominator zero: n = 1, capped 0). Exact integers vs the reference."""
    m = B.mesh()
    zw = m.zw[:-1][:, None, None] * np.ones(m.e3t.shape)
    wet = np.arange(m.e3t.shape[0])[:, None, None] < m.nlev[None]
    kz_a = np.where(wet, 1.0e-3 + 4.0e-2 * np.exp(-(((zw - 40.0) / 3.0) ** 2)), 0.0).astype(np.float32)
    n, c = _compare_substeps(kz_a, 1.0, 0.5, 64)
    assert int(n.max()) > 1
    kz_b = np.where(wet, 1.0e-4 + 1.0e-5 * zw, 0.0).astype(np.float32)
    _compare_substeps(kz_b, 1.0, 0.5, 64)
    n3, c3 = _compare_substeps(1.0e-3, 1.0, 0.5, 64)
    assert int(n3.max()) > 1
    n0, c0 = _compare_substeps(0.0, 1.0, 0.5, 64)
    assert int(n0.max()) == 1 and c0 == 0
    record_property("constant_mode_max_n", int(n3.max()))
