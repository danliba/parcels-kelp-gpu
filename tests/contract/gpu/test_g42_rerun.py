"""G4.2 rerun_bit_identical (tolerances.yaml P4.G4.2 rerun_bit_identical; MERGE_SPEC v1.59 RR1, v1.14 I1, I5, v1.49 DS5). Exact: abs 0, rel 0.

RR1  run A (this process): the W10 10k set, 72 steps (1 day) of 1200 s, continuity + residual, PARCELS_KELP_DEVICE = cuda. Run B: the same particles
     created in the order of numpy.random.default_rng(20131001).permutation(10000) (so slots, launch-list order and block membership differ), in a
     NEW process (the parent's context is closed first, CX5). B's id k is the particle that A holds as id perm[k] (ids are assigned at creation, I1);
     compared per particle: every downloaded device column and the Parcels-visible lon, lat, z, state; float64 by bit pattern, integers by value.
     The test of the test: B with one lon changed by one ulp fails naming the id.
DS5  one step of a set created in the permuted order, in this process, equals the one-step result of the file-order set per particle, bitwise.
I1   ids are 0..N-1 (never the slot), unique, int64, assigned in creation order, in the permuted set too.
I5   no RNG call site of the device source passes a slot index (static), and slot-shuffled keys draw identical numbers per id (GPU hash).
"""
import ast
import functools

import numpy as np

import p2lib
import parcels.gpu.cuda.interfaces as ci
import _gpulib as G
import _g42lib as L

N = p2lib.N_PART
STEPS = G.STEPS_PER_DAY


@functools.cache
def run_a():
    r = L.run_set(None, [STEPS], L.fresh_tmp("g42_rerun_a_"))
    return {"host": r["host"], "device": r["device"], "device_name": r["device_name"]}


@functools.cache
def run_b():
    a = run_a()                                              # A first: its context is closed by run_child before B starts (CX5)
    c = L.run_child("rerun", L.fresh_tmp("g42_rerun_b_"), "--steps", STEPS, "--permute", 1)
    states = L.load_npz(c["dir"] / "states.npz") if c["rc"] == 0 and (c["dir"] / "states.npz").exists() else None
    return {"child": c, "states": states, "a_device": a["device_name"]}


def _split(states, prefix):
    return {k[len(prefix):]: v for k, v in states.items() if k.startswith(prefix)}


def test_rr1_rerun_with_permuted_slots_in_a_new_process_is_bit_identical_per_particle_id(record_property):
    a = run_a()
    assert a["device_name"] == "cuda"
    b = run_b()
    assert b["child"]["rc"] == 0, b["child"]["tail"]
    perm = L.permutation()
    hb = L.align_to_reference(_split(b["states"], "h_"), perm)
    bad = L.differing_rows(a["host"], hb, L.COLS)
    record_property("n_particles", N)
    record_property("columns_compared", list(L.COLS))
    assert not bad, {c: ids[:5].tolist() for c, ids in bad.items()}
    assert a["device"] is not None and "d_lon" in b["states"], "the downloaded device columns of both runs are needed (HD1)"
    db = L.align_to_reference(_split(b["states"], "d_"), perm)
    badd = L.differing_rows(a["device"], db, L.DEV_COLS)
    assert not badd, {c: ids[:5].tolist() for c, ids in badd.items()}


def test_rr1_the_runs_moved_the_particles_so_the_comparison_is_not_vacuous():
    a = run_a()
    rel = p2lib.release_set()
    h, v = p2lib.separation(a["host"]["lon"], a["host"]["lat"], a["host"]["z"], rel[:, 0], rel[:, 1], rel[:, 2])
    assert float(np.median(h)) > 1.0 and np.isfinite(a["host"]["lon"]).all()
    b = run_b()
    assert b["child"]["rc"] == 0, b["child"]["tail"]
    assert not np.array_equal(L.permutation(), np.arange(N)), "the permutation must move ids"


def test_rr1_a_lon_changed_by_one_ulp_in_run_b_fails_naming_the_id():
    a = run_a()
    b = run_b()
    assert b["child"]["rc"] == 0, b["child"]["tail"]
    perm = L.permutation()
    hb = L.align_to_reference(_split(b["states"], "h_"), perm)
    row = 1234
    planted = L.plant_ulp(hb, row, "lon")
    bad = L.differing_rows(a["host"], planted, L.COLS)
    assert list(bad) == ["lon"] and bad["lon"].tolist() == [row], bad
    assert not L.differing_rows(a["host"], hb, L.COLS), "the unplanted comparison must be clean for the plant to mean anything"


# ------------------------------------------------------------------------------------------------- DS5 / I1
@functools.cache
def one_step_pair():
    perm = L.permutation()
    r0 = L.run_set(None, [1], L.fresh_tmp("g42_ds5_a_"))
    r1 = L.run_set(perm, [1], L.fresh_tmp("g42_ds5_b_"))
    return {"a": r0["host"], "b": r1["host"]}


def test_ds5_a_set_released_in_permuted_order_gives_the_same_values_per_particle_after_one_step():
    r = one_step_pair()
    hb = L.align_to_reference(r["b"], L.permutation())
    bad = L.differing_rows(r["a"], hb, L.COLS)
    assert not bad, {c: ids[:5].tolist() for c, ids in bad.items()}


def test_i1_ids_are_creation_order_not_slots_in_the_permuted_set_too():
    r = one_step_pair()
    for name in ("a", "b"):
        pid = r[name]["particle_id"]
        assert pid.dtype == np.int64 and np.array_equal(pid, np.arange(N)), f"set {name}: ids must be 0..N-1 ascending by id"
    perm = L.permutation()
    assert not np.array_equal(perm, np.arange(N))


# ------------------------------------------------------------------------------------------------- I5
def _rng_call_sites():
    """(file, line, source of the third argument) of every call of _rng_hash_dev / rng_hash in the device modules (static, I5)."""
    import importlib.util
    mods = set()
    for k in ci.device_kernels():
        f = getattr(k.py_func, "py_func", k.py_func)
        mods.add(f.__module__)
    sites = []
    for m in sorted(mods):
        spec = importlib.util.find_spec(m)
        if spec is None or not spec.origin:
            continue
        src = open(spec.origin).read()
        for n in ast.walk(ast.parse(src)):
            if isinstance(n, ast.Call):
                name = n.func.id if isinstance(n.func, ast.Name) else (n.func.attr if isinstance(n.func, ast.Attribute) else "")
                if name == "_rng_hash_dev" and len(n.args) >= 3:
                    sites.append((spec.origin, n.lineno, ast.unparse(n.args[2])))
    return sites


def test_i5_no_rng_call_site_of_the_device_code_passes_a_slot_index():
    sites = _rng_call_sites()
    assert sites, "no call of _rng_hash_dev found in the modules of device_kernels() (the RNG kernel must call it, RG1)"
    bad = [s for s in sites if "slot" in s[2].lower() or not any(t in s[2].lower() for t in ("particle_id", "pid"))]
    assert not bad, f"the particle key of an RNG call must be particle_id (I5, RG5): {bad}"


def test_i5_slot_shuffled_keys_draw_identical_numbers_per_id():
    keys = np.ascontiguousarray(L.fr("keys")[:200000])
    h = ci.rng_hash(keys)
    perm = np.random.default_rng(L.SEED).permutation(len(keys))
    hs = ci.rng_hash(np.ascontiguousarray(keys[perm]))
    assert np.array_equal(hs, h[perm]), "a shuffled key order changed a draw (the hash depends on the position)"
    hr = ci.rng_hash(np.ascontiguousarray(keys[::-1]))
    assert np.array_equal(hr, h[::-1]), "a reversed key order changed a draw"
    assert np.array_equal(h, L.fr("h")[:200000]), "and the draws are the fixture's"
