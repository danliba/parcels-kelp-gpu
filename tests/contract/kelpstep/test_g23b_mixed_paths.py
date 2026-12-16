"""P4a G2.3b mixed_paths (tolerances.yaml P4a.G2.3b mixed_paths; MERGE_SPEC v1.63 MX1 (A1-2, input 12), v1.24 K2).

A set's path is fixed by its first `execute`. A set that has run on the KELP path, executed with a kernel list without
`AdvectionRK4_3D_KELP`, and a set that has run on the stock path, executed with a KELP-path list, raise ValueError at the start of
`execute`, before any particle, slot, clock, queue or file changes; the message names the set (class name and size), the refused
kernel list's names, the path the set is on and "MERGE_SPEC v1.63 MX1". Both builds (CPU here: the gpu suite has the device case).
Cases (W10, 10 particles, 1-2 steps, default config: continuity + fixw):
  (1) KELP 1-step execute, then execute([AdvectionRK4_3D]) with a new ParticleFile: ValueError with the items above; the new
      ParticleFile has no rows; kelp_state, the clock, the queue and Parcels' particle data are bitwise unchanged;
  (2) stock 1-step execute, then execute([AdvectionRK4_3D_KELP]): likewise (Parcels' data and the file unchanged);
  (3) KELP 1-step execute, then [KELP, a user kernel]: runs (the user kernel is called once, the clock advances to step 2).
"""
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import pytest

import p2lib
import parcels
import parcels.kelp.io.interfaces as kio
import parcels.kelp.run.interfaces as ri

N = 10


def _new_set():
    rel = p2lib.release_set()[:N]
    return p2lib.make_pset(p2lib.shared_fieldset(), rel[:, 0], rel[:, 1], rel[:, 2])


def _stock_kernels():
    return [parcels.kernels.AdvectionRK4_3D]


def _bits(a) -> bytes:
    a = np.ascontiguousarray(a)
    return repr((a.dtype.str, a.shape)).encode() + a.tobytes()


def _parcels_state(pset) -> dict:
    d = {f"data__{k}": _bits(v) for k, v in pset._data.items()}
    d.update({f"pos64__{k}": _bits(v) for k, v in pset._pos64.items()})
    d["len"] = len(pset)
    return d


def _kelp_state(pset) -> dict:
    d = _parcels_state(pset)
    soa = ri.kelp_state(pset)
    d.update({f"soa__{f}": _bits(getattr(soa, f)) for f in p2lib.SOA_FIELDS})
    q = kio.kelp_release_queue(pset)
    d.update({f"queue__{f}": _bits(getattr(q, f)) for f in ("particle_id", "lon", "lat", "z", "t_release")})
    c = kio.kelp_run_clock(pset)
    d["clock"] = (c.t_run_start, c.dt, c.t, c.step_next, c.next_id, c.capacity, c.lookahead_steps)
    return d


def _rows(path) -> int:
    path = Path(path)
    return pq.read_metadata(str(path)).num_rows if path.exists() else 0


def _refuse(pset, kernels, tmp_path, tag):
    """execute(kernels) with a new ParticleFile; -> (message of the ValueError, the file's path). Fails if nothing is raised."""
    pf = parcels.ParticleFile(tmp_path / f"refused_{tag}.parquet", outputdt=1200.0, mode="w")
    with pytest.raises(ValueError) as ei:
        pset.execute(kernels, dt=p2lib.DT, runtime=p2lib.DT, output_file=pf, verbose_progress=False)
    return str(ei.value), pf.path


def _message_items(msg, pset_cls, n, names, path_name):
    assert pset_cls in msg and str(n) in msg, f"the set (class name and size) is not named: {msg}"
    for k in names:
        assert k in msg, f"kernel {k!r} not named: {msg}"
    assert path_name in msg.lower(), f"the path the set is on ({path_name}) is not named: {msg}"
    assert "MERGE_SPEC v1.63 MX1" in msg, msg


def test_a_set_on_the_kelp_path_refuses_a_stock_kernel_list_before_any_change(tmp_path):
    pset = _new_set()
    with p2lib.kelp_env(config=p2lib.default_config(tmp_path)):
        p2lib.execute(pset, [ri.AdvectionRK4_3D_KELP], 1)
        before = _kelp_state(pset)
        msg, out = _refuse(pset, _stock_kernels(), tmp_path, "kelp_then_stock")
        after = _kelp_state(pset)
    _message_items(msg, type(pset).__name__, N, ["AdvectionRK4_3D"], "kelp")
    assert before["clock"][3] == 1, "the first execute ran one step"
    assert after == before, f"state changed by the refused call: {[k for k in before if before[k] != after[k]]}"
    assert _rows(out) == 0, "the refused call wrote rows to its ParticleFile"


def test_a_set_on_the_stock_path_refuses_a_kelp_kernel_list_before_any_change(tmp_path):
    pset = _new_set()
    p2lib.execute(pset, _stock_kernels(), 1)
    before = _parcels_state(pset)
    with p2lib.kelp_env(config=p2lib.default_config(tmp_path)):
        msg, out = _refuse(pset, [ri.AdvectionRK4_3D_KELP], tmp_path, "stock_then_kelp")
    after = _parcels_state(pset)
    _message_items(msg, type(pset).__name__, N, ["AdvectionRK4_3D_KELP"], "stock")
    assert after == before, f"Parcels data changed by the refused call: {[k for k in before if before[k] != after[k]]}"
    assert _rows(out) == 0, "the refused call wrote rows to its ParticleFile"
    with pytest.raises(ValueError):                                  # the set never got KELP state: the accessor refuses
        ri.kelp_state(pset)


def test_a_set_on_the_kelp_path_accepts_the_kelp_kernel_plus_a_user_kernel(tmp_path):
    calls = []

    def UserKernel(particles, fieldset):                              # noqa: N802 (Parcels kernel naming)
        calls.append(len(particles.particle_id))

    pset = _new_set()
    with p2lib.kelp_env(config=p2lib.default_config(tmp_path)):
        p2lib.execute(pset, [ri.AdvectionRK4_3D_KELP], 1)
        p2lib.execute(pset, [ri.AdvectionRK4_3D_KELP, UserKernel], 1)
        clock = kio.kelp_run_clock(pset)
    assert calls == [N], f"the user kernel was called with {calls} (one step, {N} particles expected)"
    assert clock.step_next == 2 and clock.t == 2 * p2lib.DT
