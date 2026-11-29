"""G4.2 rng_hash_uniforms, rng_normals, rng_cpu, rng_restart (tolerances.yaml P4.G4.2; MERGE_SPEC v1.52 RG1-RG5, v1.59 RR2, v1.62 BH5).

Fixture F-R (~/data/golden/p4/kelp_rng, v1.65): 10^6 key tuples (seed, realization_id, particle_id, step_i, component_id) uint64, incl. 0, 2^63, 2^63 + 1,
2^64 - 1 in each position, and KELP 1.1.0's h, u1, u2, g1, g2 for them. Read only.
 RR2 (1) CPU twin == KELP: h, u1, u2, g1, g2 bit for bit (rng_cpu);
 RR2 (2) GPU twin == CPU twin == KELP: h, u1, u2 bit for bit (rng_hash_uniforms);
 RR2 (3) GPU g1, g2 vs the CPU twin: |a - b| <= rel * |b| with rel from tolerances.yaml (rng_normals); the count of bit-identical pairs and the max ulp reported;
 RR2 (4) restart: the GPU hash of (20131001, 0, id, 361, c), 10^4 ids, c in {0, 1, 16}, from a NEW process equals the in-process value (rng_restart);
 RR2 (5) / RG3 the k2 = 2^63 + 1 tuples match; RG1 an int64 key array raises ValueError on both builds; RG5 key order does not matter;
 BH5  the hash of (s, 0, id, n, 16) differs from component 0 and 1 for every F-R id.
"""
import functools

import numpy as np
import pytest

import parcels.gpu.cuda.interfaces as ci
import parcels.gpu.rng.interfaces as ri_
import _gpulib as G
import _g42lib as L

TWO63 = np.uint64(2 ** 63)
EDGE = [0, 2 ** 63, 2 ** 63 + 1, 2 ** 64 - 1]


def _keys():
    return np.ascontiguousarray(L.fr("keys"))


@functools.cache
def cpu_twin():
    keys = _keys()
    h = ri_.rng_hash(keys)
    u1, u2 = ri_.rng_uniforms(h)
    g1, g2 = ri_.rng_normals(h)
    return {"h": h, "u1": u1, "u2": u2, "g1": g1, "g2": g2}


@functools.cache
def gpu_twin():
    keys = _keys()
    h = ci.rng_hash(keys)
    u1, u2 = ci.rng_uniforms(h)
    g1, g2 = ci.rng_normals(h)
    return {"h": h, "u1": u1, "u2": u2, "g1": g1, "g2": g2}


def _ulp_distance(a, b):
    ia = a.view(np.int64)
    ib = b.view(np.int64)
    ia = np.where(ia < 0, np.int64(-2 ** 63) - ia, ia)
    ib = np.where(ib < 0, np.int64(-2 ** 63) - ib, ib)
    return np.abs(ia - ib)


def test_the_fixture_holds_the_edge_keys_in_every_position_and_has_10e6_tuples():
    keys = _keys()
    assert keys.shape == (1_000_000, 5) and keys.dtype == np.uint64
    for pos in range(5):
        for v in EDGE:
            assert (keys[:, pos] == np.uint64(v)).any(), f"key value {v} missing in position {pos}"
    assert ri_.COMP_BIO_FIRST == 16 and ri_.COMP_BIO_LAST == 31
    assert cpu_twin()["h"].shape == (1_000_000,), "the CPU twin must hash the whole fixture"


def test_rr2_1_cpu_twin_equals_kelp_bit_for_bit(record_property):
    c = cpu_twin()
    for name in ("h", "u1", "u2", "g1", "g2"):
        ref = L.fr(name)
        assert c[name].dtype == ref.dtype and c[name].shape == ref.shape, name
        bad = int((L.col_bits(c[name]) != L.col_bits(ref)).sum())
        record_property(f"cpu_vs_kelp_{name}_differing", bad)
        assert bad == 0, f"CPU twin {name}: {bad} of 10^6 differ from KELP"
    for name in ("u1", "u2", "g1", "g2"):
        assert np.isfinite(c[name]).all()


def test_rr2_2_gpu_hash_and_uniforms_equal_the_cpu_twin_and_kelp_bit_for_bit(record_property):
    g, c = gpu_twin(), cpu_twin()
    for name in ("h", "u1", "u2"):
        bad_k = int((L.col_bits(g[name]) != L.col_bits(L.fr(name))).sum())
        bad_c = int((L.col_bits(g[name]) != L.col_bits(c[name])).sum())
        record_property(f"gpu_{name}_differing_vs_kelp", bad_k)
        assert bad_k == 0 and bad_c == 0, f"GPU {name}: {bad_k} differ from KELP, {bad_c} from the CPU twin"
    assert (g["u1"] > 0).all() and (g["u1"] < 1).all() and (g["u2"] > 0).all() and (g["u2"] < 1).all()


def test_rr2_3_gpu_normals_are_within_the_relative_tolerance_of_the_cpu_twin(record_property):
    rel = float(G.tol("rng_normals", "G4.2")["rel"])
    g, c = gpu_twin(), cpu_twin()
    worst = 0.0
    n_same = 0
    max_ulp = 0
    for name in ("g1", "g2"):
        a, b = g[name], c[name]
        assert np.isfinite(a).all(), f"GPU {name} has a non-finite value"
        diff = np.abs(a - b)
        zero = b == 0.0
        assert (diff[zero] == 0.0).all(), f"{name}: a value where the CPU is exactly 0 differs"
        r = np.where(zero, 0.0, diff / np.where(zero, 1.0, np.abs(b)))
        worst = max(worst, float(r.max()))
        n_same += int((L.col_bits(a) == L.col_bits(b)).sum())
        max_ulp = max(max_ulp, int(_ulp_distance(a, b).max()))
    record_property("max_relative_difference", worst)
    record_property("bit_identical_values", n_same)
    record_property("max_ulp_difference", max_ulp)
    assert worst <= rel, f"max relative difference {worst:.3g} > {rel}"


def test_rr2_4_restart_hash_in_a_new_process_equals_the_in_process_value(record_property):
    ids = np.arange(10000, dtype=np.uint64)
    mine = []
    for c in (0, 1, 16):
        keys = np.stack([np.full(10000, L.SEED, np.uint64), np.zeros(10000, np.uint64), ids, np.full(10000, 361, np.uint64),
                         np.full(10000, c, np.uint64)], axis=1)
        mine.append(ci.rng_hash(np.ascontiguousarray(keys)))
    mine = np.stack(mine)
    out = L.fresh_tmp("g42_rng_restart_")
    ch = L.run_child("rng_restart", out)
    assert ch["rc"] == 0, ch["tail"]
    theirs = np.load(out / "h.npy")
    assert theirs.dtype == np.uint64 and theirs.shape == mine.shape
    assert np.array_equal(theirs, mine), "a restarted process draws different hashes: hidden generator state (RG6)"
    assert np.array_equal(ri_.rng_hash(np.ascontiguousarray(np.stack([np.full(10000, L.SEED, np.uint64), np.zeros(10000, np.uint64), ids,
                                                                      np.full(10000, 361, np.uint64), np.full(10000, 16, np.uint64)], axis=1))),
                          mine[2]), "and equal to the CPU twin"


def test_rr2_5_the_tuples_with_k2_two_pow_63_plus_one_match_the_fixture():
    keys = _keys()
    sel = np.nonzero(keys[:, 2] == np.uint64(2 ** 63 + 1))[0]
    assert sel.size > 0, "the fixture holds no k2 = 2^63 + 1 tuple"
    h = ci.rng_hash(np.ascontiguousarray(keys[sel]))
    assert np.array_equal(h, L.fr("h")[sel]), "k2 = 2^63 + 1: an int64 operand meeting a uint64 would promote to float64 (RG3)"
    for pos in range(5):
        e = np.nonzero(keys[:, pos] == np.uint64(2 ** 64 - 1))[0][:2000]
        assert np.array_equal(ci.rng_hash(np.ascontiguousarray(keys[e])), L.fr("h")[e]), f"2^64 - 1 in position {pos}"


@pytest.mark.parametrize("build", ["cpu", "gpu"])
def test_rg1_an_int64_key_array_raises_value_error_and_nothing_is_cast(build):
    mod = ri_ if build == "cpu" else ci
    bad = np.zeros((4, 5), np.int64)
    with pytest.raises(ValueError):
        mod.rng_hash(bad)
    with pytest.raises(ValueError):
        mod.rng_hash(np.zeros((4, 4), np.uint64))
    with pytest.raises(ValueError):
        mod.rng_uniforms(np.zeros(4, np.int64))
    with pytest.raises(ValueError):
        mod.rng_normals(np.zeros((4, 1), np.uint64))
    ok = mod.rng_hash(np.zeros((4, 5), np.uint64))
    assert ok.dtype == np.uint64 and ok.shape == (4,)


def test_rg5_the_hash_depends_on_the_key_tuple_only_not_on_its_position_in_the_launch():
    keys = _keys()[:100000]
    h = ci.rng_hash(np.ascontiguousarray(keys))
    perm = np.random.default_rng(1).permutation(len(keys))
    assert np.array_equal(ci.rng_hash(np.ascontiguousarray(keys[perm])), h[perm])
    k1 = keys.copy()
    original = keys.copy()
    ci.rng_hash(k1)
    assert np.array_equal(k1, original), "the keys must never be modified (RG1)"


def test_bh5_biology_component_16_differs_from_components_0_and_1_for_every_fr_id():
    ids = np.unique(_keys()[:, 2])
    n = ids.size

    def keys_for(c):
        return np.ascontiguousarray(np.stack([np.full(n, L.SEED, np.uint64), np.zeros(n, np.uint64), ids, np.full(n, 361, np.uint64),
                                              np.full(n, c, np.uint64)], axis=1))

    h0, h1, h16 = (ci.rng_hash(keys_for(c)) for c in (0, 1, ri_.COMP_BIO_FIRST))
    assert not (h16 == h0).any() and not (h16 == h1).any(), "a biology draw collides with a transport draw (BH5)"
    h31 = ci.rng_hash(keys_for(ri_.COMP_BIO_LAST))
    assert not (h31 == h16).any()
    assert np.array_equal(h16, ri_.rng_hash(keys_for(16))), "and equal to the CPU twin"
