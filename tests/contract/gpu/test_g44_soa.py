"""G4.4 SoA (tolerances.yaml P4.G4.4 soa_roundtrip, ledger_accounting; MERGE_SPEC v1.49 DS1, DS6, v1.51 AS4 (1), v1.64 PB1, v1.53 CX5). Exact: abs 0, rel 0.

Synthetic host SoAs (random bit patterns incl. NaN payloads, -0.0, +-inf, denormals planted) round-trip through DeviceSoA at capacity 10^5 and 2.5 M, one
H2D + D2H of every column at every slot, compared as bytes; subset copies of slots {0, capacity - 1} touch only those slots; refusals leave the device unchanged.
The ledger is per process, so the accounting tests compare differences (current_bytes before / after) and the end-of-session zero is checked in a fresh child.
Device memory of the largest test: 2.5 M * 47 B = 117.5 MB twice (device + nothing else). Each test frees its arrays before it ends.
"""
import dataclasses
import gc
import subprocess
import sys
import textwrap

import numpy as np
import pytest

import _g44lib as X
import _gpulib as G
from p0lib import REPO

T_RT = G.tol("soa_roundtrip", "G4.4")
T_LA = G.tol("ledger_accounting", "G4.4")
CAPACITIES = (100_000, 2_500_000)
SPECIAL_SLOTS = {"lon": (0, 3), "lat": (3, 6), "z": (6, 9)}


def _free(*objs):
    for o in objs:
        del o
    gc.collect()
    G.cuda_module().synchronize()


def _download(dsoa, capacity):
    import parcels.gpu.cuda.interfaces as ci
    out = X.sentinel_host_soa(capacity, fill_float=-123.0)
    ci.soa_to_host(dsoa, out)
    return X.host_cols(out)


def test_the_tolerance_entries_are_the_contract_values():
    import parcels.gpu.cuda.interfaces as ci
    assert ci.device_memory_usage().current_bytes >= 0, "a contract function first"
    assert T_RT["abs"] == 0 and T_RT["rel"] == 0 and T_LA["abs"] == 0 and T_LA["rel"] == 0


@pytest.mark.parametrize("capacity", CAPACITIES)
def test_ds6_every_column_round_trips_bit_for_bit_at_every_slot(capacity):
    import parcels.gpu.cuda.interfaces as ci
    host = X.planted_host_soa(capacity, seed=11)
    want = X.host_cols(host)
    dsoa = ci.allocate_device_soa(capacity)
    ci.soa_to_device(dsoa, host)
    got = _download(dsoa, capacity)
    assert not X.compare_bits(want, got, X.SOA_COLS), X.compare_bits(want, got, X.SOA_COLS)
    # the planted special values are really in the data (a vacuous comparison otherwise)
    for col, slots in SPECIAL_SLOTS.items():
        bits = got[col].view(np.uint64)
        assert np.isnan(got[col][slots[0]]) and bits[slots[0] + 1] == np.uint64(0x8000000000000000)
    assert np.isinf(got["lon"][3]) and np.isinf(got["lon"][4]) and got["lon"][5] == 5e-324
    _free(dsoa)


def test_ds6_a_second_round_trip_with_other_values_overwrites_everything():
    import parcels.gpu.cuda.interfaces as ci
    capacity = 100_000
    a, b = X.planted_host_soa(capacity, seed=1), X.planted_host_soa(capacity, seed=2)
    dsoa = ci.allocate_device_soa(capacity)
    ci.soa_to_device(dsoa, a)
    ci.soa_to_device(dsoa, b)
    got = _download(dsoa, capacity)
    assert not X.compare_bits(X.host_cols(b), got, X.SOA_COLS)
    assert X.compare_bits(X.host_cols(a), got, X.SOA_COLS), "the second upload must replace the first (the comparison can fail)"
    _free(dsoa)


@pytest.mark.parametrize("capacity", CAPACITIES)
def test_ds6_subset_copies_of_the_first_and_last_slot_touch_only_those_slots(capacity):
    import parcels.gpu.cuda.interfaces as ci
    a, b = X.planted_host_soa(capacity, seed=3), X.planted_host_soa(capacity, seed=4)
    slots = np.array([0, capacity - 1], dtype=np.int64)
    dsoa = ci.allocate_device_soa(capacity)
    ci.soa_to_device(dsoa, a)
    ci.soa_to_device(dsoa, b, slots=slots)                                  # H2D subset
    got = _download(dsoa, capacity)
    expect = {c: np.array(v) for c, v in X.host_cols(a).items()}
    for c, v in X.host_cols(b).items():
        expect[c][slots] = v[slots]
    assert not X.compare_bits(expect, got, X.SOA_COLS), X.compare_bits(expect, got, X.SOA_COLS)
    assert X.compare_bits(X.host_cols(b), got, X.SOA_COLS), "only the two subset slots may have changed"
    # D2H subset: only the two slots of the host mirror change
    mirror = X.sentinel_host_soa(capacity)
    before = X.host_cols(mirror)
    ci.soa_to_host(dsoa, mirror, slots=slots)
    after = X.host_cols(mirror)
    for c in X.SOA_COLS:
        mask = np.ones(capacity, bool)
        mask[slots] = False
        assert np.array_equal(after[c][mask].view(np.uint8), before[c][mask].view(np.uint8)), f"{c}: a slot outside the subset changed"
        assert np.array_equal(after[c][slots].view(np.uint8), expect[c][slots].view(np.uint8)), f"{c}: the subset slots are not the device values"
    _free(dsoa)


def test_ds6_a_column_subset_copies_only_those_columns():
    import parcels.gpu.cuda.interfaces as ci
    capacity = 100_000
    a, b = X.planted_host_soa(capacity, seed=5), X.planted_host_soa(capacity, seed=6)
    dsoa = ci.allocate_device_soa(capacity)
    ci.soa_to_device(dsoa, a)
    ci.soa_to_device(dsoa, b, columns=["lon", "elem"])
    got = _download(dsoa, capacity)
    want = X.host_cols(a)
    want["lon"], want["elem"] = X.host_cols(b)["lon"], X.host_cols(b)["elem"]
    assert not X.compare_bits(want, got, X.SOA_COLS)
    _free(dsoa)


def test_ds6_refusals_are_value_errors_before_any_copy():
    import parcels.gpu.cuda.interfaces as ci
    capacity = 1000
    a = X.planted_host_soa(capacity, seed=7)
    dsoa = ci.allocate_device_soa(capacity)
    ci.soa_to_device(dsoa, a)
    other = X.planted_host_soa(capacity + 1, seed=8)
    wrong_dtype = X.planted_host_soa(capacity, seed=9)
    wrong_dtype = dataclasses.replace(wrong_dtype, lon=wrong_dtype.lon.astype(np.float32))
    for bad in (
        lambda: ci.soa_to_device(dsoa, other),                                           # capacity mismatch
        lambda: ci.soa_to_device(dsoa, wrong_dtype),                                     # host column dtype
        lambda: ci.soa_to_device(dsoa, a, slots=np.array([capacity], dtype=np.int64)),   # slot out of range
        lambda: ci.soa_to_device(dsoa, a, slots=np.array([-1], dtype=np.int64)),
        lambda: ci.soa_to_device(dsoa, a, columns=["no_such_column"]),                   # unknown column
        lambda: ci.soa_to_device(dsoa, a, columns=["t_release"]),                        # not a device column
        lambda: ci.soa_to_host(dsoa, other),
        lambda: ci.soa_to_host(dsoa, a, slots=np.array([capacity], dtype=np.int64)),
    ):
        with pytest.raises(ValueError):
            bad()
    got = _download(dsoa, capacity)
    assert not X.compare_bits(X.host_cols(a), got, X.SOA_COLS), "a refused call must not change the device"
    _free(dsoa)


# ------------------------------------------------------------------------------------------------- DS1 + AS4 (1) + PB1
def test_ds1_the_device_columns_have_the_host_dtypes_and_lengths_and_no_t_release():
    import parcels.gpu.cuda.interfaces as ci
    import parcels.kelp.run.interfaces as ri
    capacity = 4096
    host = ri.allocate_soa(capacity)
    dsoa = ci.allocate_device_soa(capacity)
    assert dsoa.capacity == capacity and dsoa.n_list == 0
    for c in X.SOA_COLS:
        d, h = getattr(dsoa, c), getattr(host, c)
        assert d.dtype == h.dtype and d.shape == h.shape, f"{c}: device {d.dtype}{d.shape} vs host {h.dtype}{h.shape}"
    assert dsoa.launch_list.dtype == np.int32 and dsoa.launch_list.shape == (capacity,)
    assert not hasattr(dsoa, "t_release")
    assert not X.compare_bits(X.host_cols(host), _download(dsoa, capacity), X.SOA_COLS), "a fresh DeviceSoA holds the allocate_soa values"
    with pytest.raises(ValueError):
        ci.allocate_device_soa(0)
    _free(dsoa)


def test_ledger_accounting_a_probe_array_moves_current_bytes_by_exactly_1_000_000_and_back():
    import parcels.gpu.cuda.interfaces as ci
    cuda = G.cuda_module()
    before = ci.device_memory_usage()
    arr = ci.device_alloc((1_000_000,), np.uint8, "probe")
    mid = ci.device_memory_usage()
    assert mid.current_bytes - before.current_bytes == 1_000_000
    assert mid.by_tag.get("probe", 0) - before.by_tag.get("probe", 0) == 1_000_000
    assert mid.n_live - before.n_live == 1
    assert mid.peak_bytes >= mid.current_bytes
    arr2 = ci.device_alloc((250_000,), np.float64, "probe")                  # 2,000,000 B: shape * itemsize
    assert ci.device_memory_usage().current_bytes - before.current_bytes == 3_000_000
    del arr, arr2
    gc.collect()
    cuda.synchronize()
    after = ci.device_memory_usage()
    assert after.current_bytes == before.current_bytes and after.n_live == before.n_live
    assert after.by_tag.get("probe", 0) == before.by_tag.get("probe", 0)
    assert after.peak_bytes >= mid.peak_bytes >= mid.current_bytes, "peak_bytes never decreases"


def test_pb1_device_alloc_refuses_an_empty_tag_and_a_non_positive_dimension_before_allocating():
    import parcels.gpu.cuda.interfaces as ci
    before = ci.device_memory_usage()
    for shape, tag in (((10,), ""), ((0,), "probe"), ((4, 0), "probe"), ((-3,), "probe")):
        with pytest.raises(ValueError):
            ci.device_alloc(shape, np.float64, tag)
    after = ci.device_memory_usage()
    assert (after.current_bytes, after.n_live, after.peak_bytes) == (before.current_bytes, before.n_live, before.peak_bytes)


def test_ds1_allocate_device_soa_books_43_c_bytes_soa_and_4_c_bytes_index_and_frees_them():
    import parcels.gpu.cuda.interfaces as ci
    capacity = 1_000_000
    before = ci.device_memory_usage()
    dsoa = ci.allocate_device_soa(capacity)
    mid = ci.device_memory_usage()
    assert mid.by_tag.get("soa", 0) - before.by_tag.get("soa", 0) == 43 * capacity
    assert mid.by_tag.get("index", 0) - before.by_tag.get("index", 0) == 4 * capacity
    assert mid.current_bytes - before.current_bytes == 47 * capacity
    del dsoa                                                                # _free cannot drop the caller's reference (OPEN-78, D-142)
    gc.collect()
    G.cuda_module().synchronize()
    after = ci.device_memory_usage()
    assert after.current_bytes == before.current_bytes and after.by_tag.get("soa", 0) == before.by_tag.get("soa", 0)


CHILD_SCRIPT = textwrap.dedent("""
    import gc, json, sys
    import numpy as np
    import parcels.gpu.cuda  # NumPy shim
    import parcels.gpu.cuda.interfaces as ci
    from numba import cuda
    d = ci.allocate_device_soa(200_000)
    p = ci.device_alloc((1_000_000,), np.uint8, "probe")
    mid = ci.device_memory_usage()
    del d, p
    gc.collect()
    cuda.synchronize()
    end = ci.device_memory_usage()
    import parcels.gpu.device.interfaces as di  # RL4 (v1.80, D-213): the check, outside any try; if it raises, no close
    getattr(di, "ensure_reader_threads_stopped", lambda: None)()
    cuda.close()
    json.dump({"mid_current": mid.current_bytes, "end_current": end.current_bytes, "end_n_live": end.n_live, "peak": end.peak_bytes}, sys.stdout)
""")


def test_cx5_a_fresh_process_ends_its_session_with_a_ledger_current_bytes_of_zero():
    import json
    import os

    import parcels.gpu.cuda.interfaces as ci
    assert ci.device_memory_usage().current_bytes >= 0
    G.release_parent_context()                                                # CX5: one context at a time
    env = {k: v for k, v in os.environ.items() if not k.startswith("PARCELS_KELP_")}
    env["NUMBA_CACHE_DIR"] = os.environ["NUMBA_CACHE_DIR"]
    p = subprocess.run([str(REPO / "orchestra" / "bin" / "run"), "python", "-c", CHILD_SCRIPT], cwd=str(REPO), env=env, capture_output=True, text=True,
                       timeout=900)
    assert p.returncode == 0, p.stderr[-2500:]
    out = json.loads(p.stdout.strip().splitlines()[-1])
    assert out["mid_current"] == 47 * 200_000 + 1_000_000
    assert out["end_current"] == 0 and out["end_n_live"] == 0, out
    assert out["peak"] >= out["mid_current"]
