"""P4a G2.3b cpu_path_no_cuda (tolerances.yaml P4a.G2.3b cpu_path_no_cuda; MERGE_SPEC v1.53 CX1, CX2, v1.47 DM1, DM5, DM6, DM7).

This suite is gpu: false on purpose (P0-AUDIT L-8): a CUDA context opened here, outside the GPU lock, is the failure these cases
guard against. Every import case runs in a FRESH interpreter (orchestra/bin/run python -c; never check.py, MP3).
  (1) CX1: PARCELS_KELP_DEVICE unset, `import parcels`, a 1-step CPU KELP-path execute of 10 particles on W10, then
      `"numba.cuda" in sys.modules` is False; the C6 INFO line of that run has a
      whitespace-separated field exactly `device=cpu` (DM5; the field's value is checked, not its position, because v1.72 AO2
      appends ` output_mode=<value>`; D-180 B, P5-T4e).
  (2) DM1 / DM6 / CX1: importing parcels.gpu.device.interfaces, parcels.gpu.rng.interfaces and (while its implementation module
      parcels.gpu.cuda._step does not exist: unbound) parcels.gpu.cuda.interfaces, and the CPU-path modules (parcels, every
      parcels.kelp.* module, parcels.gpu.interfaces, parcels.gpu.step), leaves "numba.cuda" out of sys.modules. Once
      parcels.gpu.cuda._step exists, importing parcels.gpu.cuda.interfaces binds it and it may import numba.cuda at module level
      (DM6, CX2), so that one module is then not asserted (the tolerances.yaml wording "(bound or not)" is wider than DM6 and
      v1.47 DM1; reported as a contract question).
  (3) CX2: a fresh interpreter imports numba.cuda, replaces numba.cuda.cudadrv.devices.get_context by a function that raises, then
      imports parcels.gpu.cuda._step and every module of device_kernels(): the imports succeed. Fails with ImportError /
      NotImplementedError until BUILD P4-B2 (never skips).
  (4) DM5: resolve_device({}) == "cpu"; {"PARCELS_KELP_DEVICE": "cuda"} == "cuda"; "CUDA" and "" raise ValueError naming the variable
      and the value.
  (5) DM7 (D-110; placed here by P4-T4b: the v1.66 gate map lists G2.3b for CX1 / CX2 / DM6, and DM7 amends DM6; needs the conductor's
      gate-map confirmation): in a fresh subprocess with numpy.row_stack deleted first, `import parcels.gpu.cuda` sets it to
      numpy.vstack and leaves "numba.cuda" out of sys.modules; with a sentinel assigned to numpy.row_stack first, it is unchanged.
"""
import json
import os
import subprocess
import textwrap

import pytest

from p0lib import REPO

DEVICE_ENV = "PARCELS_KELP_DEVICE"


def _child(code: str, timeout=1800, env_extra=None) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if not k.startswith("PARCELS_KELP_") and k != "NUMBA_DISABLE_JIT"}
    env.update(env_extra or {})
    return subprocess.run([str(REPO / "orchestra" / "bin" / "run"), "python", "-c", textwrap.dedent(code)], cwd=REPO, env=env,
                          capture_output=True, text=True, timeout=timeout)


def _json_line(p: subprocess.CompletedProcess):
    assert p.returncode == 0, f"child failed (rc {p.returncode}):\n{p.stdout[-1500:]}\n{p.stderr[-2500:]}"
    lines = [ln for ln in p.stdout.splitlines() if ln.startswith("RESULT ")]
    assert lines, f"no RESULT line:\n{p.stdout[-1500:]}\n{p.stderr[-1500:]}"
    return json.loads(lines[-1][len("RESULT "):])


# ------------------------------------------------------------------------------------------------- (1) the CPU path
CPU_RUN = """
    import json, sys, tempfile
    sys.path.insert(0, %r)
    from pathlib import Path
    import p2lib
    import parcels
    import parcels.kelp.run.interfaces as ri
    rel = p2lib.release_set()[:10]
    pset = p2lib.make_pset(p2lib.shared_fieldset(), rel[:, 0], rel[:, 1], rel[:, 2])
    with tempfile.TemporaryDirectory() as tmp, p2lib.kelp_env(config=p2lib.default_config(Path(tmp))), p2lib.capture_logs() as lines:
        p2lib.execute(pset, [ri.AdvectionRK4_3D_KELP], 1)
    c6 = [ln for ln in lines if "mesh_path=" in ln and "w_source=" in ln]
    print("RESULT " + json.dumps({"cuda": "numba.cuda" in sys.modules, "c6": c6[-1].rstrip() if c6 else None,
                                  "device_env": %r in __import__("os").environ}))
"""


def test_cx1_a_cpu_kelp_execute_never_imports_numba_cuda_and_the_c6_line_ends_with_device_cpu():
    p = _child(CPU_RUN % (str(REPO / "tests" / "contract"), DEVICE_ENV))
    r = _json_line(p)
    assert r["device_env"] is False, "the child must run with PARCELS_KELP_DEVICE unset"
    assert r["cuda"] is False, '"numba.cuda" is in sys.modules after a CPU KELP-path execute (CX1)'
    assert r["c6"] is not None and "device=cpu" in r["c6"].split(), \
        f"C6 line has no whitespace-separated field exactly `device=cpu` (D-180 B): {r['c6']}"


# ------------------------------------------------------------------------------------------------- (2) imports
IMPORTS = """
    import importlib, importlib.util, json, pkgutil, sys
    out = {}
    def probe(name):
        importlib.import_module(name)
        out[name] = "numba.cuda" in sys.modules
    probe("parcels")
    import parcels.kelp
    for m in pkgutil.walk_packages(parcels.kelp.__path__, "parcels.kelp."):
        probe(m.name)
    probe("parcels.gpu.interfaces")
    probe("parcels.gpu.step")
    probe("parcels.gpu.step.interfaces")
    probe("parcels.gpu.rng.interfaces")
    probe("parcels.gpu.device.interfaces")
    probe("parcels.gpu.rng")
    probe("parcels.gpu.device")
    bound = importlib.util.find_spec("parcels.gpu.cuda._step") is not None
    probe("parcels.gpu.cuda.interfaces")
    print("RESULT " + json.dumps({"probes": out, "cuda_bound": bound}))
"""


@pytest.fixture(scope="module")
def import_probe():
    return _json_line(_child(IMPORTS))


@pytest.mark.parametrize("module", ["parcels", "parcels.gpu.interfaces", "parcels.gpu.step", "parcels.gpu.step.interfaces",
                                    "parcels.gpu.rng", "parcels.gpu.device"])
def test_cx1_cpu_path_packages_leave_numba_cuda_out_of_sys_modules(import_probe, module):
    assert module in import_probe["probes"], f"{module} was not probed"
    assert import_probe["probes"][module] is False, f'importing {module} put "numba.cuda" in sys.modules'


def test_cx1_every_parcels_kelp_module_leaves_numba_cuda_out_of_sys_modules(import_probe):
    kelp = {m: v for m, v in import_probe["probes"].items() if m.startswith("parcels.kelp.")}
    assert any(m.endswith("interfaces") for m in kelp), kelp
    assert not [m for m, v in kelp.items() if v], f'parcels.kelp modules that import numba.cuda: {[m for m, v in kelp.items() if v]}'


@pytest.mark.parametrize("module", ["parcels.gpu.device.interfaces", "parcels.gpu.rng.interfaces"])
def test_dm1_dm6_device_and_rng_interfaces_bound_or_not_leave_numba_cuda_out(import_probe, module):
    assert import_probe["probes"][module] is False, f'importing {module} put "numba.cuda" in sys.modules'


def test_dm6_cuda_interfaces_unbound_leaves_numba_cuda_out(import_probe, record_property):
    record_property("cuda_interfaces_bound", import_probe["cuda_bound"])
    if import_probe["cuda_bound"]:
        # bound: parcels.gpu.cuda._step may import numba.cuda at module level (DM6, CX2): nothing to assert about numba.cuda here
        assert "parcels.gpu.cuda.interfaces" in import_probe["probes"]
        return
    assert import_probe["probes"]["parcels.gpu.cuda.interfaces"] is False, \
        'importing the unbound parcels.gpu.cuda.interfaces put "numba.cuda" in sys.modules'


# ------------------------------------------------------------------------------------------------- (3) no context at import
NO_CONTEXT = """
    import json, sys
    import numba.cuda
    import numba.cuda.cudadrv.devices as devices
    def boom(*a, **k):
        raise RuntimeError("a CUDA context was requested at import (CX2)")
    devices.get_context = boom
    import importlib
    step = importlib.import_module("parcels.gpu.cuda._step")
    import parcels.gpu.cuda.interfaces as ci
    mods = sorted({k.py_func.__module__ for k in ci.device_kernels()})
    for m in mods:
        importlib.import_module(m)
    print("RESULT " + json.dumps({"step": step.__name__, "modules": mods}))
"""


def test_cx2_importing_the_cuda_step_module_and_listing_the_kernels_creates_no_context():
    r = _json_line(_child(NO_CONTEXT))
    assert r["step"] == "parcels.gpu.cuda._step" and r["modules"], r


# ------------------------------------------------------------------------------------------------- (4) resolve_device
def test_dm5_resolve_device():
    from parcels.gpu.device.interfaces import DEVICE_ENV as name, resolve_device
    assert name == DEVICE_ENV
    assert resolve_device({}) == "cpu"
    assert resolve_device({DEVICE_ENV: "cpu"}) == "cpu"
    assert resolve_device({DEVICE_ENV: "cuda"}) == "cuda"
    for bad in ("CUDA", "", "gpu", "cuda "):
        with pytest.raises(ValueError) as ei:
            resolve_device({DEVICE_ENV: bad})
        msg = str(ei.value)
        assert DEVICE_ENV in msg and bad in msg, f"the message must name the variable and the value {bad!r}: {msg}"


def test_dm5_resolve_device_reads_the_process_environment_by_default(monkeypatch):
    from parcels.gpu.device.interfaces import resolve_device
    monkeypatch.delenv(DEVICE_ENV, raising=False)
    assert resolve_device() == "cpu"
    monkeypatch.setenv(DEVICE_ENV, "cuda")
    assert resolve_device() == "cuda"
    monkeypatch.setenv(DEVICE_ENV, "")
    with pytest.raises(ValueError):
        resolve_device()


# ------------------------------------------------------------------------------------------------- (5) DM7 shim
SHIM_DELETED = """
    import json, sys
    import numpy
    had = hasattr(numpy, "row_stack")
    if had:
        del numpy.row_stack
    assert not hasattr(numpy, "row_stack")
    import parcels.gpu.cuda
    print("RESULT " + json.dumps({"had": had, "is_vstack": numpy.row_stack is numpy.vstack, "cuda": "numba.cuda" in sys.modules}))
"""

SHIM_SENTINEL = """
    import json, sys
    import numpy
    sentinel = object()
    numpy.row_stack = sentinel
    import parcels.gpu.cuda
    print("RESULT " + json.dumps({"kept": numpy.row_stack is sentinel, "cuda": "numba.cuda" in sys.modules}))
"""


def test_dm7_the_shim_sets_row_stack_to_vstack_and_imports_no_numba_cuda():
    r = _json_line(_child(SHIM_DELETED))
    assert r["is_vstack"] is True, "numpy.row_stack is not numpy.vstack after `import parcels.gpu.cuda` (DM7)"
    assert r["cuda"] is False, '`import parcels.gpu.cuda` put "numba.cuda" in sys.modules (DM7, CX1, CX2)'


def test_dm7_the_shim_is_idempotent_a_present_row_stack_is_kept():
    r = _json_line(_child(SHIM_SENTINEL))
    assert r["kept"] is True, "the shim replaced an existing numpy.row_stack (DM7: it does nothing when the name exists)"
    assert r["cuda"] is False
