"""G4.3 launch_shape (tolerances.yaml P4.G4.3 launch_shape; MERGE_SPEC v1.48 FK1, v1.49 DS5, v1.17 M5). Exact: abs 0, rel 0, bit patterns.

One step (t = 0, records 0 and 1 resident, scalars from the CPU bracket / payload) of the W10 10k release set through device_step, as the reference (block 128, the default
chunk, ascending launch list), then with block sizes 32 and 256, as 1 chunk and as 7 chunks, with the launch list reversed, and (DS5) with the particles placed in permuted
slots: lon, lat, z (uint64 view), kelp_status, failure_reason, elem, state per particle_id are bit-identical. The reference must have moved the particles.
"""
import functools

import numpy as np
import pytest

import p2lib
import _gpulib as G
import _g42lib as L

N = p2lib.N_PART
COMPARE = ("lon", "lat", "z", "kelp_status", "failure_reason", "elem", "state")


def _release_host(order=None):
    rel = p2lib.release_set()
    ids = np.arange(N, dtype=np.int64)
    if order is not None:
        rel, ids = rel[order], ids[order]
    return L.host_soa_from(rel[:, 0], rel[:, 1], rel[:, 2], particle_id=ids)


@functools.cache
def reference():
    out = L.by_particle_id(L.step_once(_release_host()))
    return out


def _diff(a, b):
    return {c: np.nonzero(L.col_bits(a[c]) != L.col_bits(b[c]))[0][:5].tolist() for c in COMPARE if (L.col_bits(a[c]) != L.col_bits(b[c])).any()}


def test_the_reference_step_moved_the_particles_and_is_finite():
    ref = reference()
    rel = p2lib.release_set()
    h, _ = p2lib.separation(ref["lon"], ref["lat"], ref["z"], rel[:, 0], rel[:, 1], rel[:, 2])
    assert (h > 0).sum() > N // 2, "one step must move most particles (a vacuous comparison otherwise)"
    assert np.isfinite(ref["lon"]).all() and np.isfinite(ref["lat"]).all() and np.isfinite(ref["z"]).all()
    assert np.array_equal(ref["particle_id"], np.arange(N))


@pytest.mark.parametrize("block", [32, 256])
def test_fk1_the_block_size_does_not_change_a_bit(block):
    got = L.by_particle_id(L.step_once(_release_host(), block_size=block))
    assert not _diff(reference(), got), _diff(reference(), got)


@pytest.mark.parametrize("name,chunk", [("one_chunk", N), ("seven_chunks", -(-N // 7))])
def test_fk1_the_chunking_does_not_change_a_bit(name, chunk):
    got = L.by_particle_id(L.step_once(_release_host(), max_chunk=chunk))
    assert not _diff(reference(), got), _diff(reference(), got)


def test_fk1_a_reversed_launch_list_gives_the_same_values_per_particle_id():
    got = L.by_particle_id(L.step_once(_release_host(), reverse=True))
    assert not _diff(reference(), got), _diff(reference(), got)


def test_ds5_particles_in_permuted_slots_give_the_same_values_per_particle_id_bitwise():
    perm = np.random.default_rng(L.SEED).permutation(N)
    raw = L.step_once(_release_host(perm))
    assert not np.array_equal(raw["particle_id"], np.arange(N)), "the slots must differ from the file order"
    got = L.by_particle_id(raw)
    assert not _diff(reference(), got), _diff(reference(), got)
    both = L.by_particle_id(L.step_once(_release_host(perm), block_size=32, max_chunk=-(-N // 7), reverse=True))
    assert not _diff(reference(), both), _diff(reference(), both)


def test_the_comparison_can_fail_a_one_ulp_change_in_one_value_is_seen():
    ref = reference()
    planted = {c: np.array(v) for c, v in ref.items()}
    planted["lon"][17] = np.nextafter(planted["lon"][17], np.inf)
    assert _diff(ref, planted) == {"lon": [17]}
    # and one launch really happens in the variants: a step on a host whose slots are all FREE changes nothing
    assert reference()["lon"][17] != p2lib.release_set()[17, 0]
