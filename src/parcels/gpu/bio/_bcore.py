"""The biology function B, one plain-Python source for the CPU twin and the device (MERGE_SPEC v1.82 MB1-MB5, v1.83 BS2,
BS8, BS9, v1.85 TS2-TS4, v1.86 GR1-GR9, v1.87 LT1-LT5; D-267 GR, D-308; and DV1-DV6 / RW1-RW6 in constant mode, see
below).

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

No library transcendental function appears: the one exponential is ``bio_exp`` below, built from the helpers only (MB4).
Floats are float64 from first use; stored float32 T is widened exactly by ``float(x)`` (MB3).

Temperature is trilinear between the 8 surrounding T points, linear in time (TS2, TS3; D-308). Eggs develop by
temperature and hatch at F >= 1 (GR7, GR8), F held as -F in ``bio_length`` (GR9): L = the column if it is > 0.0, else
0.0; F = -column if it is <= 0.0.

Scope note (P6-B12a): the diel migration (DV1-DV6, clock mode: day or night by ``day_flag``) and the vertical random
walk in CONSTANT Kz mode (RW1-RW3, RW5, RW6; a = 0.0 exactly) are part of B because BS8 puts them in its order and the
G6.2 tests of lethal death and early exit run with them on. The astronomical day / night (sun table, SN2 / SN3), the
Kz file mode (KZ4-KZ6, per-column profile) and the sub-step counts (RW4) are later tasks; the callers refuse them
before B runs.
"""
import math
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

#: MB4's ``bio_exp``: 1/ln 2 and the usual split of ln 2 (float64 bits as stated), c_k = the float64 of 1/k!.
INV_LN2 = struct.unpack("<d", struct.pack("<Q", 0x3FF71547652B82FE))[0]
LN2_HI = struct.unpack("<d", struct.pack("<Q", 0x3FE62E42FEE00000))[0]
LN2_LO = struct.unpack("<d", struct.pack("<Q", 0x3DEA39EF35793C76))[0]
EXP_C0, EXP_C1, EXP_C2, EXP_C3, EXP_C4, EXP_C5, EXP_C6, EXP_C7, EXP_C8, EXP_C9, EXP_C10, EXP_C11, EXP_C12, EXP_C13 = (
    1.0 / float(math.factorial(_k)) for _k in range(14))


def _fold(z, H):
    """RW6: z itself, with no arithmetic, if 0.0 <= z <= H; else H - abs(m - H), m = fmod(abs(z), 2 H); H = 0 -> 0.0."""
    if z >= 0.0 and z <= H:
        return z
    if H == 0.0:
        return 0.0
    m = fmod(fabs(z), mul(2.0, H))
    return sub(H, fabs(sub(m, H)))


def bio_exp(x):
    """MB4's shared exp of a finite x: range reduction by ln 2, Horner of degree 13, abs(n) exact scalings by 2 or 0.5."""
    y = mul(x, INV_LN2)
    if y >= 0.0:
        n = int(add(y, 0.5))
    else:
        n = int(sub(y, 0.5))
    fn = float(n)
    r = sub(sub(x, mul(fn, LN2_HI)), mul(fn, LN2_LO))
    p = EXP_C13
    p = add(mul(p, r), EXP_C12)
    p = add(mul(p, r), EXP_C11)
    p = add(mul(p, r), EXP_C10)
    p = add(mul(p, r), EXP_C9)
    p = add(mul(p, r), EXP_C8)
    p = add(mul(p, r), EXP_C7)
    p = add(mul(p, r), EXP_C6)
    p = add(mul(p, r), EXP_C5)
    p = add(mul(p, r), EXP_C4)
    p = add(mul(p, r), EXP_C3)
    p = add(mul(p, r), EXP_C2)
    p = add(mul(p, r), EXP_C1)
    p = add(mul(p, r), EXP_C0)
    f = 2.0
    m = n
    if n < 0:
        f = 0.5
        m = -n
    for q in range(m):
        p = mul(p, f)
    return p


def _t_level(rec, k, j0, i0, ux, wx, uy, wy):
    """TS2's h_k: the bilinear value of level k of one record (float32 widened exactly)."""
    s = add(mul(ux, float(rec[k, j0, i0])), mul(wx, float(rec[k, j0, i0 + 1])))
    n = add(mul(ux, float(rec[k, j0 + 1, i0])), mul(wx, float(rec[k, j0 + 1, i0 + 1])))
    return add(mul(uy, s), mul(wy, n))


def _trilinear(rec, k0, j0, i0, ux, wx, uy, wy, uz, wz):
    """TS2's x_r: the value of one record between the levels k0 and k0 + 1."""
    h0 = _t_level(rec, k0, j0, i0, ux, wx, uy, wy)
    h1 = _t_level(rec, k0 + 1, j0, i0, ux, wx, uy, wy)
    return add(mul(uz, h0), mul(wz, h1))


def _sample_t(e, lon, lat, z, elem_ji, nlev_e, t_axes, temp_a, temp_b, mode_end, alpha_end, beta_end):
    """TS2-TS4: T, trilinear between the 8 T points around (lon, lat, z), from the record(s) of TS3's mode: A -> temp_a,
    B -> temp_b (the other is not read), BLEND -> rn(rn(beta * x_A) + rn(alpha * x_B)). ``t_axes`` = X (nx), Y (ny),
    Z (K) end to end. The end element ``e`` (-1: none) gives the base column. NaN64 (the constant) with no ``temp``
    element read if there is no end element or nlev_e = 0; NaN64 too if the value is NaN (a land T point in the
    stencil, weight 0 included)."""
    if e < 0:
        return NAN64
    if int(nlev_e[e]) < 1:
        return NAN64
    nz = temp_a.shape[0]
    ny = temp_a.shape[1]
    nx = temp_a.shape[2]
    je = elem_ji[e, 0]
    ie = elem_ji[e, 1]
    i0 = ie
    if lon < t_axes[ie]:
        i0 = ie - 1
    j0 = je
    if lat < t_axes[nx + je]:
        j0 = je - 1
    cnt = 0
    for t in range(nz):
        if t_axes[nx + ny + t] <= z:
            cnt += 1
    k0 = cnt - 1
    # clipped only so that no index leaves the arrays; the weights are not clipped
    if i0 > nx - 2:
        i0 = nx - 2
    if i0 < 0:
        i0 = 0
    if j0 > ny - 2:
        j0 = ny - 2
    if j0 < 0:
        j0 = 0
    if k0 > nz - 2:
        k0 = nz - 2
    if k0 < 0:
        k0 = 0
    x0 = t_axes[i0]
    y0 = t_axes[nx + j0]
    z0 = t_axes[nx + ny + k0]
    wx = div(sub(lon, x0), sub(t_axes[i0 + 1], x0))
    ux = sub(1.0, wx)
    wy = div(sub(lat, y0), sub(t_axes[nx + j0 + 1], y0))
    uy = sub(1.0, wy)
    wz = div(sub(z, z0), sub(t_axes[nx + ny + k0 + 1], z0))
    uz = sub(1.0, wz)
    if mode_end == 0:
        T = _trilinear(temp_a, k0, j0, i0, ux, wx, uy, wy, uz, wz)
    elif mode_end == 1:
        T = _trilinear(temp_b, k0, j0, i0, ux, wx, uy, wy, uz, wz)
    else:
        xa = _trilinear(temp_a, k0, j0, i0, ux, wx, uy, wy, uz, wz)
        xb = _trilinear(temp_b, k0, j0, i0, ux, wx, uy, wy, uz, wz)
        T = add(mul(beta_end, xa), mul(alpha_end, xb))
    if T != T:
        T = NAN64
    return T


def _bio_b(slot, pid, step_i, lon, lat, z, status, reason, e,
           elem_ji, nlev_e, nx, zw, e3b_f, t_axes, temp_a, temp_b, mode_end, alpha_end, beta_end,
           bio_stage, bio_cause, bio_age, bio_ssteps, bio_length, bio_out, bio_temp,
           lethal_bounds, lethal_cold, lethal_warm, mig_bounds, day_depth, night_depth, kz_nsub,
           dt_days, d_steps, dz_max, c1, c2, tthres, hatch, feeding, beaching, lethal_mode, mig_mode, day_flag,
           kz_mode, kz_const, abs_dt, seed, nlb, nmb, egg_b, egg_f0):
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
    if e >= 0 and nl == 0:                             # BS9: a dry element
        if beaching != 0:                              # LT5-style death, KELP code DEAD
            bio_stage[slot] = 0
            bio_cause[slot] = CAUSE_BEACHED
            return zo, DEAD, ro, 0
        bio_cause[slot] = CAUSE_BEACHED                # recorded, not a death: no code and no stage changes
    T = _sample_t(e, lon, lat, zo, elem_ji, nlev_e, t_axes, temp_a, temp_b, mode_end, alpha_end, beta_end)
    H = 0.0
    if nl > 0:
        H = add(zw[nl - 1], e3b_f[elem_ji[e, 0] * nx + elem_ji[e, 1]])     # W6: the true floor of the column
    bio_temp[slot] = f32(T)                            # BS8 (4): the one float64 -> float32 conversion (MB3); the failure
    #   state's T is NAN64, which converts to the float32 NaN 0x7FC00000 (a constant NaN32 store would be `mov.f32`, FK9)
    failed = 1
    if T == T:
        failed = 0
    if failed == 0:
        col = bio_length[slot]                         # GR9: L > 0 for a larva, -F <= 0 for an egg
        cls = 0                                        # LT4: the class of the larva
        if lethal_mode == 1:
            for q in range(nlb):
                if float(age) >= lethal_bounds[q]:
                    cls += 1
        elif lethal_mode == 2:
            for q in range(nlb):                       # L >= b with L = col if col > 0.0 else 0.0 (GR9), written as
                if col >= lethal_bounds[q] or 0.0 >= lethal_bounds[q]:    # two compares: a value select would be
                    cls += 1                                               # compiled to max.f64 (FK9)
        outside = T < lethal_cold[cls] or T > lethal_warm[cls]       # LT1
        nout = 0
        if outside:
            nout = int(bio_out[slot]) + 1              # LT2
        bio_out[slot] = nout
        if outside and nout >= d_steps:                # LT3, LT5
            bio_stage[slot] = 0
            bio_cause[slot] = CAUSE_LETHAL
            return zo, DEAD, ro, 0
        grows = 1
        if stage == 1:                                 # GR7, GR8: development; the column holds -F
            col = sub(col, mul(egg_f0, bio_exp(mul(egg_b, T))))
            if col <= -1.0:                            # F >= 1: hatches, with this step's growth
                col = hatch
            else:
                grows = 0
                bio_length[slot] = col
        if grows == 1:
            teff = np_max(T, tthres)                   # GR1
            r = add(c1, mul(c2, teff))
            length = add(col, mul(r, dt_days))
            bio_length[slot] = length
            new = 3
            if length < feeding:                       # GR4
                new = 2
            if new != stage:                           # GR5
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
        zt = night_depth[cls]
        if day_flag == 1:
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
    return zo, so, ro, failed
