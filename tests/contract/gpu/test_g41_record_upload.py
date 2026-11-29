"""G4.1 record_upload (tolerances.yaml P4.G4.1 record_upload; MERGE_SPEC v1.50 RT1, RT5, RT9, v1.48 FK5).

RT9 / RT5: a one-slot ring from `allocate_record_slots`, the record loaded through `load_record` (the run path's loader: stored float32 u, v
in, the W kernel on the copy stream, `ready` recorded) for W10 records {0, 10} and every WSource x WSurface pair; after the stream is
synchronised float64(slot.u), float64(slot.v) and slot.w (downloaded) equal the CPU's u, v, w bit for bit (reference: Phase 1 functions,
CR7; the float32 inputs are the CPU u, v narrowed back, which is exact because they are widened float32 values).
RT1: the allocated bytes of a slot (ledger difference, tag "ring") == 4*2*K*ny*nx + 8*(K+1)*ny*nx, plus 4*K*ny*nx once for the FILE
staging array; temp / salt are not allocated in Phase 4; the refusals of `load_record` come before any copy.
FK5: every static array the GPU `build_step_mesh` uploaded, downloaded, equals a static array of the CPU search structure bit for bit
(dtype, shape, bits); the host fields of the GPU StepMesh equal the CPU's. The contract does not name the members of `StepMesh.search`
(implementation-defined), so the device arrays are found by walking the object (attributes, dicts, sequences) and each is matched by
content with the arrays reachable from the CPU `build_step_mesh(...).search`.
"""
import numpy as np
import pytest

import p1lib
import p2lib
import parcels.gpu.cuda.interfaces as ci
import _gpulib as G

RECORDS = p1lib.RECORDS
PAIRS = [("CONTINUITY", "RESIDUAL"), ("CONTINUITY", "FIXW"), ("FILE", "RESIDUAL"), ("FILE", "FIXW")]
PAIR_IDS = [f"{a}-{b}" for a, b in PAIRS]


@pytest.mark.parametrize("record", RECORDS)
@pytest.mark.parametrize("source,surface", PAIRS, ids=PAIR_IDS)
def test_loaded_record_equals_the_cpu_record_bit_for_bit(record, source, surface, record_property):
    p2lib.need_p1()
    u, v, w, _ = G.cpu_record(record, source, surface)
    assert np.array_equal(u.astype(np.float32).astype(np.float64), u) and np.array_equal(v.astype(np.float32).astype(np.float64), v), \
        "test input: the CPU u, v must be widened float32 values"
    gm = G.gpu_step_mesh()
    slot, u32, v32, _ = G.upload_record(gm, record, source, surface)
    assert slot.record == record
    gu, gv, gw = slot.u.copy_to_host(), slot.v.copy_to_host(), slot.w.copy_to_host()
    assert gu.dtype == np.float32 and gv.dtype == np.float32 and gw.dtype == np.float64
    assert gu.shape == u.shape and gw.shape == w.shape == (G.K + 1, *u.shape[1:])
    for name, a, b in (("u", gu.astype(np.float64), u), ("v", gv.astype(np.float64), v), ("w", gw, w)):
        bad = G.differing(a, b)
        record_property(f"{source}.{surface}.rec{record}.{name}.n_compared", int(a.size))
        record_property(f"{source}.{surface}.rec{record}.{name}.n_fail", int(bad.sum()))
        assert not bad.any(), f"{name}: {int(bad.sum())} of {a.size} points differ, first at {np.argwhere(bad)[:3].tolist()}"
    assert np.isfinite(gw).all() and np.isfinite(gu).all() and np.isfinite(gv).all(), "no non-finite value expected"
    assert slot.ready.query(), "RT5: `ready` must have completed after the stream was synchronised"
    assert slot.temp is None and slot.salt is None, "Phase 4 allocates no tracer arrays (RT1)"


def test_load_record_returns_an_event_and_the_host_staging_may_be_reused_after_it(record_property):
    """RT5: load_record returns an event recorded after the H2D copies; once it has completed the staging buffer may be overwritten
    without changing the slot (the data were copied, not referenced)."""
    cuda = G.cuda_module()
    gm = G.gpu_step_mesh()
    u, v, w, _ = G.cpu_record(0, "CONTINUITY", "RESIDUAL")
    u32, v32 = u.astype(np.float32), v.astype(np.float32)
    shape = u32.shape
    slots, _ = ci.allocate_record_slots(1, shape[0], shape[1], shape[2])
    stream = cuda.stream()
    ev = ci.load_record(slots[0], 0, u32, v32, gm, G.wsource("CONTINUITY"), G.wsurface("RESIDUAL"), stream)
    ev.synchronize()
    u32[...] = np.float32(7.0)                                       # the host buffer is reused
    v32[...] = np.float32(7.0)
    stream.synchronize()
    assert G.same_bits(slots[0].u.copy_to_host().astype(np.float64), u), "the slot must hold the loaded values, not the reused buffer"
    assert slots[0].record == 0


# ------------------------------------------------------------------------------------------------- RT1
def _shape():
    u, _, _, _ = G.cpu_record(0, "CONTINUITY", "RESIDUAL")
    return u.shape


@pytest.mark.parametrize("file_w", [False, True], ids=["continuity", "file"])
def test_rt1_slot_bytes_equal_the_formula(file_w):
    """Ledger bytes of one slot (tag "ring"): 4*2*K*ny*nx + 8*(K+1)*ny*nx, plus 4*K*ny*nx once for the FILE staging array (PB3: only
    differences of current_bytes are compared)."""
    K, ny, nx = _shape()
    before = ci.device_memory_usage()
    slots, w_staging = ci.allocate_record_slots(1, K, ny, nx, file_w=file_w)
    after = ci.device_memory_usage()
    want = 4 * 2 * K * ny * nx + 8 * (K + 1) * ny * nx + (4 * K * ny * nx if file_w else 0)
    if not file_w:
        assert want == 117_539_760, "Peru record bytes of RT1"
    assert after.current_bytes - before.current_bytes == want, (after.current_bytes - before.current_bytes, want)
    assert after.by_tag.get("ring", 0) - before.by_tag.get("ring", 0) == want
    assert (w_staging is not None) == file_w
    assert slots[0].record == -1 and slots[0].u.dtype == np.float32 and slots[0].w.dtype == np.float64
    assert slots[0].u.shape == (K, ny, nx) and slots[0].w.shape == (K + 1, ny, nx)
    assert slots[0].temp is None and slots[0].salt is None
    del slots, w_staging


def test_load_record_refuses_before_any_copy():
    """ValueError before any copy: u or v not float32 of the slot's shape; FILE without w_file_up / w_staging, CONTINUITY with either
    given. The slot keeps record -1 (nothing was issued)."""
    cuda = G.cuda_module()
    gm = G.gpu_step_mesh()
    u, v, _, w_file = G.cpu_record(0, "FILE", "RESIDUAL")
    u32, v32 = u.astype(np.float32), v.astype(np.float32)
    K, ny, nx = u32.shape
    slots, w_staging = ci.allocate_record_slots(1, K, ny, nx, file_w=True)
    cont_slots, _ = ci.allocate_record_slots(1, K, ny, nx)
    stream = cuda.stream()
    cont, res, fil = G.wsource("CONTINUITY"), G.wsurface("RESIDUAL"), G.wsource("FILE")
    cases = [
        (cont_slots[0], u, v32, cont, {}),                                   # float64 u
        (cont_slots[0], u32, v32[:, :-1, :], cont, {}),                      # wrong shape
        (slots[0], u32, v32, fil, {}),                                       # FILE without w_file_up / w_staging
        (slots[0], u32, v32, fil, {"w_file_up": w_file}),                    # FILE without w_staging
        (cont_slots[0], u32, v32, cont, {"w_file_up": w_file}),              # CONTINUITY with w_file_up
    ]
    for slot, uu, vv, src, kw in cases:
        with pytest.raises(ValueError):
            ci.load_record(slot, 5, uu, vv, gm, src, res, stream, **kw)
        assert slot.record == -1, "a refused call must not touch the slot"
    stream.synchronize()


# ------------------------------------------------------------------------------------------------- FK5
def _arrays_of(obj, depth=0, seen=None, path="search"):
    """(path, ndarray-like) of every array reachable from obj: NumPy arrays and device arrays (copy_to_host) alike."""
    seen = set() if seen is None else seen
    out = []
    if id(obj) in seen or depth > 6 or obj is None:
        return out
    seen.add(id(obj))
    if isinstance(obj, np.ndarray):
        return [(path, obj, False)]
    if hasattr(obj, "copy_to_host") and hasattr(obj, "shape") and hasattr(obj, "dtype"):
        return [(path, obj, True)]
    if isinstance(obj, (str, bytes, int, float, bool, np.generic)):
        return out
    if isinstance(obj, dict):
        for k, v in obj.items():
            out += _arrays_of(v, depth + 1, seen, f"{path}[{k!r}]")
    elif isinstance(obj, (list, tuple, set)):
        for i, v in enumerate(obj):
            out += _arrays_of(v, depth + 1, seen, f"{path}[{i}]")
    elif hasattr(obj, "__dict__") or hasattr(obj, "__slots__"):
        names = list(getattr(obj, "__dict__", {})) + list(getattr(obj, "__slots__", ()))
        for k in names:
            if k.startswith("__"):
                continue
            try:
                v = getattr(obj, k)
            except Exception:
                continue
            out += _arrays_of(v, depth + 1, seen, f"{path}.{k}")
    return out


def _key(a):
    a = np.ascontiguousarray(a)
    return (a.dtype.str, a.shape, a.tobytes())


def test_fk5_uploaded_statics_equal_the_cpu_arrays_bit_for_bit(record_property):
    import parcels.gpu.step.interfaces as si
    gm = G.gpu_step_mesh()
    cpu = si.build_step_mesh(p2lib.get_mesh())                          # input builder (CR7): the CPU statics
    cpu_keys = {_key(a) for _, a, _ in _arrays_of(cpu.search, path="cpu.search")}
    assert cpu_keys, "the CPU search structure holds no array (test defect)"
    found = _arrays_of(gm.search, path="gpu.search")
    dev = [(p, a) for p, a, is_dev in found if is_dev]
    record_property("n_device_arrays", len(dev))
    record_property("device_bytes", int(sum(a.dtype.itemsize * int(np.prod(a.shape)) for _, a in dev)))
    assert dev, "FK5: the GPU StepMesh.search holds no device array (the statics must be uploaded at build_step_mesh)"
    bad = []
    for p, a in dev:
        host = a.copy_to_host()
        if _key(host) not in cpu_keys:
            bad.append(f"{p} {host.dtype} {host.shape}")
    assert not bad, f"{len(bad)} uploaded arrays equal no CPU static bit for bit: {bad[:5]}"
    usage = ci.device_memory_usage()
    assert 0 < usage.by_tag.get("static", 0) <= 500_000_000, "B5: statics <= 500 MB, ledger tag 'static'"


def test_fk5_host_fields_of_the_gpu_step_mesh_equal_the_cpu_build_bit_for_bit():
    import parcels.gpu.step.interfaces as si
    gm = G.gpu_step_mesh()
    cpu = si.build_step_mesh(p2lib.get_mesh())
    for name in ("elem_ji", "corner_lon", "corner_lat"):
        a, b = np.asarray(getattr(gm, name)), np.asarray(getattr(cpu, name))
        assert a.dtype == b.dtype and a.shape == b.shape and a.tobytes() == b.tobytes(), name
    assert gm.n_wet == cpu.n_wet
