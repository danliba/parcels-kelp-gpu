"""P4 fixture F-R kelp_rng (MERGE_SPEC v1.65). Oracle env, unmodified KELP 1.1.0 (e72e3b76) functions.

    orchestra/bin/run-oracle python /home/danliba/parcels-gpu/oracle/p4_kelp_rng.py

Keys (seed, realization_id, particle_id, step_i, component_id), uint64, rng default_rng(20131001), draw order as the code below:
 (a) all 6^5 = 7776 combinations of the special values {0, 1, 2^63-1, 2^63, 2^63+1, 2^64-1};
 (b) for each position p and special value v, 1500 tuples with key[p] = v and the other four positions random uint64;
 (c) for each component_id in {0, 1, 16..31}, 1000 tuples with random other positions (BH5);
 (d) random uint64 tuples to 10^6; duplicates are removed (order of first occurrence) and (d) is topped up until 10^6 unique rows.
h = _philox_uint64, (u1, u2) = _uint64_to_two_uniforms(h), (g1, g2) = _normal_pair(keys), all KELP's own jitted functions.
A failed self-check raises; nothing is copied into golden (output is written to scratch first).
"""
import itertools
import os
import shutil
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import p4_common as C  # noqa: E402

SELF = os.path.abspath(__file__)
OUT = f"{C.P4}/kelp_rng"
SCR = "/home/danliba/oracle-scratch/p4/kelp_rng"
N = 10**6
SPECIAL = np.array([0, 1, 2**63 - 1, 2**63, 2**63 + 1, 2**64 - 1], dtype=np.uint64)
COMPS = [0, 1] + list(range(16, 32))


def rand_u64(rng, shape):
    return rng.integers(0, 2**64, size=shape, dtype=np.uint64, endpoint=False)


def unique_keep_order(k):
    _, idx = np.unique(k, axis=0, return_index=True)
    return k[np.sort(idx)]


def make_keys():
    rng = np.random.default_rng(20131001)
    parts = [np.array(list(itertools.product(*[SPECIAL.tolist()] * 5)), dtype=np.uint64)]
    for p in range(5):
        for v in SPECIAL:
            k = rand_u64(rng, (1500, 5))
            k[:, p] = v
            parts.append(k)
    for c in COMPS:
        k = rand_u64(rng, (1000, 5))
        k[:, 4] = np.uint64(c)
        parts.append(k)
    keys = unique_keep_order(np.concatenate(parts))
    while len(keys) < N:
        extra = rand_u64(rng, (N - len(keys) + 1000, 5))
        keys = unique_keep_order(np.concatenate([keys, extra]))
    return np.ascontiguousarray(keys[:N])


def compute(keys):
    from numba import njit
    from kelp.numerics.diffusion import _philox_uint64, _uint64_to_two_uniforms, _normal_pair

    @njit
    def run(k):
        n = k.shape[0]
        h = np.empty(n, np.uint64)
        u1 = np.empty(n)
        u2 = np.empty(n)
        g1 = np.empty(n)
        g2 = np.empty(n)
        for i in range(n):
            hh = _philox_uint64(k[i, 0], k[i, 1], k[i, 2], k[i, 3], k[i, 4])
            a, b = _uint64_to_two_uniforms(hh)
            x, y = _normal_pair(k[i, 0], k[i, 1], k[i, 2], k[i, 3], k[i, 4])
            h[i] = hh
            u1[i] = a
            u2[i] = b
            g1[i] = x
            g2[i] = y
        return h, u1, u2, g1, g2
    return run(keys)


def main():
    import kelp
    from kelp.numerics import diffusion
    shutil.rmtree(SCR, ignore_errors=True)
    os.makedirs(SCR)
    keys = make_keys()
    h, u1, u2, g1, g2 = compute(keys)
    h2 = compute(keys)[0]
    checks = {}
    ok = (keys.shape == (N, 5) and keys.dtype == np.uint64 and h.shape == (N,) and h.dtype == np.uint64
          and all(a.shape == (N,) and a.dtype == np.float64 for a in (u1, u2, g1, g2)))
    checks["dtypes_shapes"] = dict(ok=bool(ok), keys=str(keys.shape), h=str(h.dtype))
    nuniq = len(np.unique(keys, axis=0))
    checks["keys_unique"] = dict(ok=nuniq == N, n_unique=int(nuniq))
    pres = {f"pos{p}": [bool(np.any(keys[:, p] == v)) for v in SPECIAL] for p in range(5)}
    checks["special_values_in_every_position"] = dict(ok=all(all(v) for v in pres.values()), present=pres,
                                                      special=[str(int(v)) for v in SPECIAL])
    comps_present = {int(c): bool(np.any(keys[:, 4] == c)) for c in COMPS}
    checks["component_ids_0_1_16_31_present"] = dict(ok=all(comps_present.values()), present=comps_present)
    inopen = bool(np.all((u1 > 0) & (u1 < 1) & (u2 > 0) & (u2 < 1)))
    checks["u1_u2_open_unit_interval"] = dict(ok=inopen, u1_min=float(u1.min()), u1_max=float(u1.max()),
                                              u2_min=float(u2.min()), u2_max=float(u2.max()))
    checks["h_rerun_bitwise_equal"] = dict(ok=bool(np.array_equal(h, h2)))
    checks["g_finite"] = dict(ok=bool(np.all(np.isfinite(g1)) and np.all(np.isfinite(g2))),
                              g1_absmax=float(abs(g1).max()), g2_absmax=float(abs(g2).max()))
    bad = [k for k, v in checks.items() if not v["ok"]]
    if bad:
        raise SystemExit(f"F-R self-check failed: {bad}: {checks}")
    names = ("keys", "h", "u1", "u2", "g1", "g2")
    for name, a in zip(names, (keys, h, u1, u2, g1, g2)):
        np.save(f"{SCR}/{name}.npy", a)
    os.makedirs(OUT, exist_ok=True)
    for name in names:
        shutil.copy(f"{SCR}/{name}.npy", f"{OUT}/{name}.npy")
    files = {f"{n}.npy": C.file_entry(f"{OUT}/{n}.npy") for n in names}
    kf = diffusion.__file__
    inputs = [dict(path=kf, sha256=C.sha(kf),
                   note="KELP 1.1.0 numerics/diffusion.py (_philox_uint64:194, _uint64_to_two_uniforms:219, _normal_pair:234)")]
    C.write_provenance(OUT, "P4-T2 F-R kelp_rng", SELF, [f"{os.path.dirname(SELF)}/p4_common.py"], inputs,
                       "/home/danliba/parcels-gpu/orchestra/bin/run-oracle python /home/danliba/parcels-gpu/oracle/p4_kelp_rng.py",
                       checks, files,
                       {"kelp": f"KELP (CliDyn/kelp PR #6) commit {C.KELP_COMMIT}, kelp-tracker {kelp.__version__} in the oracle env (unmodified)"},
                       env_extra=dict(kelp=kelp.__version__, oracle_env="orchestra/bin/run-oracle (.pixi/envs/oracle)"),
                       extra=dict(seed=20131001, n=N, key_columns=["seed", "realization_id", "particle_id", "step_i", "component_id"],
                                  key_recipe=__doc__.split("Keys", 1)[1].split("h = ")[0].strip()))
    print("ok", {k: v["ok"] for k, v in checks.items()})


if __name__ == "__main__":
    main()
