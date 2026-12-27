"""The biology function B, one plain-Python source for the CPU twin and the device (MERGE_SPEC v1.82 MB1-MB5, v1.83 BS2,
BS8, BS9, v1.85 TS2-TS4, v1.86 GR1-GR5, v1.87 LT1-LT5; D-267 GR; DV1-DV6, v1.89 RW1-RW7, KZ4-KZ6).

This module holds SOURCE ONLY: plain functions with no decorator and no import of numba, ``numba.cuda`` or
``parcels.gpu.cuda`` (v1.53 CX1). Two builders compile the same code objects over their own globals:

- ``parcels.gpu.bio._bio`` with Numba CPU ``@njit(cache=True)`` (fastmath off, no ``parallel``), the helpers below mapped
  to njit functions of plain float64 operators (``add(a, b)`` is ``a + b``);
- ``parcels.gpu.cuda.bio._biodev`` with ``cuda.jit(device=True, fastmath=False, lto=False, cache=True)``, the helpers
  mapped to the ``_rn`` round-to-nearest functions of ``parcels.gpu.cuda`` (FK10).

So the order of every float64 operation is written once, here, and CPU and device cannot differ in it (MB5). Names the
source expects in its globals (the builders supply them): ``add, sub, mul, div, sqrt`` (one IEEE float64 operation each),
``fabs, fmod`` (exact), ``np_max`` (NumPy ``np.maximum``'s result, FK7), ``u64`` (integer -> uint64), ``f32`` (the one
float64 -> float32 narrowing, MB3: ``cvt.rn.f32.f64``, round to nearest even), ``sm64`` (SplitMix64 round), ``rng_hash5``
(the keyed chain of v1.15 G1) and ``rng_u1`` (G3's u1 of a hash, exact). The constants below are read as globals too.

No transcendental function appears (MB4). Floats are float64 from first use; stored float32 T is widened exactly by
``float(x)`` (MB3).

Day or night is ``day_flag`` in clock mode (SN5) and, when ``day_flag`` is -1 (astronomical mode), SN3's test of
``t_end`` against the host sun table of SN2 (``_is_day``; no trigonometry here, SN4).

Vertical random walk (RW1-RW7): constant Kz mode (``kz_mode`` 0, K' = 0.0 exactly, RW3) and file mode (``kz_mode`` 1,
``_walk_kz``: KZ6's time blend, KZ4 / KZ5's piecewise-linear K on the end element's column, RW1 / RW2's operation
order). The sub-step counts (RW4) are host arrays; file mode takes the larger of the two bracket records'. ``kz_a`` /
``kz_b`` are the cleaned float32 (K, ny, nx) records flattened in C order (index k * ny * nx + j * nx + i).
"""
import struct

import numpy as np

# status codes (MERGE_SPEC v1.12, v1.83 BS5): ALIVE 1, OUTSIDE 3, DEAD 5; cause codes (BS3)
DEAD = 5
CAUSE_LETHAL = 1
CAUSE_BEACHED = 2

#: TS4's failure-state T: the float64 quiet NaN 0x7FF8000000000000, a constant (never produced by arithmetic).
NAN64 = struct.unpack("<d", struct.pack("<Q", 0x7FF8000000000000))[0]
#: BS8 (4) / BO8: the float32 NaN constant 0x7FC00000 of bio_temperature after a failure-state step (a store).
NAN32 = np.uint32(0x7FC00000).view(np.float32)

#: c_r = 2 / r with r = 1/3 (RW2, OPEN-P6-10 (a)): a property of the distribution.
RW_C_R = 6.0
#: RNG component of the vertical random walk (BS13, RW5).
COMP_RW = 16


def _fold(z, H):
    """RW6: z itself, with no arithmetic, if 0.0 <= z <= H; else H - abs(m - H), m = fmod(abs(z), 2 H); H = 0 -> 0.0."""
    if z >= 0.0 and z <= H:
        return z
    if H == 0.0:
        return 0.0
    m = fmod(fabs(z), mul(2.0, H))
    return sub(H, fabs(sub(m, H)))


def _sample_t(e, z, elem_ji, nlev_e, nx, zw, temp_a, temp_b, mode_end, alpha_end, beta_end):
    """TS2-TS4 (water cells only): (T, water). The end element ``e`` (-1: none) with nlev_e >= 1 is a water element and
    the cell (k_e, j_e, i_e), k_e = clip(count(zw <= z) - 1, 0, nlev_e - 1), is read (widened exactly) from the record(s)
    of TS3's mode: A -> temp_a, B -> temp_b (the other is not read), BLEND -> rn(rn(beta * x_A) + rn(alpha * x_B)).
    No water cell: (NaN64, 0), no level index formed and no ``temp`` element read."""
    if e < 0:
        return NAN64, 0
    nl = int(nlev_e[e])
    if nl < 1:
        return NAN64, 0
    cnt = 0
    for t in range(zw.shape[0]):
        if zw[t] <= z:
            cnt += 1
    k = cnt - 1
    if k < 0:
        k = 0
    if k > nl - 1:
        k = nl - 1
    j = elem_ji[e, 0]
    i = elem_ji[e, 1]
    if mode_end == 0:
        T = float(temp_a[k, j, i])
    elif mode_end == 1:
        T = float(temp_b[k, j, i])
    else:
        xa = float(temp_a[k, j, i])
        xb = float(temp_b[k, j, i])
        T = add(mul(beta_end, xa), mul(alpha_end, xb))
    return T, 1


def _is_day(e, t_end, elem_ji, nx, sunrise, sunset):
    """SN3: 1 if sr_k <= t_end < ss_k for one of the three solar days k = d - 1, d, d + 1 of the end element's T cell
    (float64 compares, no arithmetic), else 0 (night; also without an element). ``sunrise`` / ``sunset`` are the
    (3, ny, nx) arrays of SN2 flattened in C order; a dry cell holds NaN, which compares false."""
    if e < 0:
        return 0
    cells = sunrise.shape[0] // 3
    q = elem_ji[e, 0] * nx + elem_ji[e, 1]
    for k in range(3):
        if sunrise[q] <= t_end and t_end < sunset[q]:
            return 1
        q += cells
    return 0


def _kz_level(q, kz_a, kz_b, mode_end, alpha_end, beta_end):
    """KZ6: K at one W point (flat index ``q``), blended by TS3's mode before any z interpolation: A -> record a, B ->
    record b (the other is not read), BLEND -> rn(rn(beta * x_A) + rn(alpha * x_B)); float32 widened exactly (MB3)."""
    if mode_end == 0:
        return float(kz_a[q])
    if mode_end == 1:
        return float(kz_b[q])
    xa = float(kz_a[q])
    xb = float(kz_b[q])
    return add(mul(beta_end, xa), mul(alpha_end, xb))


def _kz_layer(z, nl, q, cells, H, zw, kz_a, kz_b, mode_end, alpha_end, beta_end):
    """KZ4 / KZ5 at depth ``z`` in a column of ``nl`` >= 1 wet levels (flat horizontal index ``q``, ``cells`` = ny * nx):
    (K_l, z_w[l], K'_l) of the layer l = clip(count(z_w <= z) - 1, 0, nl - 1), K'_l = rn(rn(K_{l+1} - K_l) /
    rn(z_w[l+1] - z_w[l])). The column's W points are zw[k] for k < nl and the true floor H at k = nl, where K = 0.0."""
    lo = 0                                             # the last k in [0, nl - 1] with zw[k] <= z (integer bisection)
    hi = nl - 1
    while lo < hi:
        mid = (lo + hi + 1) >> 1
        if zw[mid] <= z:
            lo = mid
        else:
            hi = mid - 1
    zl = zw[lo]
    if lo + 1 < nl:
        zr = zw[lo + 1]
        kr = _kz_level(q + (lo + 1) * cells, kz_a, kz_b, mode_end, alpha_end, beta_end)
    else:                                              # the floor point: not in the file, K = 0.0 (KZ4)
        zr = H
        kr = 0.0
    kl = _kz_level(q + lo * cells, kz_a, kz_b, mode_end, alpha_end, beta_end)
    return kl, zl, div(sub(kr, kl), sub(zr, zl))


def _walk_kz(z, H, nl, q, cells, zw, kz_a, kz_b, mode_end, alpha_end, beta_end, n, h, dts):
    """RW1 / RW2 in Kz file mode: ``n`` sub-steps of ``dts`` s from depth ``z``, each a = rn(K'(z) dts), z* = fold(rn(z +
    rn(0.5 a))), q = rn(rn(6 K(z*)) dts), z = fold(rn(rn(z + a) + rn(R_j sqrt(q)))), R_j of RW5 from the step hash ``h``.
    K* >= 0 is RW2's statement; next to the floor the rounded K_l + (z - z_l) K'_l can be one rounding error below 0
    (K_{l+1} = 0.0), which would give sqrt(negative) = NaN, so a negative K* is taken as 0.0."""
    for j in range(n):
        kl, zl, kp = _kz_layer(z, nl, q, cells, H, zw, kz_a, kz_b, mode_end, alpha_end, beta_end)
        a = mul(kp, dts)
        zs = _fold(add(z, mul(0.5, a)), H)
        kl_s, zl_s, kp_s = _kz_layer(zs, nl, q, cells, H, zw, kz_a, kz_b, mode_end, alpha_end, beta_end)
        kstar = add(kl_s, mul(sub(zs, zl_s), kp_s))
        if kstar < 0.0:
            kstar = 0.0
        s = sqrt(mul(mul(RW_C_R, kstar), dts))
        hj = sm64(h ^ u64(j))                          # RW5
        rj = sub(mul(2.0, rng_u1(hj)), 1.0)
        z = _fold(add(add(z, a), mul(rj, s)), H)
    return z


def _bio_b(slot, pid, step_i, z, status, reason, e,
           elem_ji, nlev_e, nx, zw, e3b_f, temp_a, temp_b, mode_end, alpha_end, beta_end,
           bio_stage, bio_cause, bio_age, bio_ssteps, bio_length, bio_out, bio_temp,
           lethal_bounds, lethal_cold, lethal_warm, mig_bounds, day_depth, night_depth, kz_nsub, kz_nsub_b, kz_a, kz_b,
           sunrise, sunset,
           dt_days, d_steps, dz_max, c1, c2, tthres, hatch, feeding, beaching, lethal_mode, mig_mode, day_flag, t_end,
           kz_mode, kz_const, abs_dt, seed, nlb, nmb):
    """B for one particle (BS8): returns (z, kelp_status, failure_reason, failed) with failed 1 in TS4's failure state.
    Writes the biology columns of ``slot``. ``e`` is the end element (TS6; -1 none)."""
    stage = int(bio_stage[slot])
    zo = z
    so = int(status)
    ro = int(reason)
    if stage <= 0 or stage == 4:                       # BS2: the early exit changes nothing
        return zo, so, ro, 0
    age = int(bio_age[slot]) + 1                       # BS8 (2)
    bio_age[slot] = age
    ssteps = int(bio_ssteps[slot]) + 1
    bio_ssteps[slot] = ssteps
    nl = 0
    if e >= 0:
        nl = int(nlev_e[e])
    if beaching != 0 and e >= 0 and nl == 0:           # BS9: a dry element (LT5-style death, KELP code DEAD)
        bio_stage[slot] = 0
        bio_cause[slot] = CAUSE_BEACHED
        return zo, DEAD, ro, 0
    T, water = _sample_t(e, zo, elem_ji, nlev_e, nx, zw, temp_a, temp_b, mode_end, alpha_end, beta_end)
    H = 0.0
    failed = 1
    if water == 1:
        failed = 0
        H = add(zw[nl - 1], e3b_f[elem_ji[e, 0] * nx + elem_ji[e, 1]])     # W6: the true floor of the column
    bio_temp[slot] = f32(T)                            # BS8 (4): the one float64 -> float32 conversion (MB3); the failure
    #   state's T is NAN64, which converts to the float32 NaN 0x7FC00000 (a constant NaN32 store would be `mov.f32`, FK9)
    if failed == 0:
        cls = 0                                        # LT4: the class of the larva
        if lethal_mode == 1:
            for q in range(nlb):
                if float(age) >= lethal_bounds[q]:
                    cls += 1
        elif lethal_mode == 2:
            for q in range(nlb):
                if bio_length[slot] >= lethal_bounds[q]:
                    cls += 1
        outside = T < lethal_cold[cls] or T > lethal_warm[cls]       # LT1
        nout = 0
        if outside:
            nout = int(bio_out[slot]) + 1              # LT2
        bio_out[slot] = nout
        if outside and nout >= d_steps:                # LT3, LT5
            bio_stage[slot] = 0
            bio_cause[slot] = CAUSE_LETHAL
            return zo, DEAD, ro, 0
        teff = np_max(T, tthres)                       # GR1
        r = add(c1, mul(c2, teff))
        length = add(bio_length[slot], mul(r, dt_days))
        bio_length[slot] = length
        new = 3
        if length < hatch:                             # GR4
            new = 1
        elif length < feeding:
            new = 2
        if new != stage:                               # GR5
            ssteps = 0
            bio_ssteps[slot] = 0
            stage = new
            bio_stage[slot] = new
    if stage == 3:                                     # DV1: feeding larvae only
        cls = 0
        if mig_mode == 1:
            for q in range(nmb):
                if age >= mig_bounds[q]:
                    cls += 1
        day = day_flag                                 # SN5: clock mode, the host's flag
        if day < 0:                                    # astronomical mode (SN3)
            day = 0
            if dz_max > 0.0:                           # v_max = 0: nobody swims and no table is needed (DV6)
                day = _is_day(e, t_end, elem_ji, nx, sunrise, sunset)
        zt = night_depth[cls]
        if day == 1:
            zt = day_depth[cls]
        if zt <= H:                                    # DV3: a target below the floor: no swim
            if fabs(sub(zt, zo)) <= dz_max:            # DV4
                zo = zt
            elif zt > zo:
                zo = add(zo, dz_max)
            else:
                zo = sub(zo, dz_max)
    if kz_mode == 0 and kz_const > 0.0:                # RW3: constant Kz, K' = 0.0 exactly; Kc = 0 mixes nothing
        n = 1
        if e >= 0:
            n = int(kz_nsub[elem_ji[e, 0], elem_ji[e, 1]])
        h = rng_hash5(seed, u64(0), u64(pid), u64(step_i), u64(COMP_RW))
        dts = div(abs_dt, float(n))
        s = sqrt(mul(mul(RW_C_R, kz_const), dts))
        for j in range(n):
            hj = sm64(h ^ u64(j))                      # RW5
            rj = sub(mul(2.0, rng_u1(hj)), 1.0)
            zo = _fold(add(add(zo, 0.0), mul(rj, s)), H)
    elif kz_mode == 1:                                 # RW1, RW2, KZ4-KZ6: K from the two bracket records
        if failed == 1:                                # no water column: H = 0, there is no K; z stays at 0
            zo = _fold(add(zo, 0.0), H)
        else:
            je = elem_ji[e, 0]
            ie = elem_ji[e, 1]
            n = int(kz_nsub[je, ie])                   # RW4: the larger count of the two bracket records
            nb = int(kz_nsub_b[je, ie])
            if nb > n:
                n = nb
            h = rng_hash5(seed, u64(0), u64(pid), u64(step_i), u64(COMP_RW))
            zo = _walk_kz(zo, H, nl, je * nx + ie, kz_nsub.shape[0] * nx, zw, kz_a, kz_b, mode_end, alpha_end,
                          beta_end, n, h, div(abs_dt, float(n)))
    return zo, so, ro, failed
