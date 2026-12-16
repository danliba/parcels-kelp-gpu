"""P3a G2.3a kernel_plugin (tolerances.yaml P3a.G2.3a kernel_plugin; MERGE_SPEC v1.41 AU2, v1.24 K1, K2, K9, v1.18 PK3). Boolean.

K1: `parcels.kernels.AdvectionRK4_3D_KELP is parcels.kelp.run.interfaces.AdvectionRK4_3D_KELP`, a `types.FunctionType`; a direct call
raises RuntimeError naming ParticleSet.execute. K2 (W10, 10 main-set particles, default config (continuity + fixw), one step): [KELP] and [KELP, user] run;
[user, KELP], [KELP, KELP], [KELP, AdvectionRK4_3D], [KELP, DiffusionUniformKh] raise ValueError; the message names both kernels
where a stock advection / diffusion kernel clashes with the KELP kernel (K2: "ValueError naming both") and the KELP kernel where it
is misplaced or repeated ([user, KELP], [KELP, KELP]; K2 asks for a ValueError only). K9: a monkeypatched `fieldset.UVW.__getitem__` and `fieldset.UV.__getitem__`
(patched on the vector-field class, because dunder lookup bypasses an instance attribute) that raise are never called during a
KELP-path step (a control shows the patch is effective: the stock kernel raises it). PK3 static scan: no `import kelp` / `from kelp`
in src/parcels.

Expected to PASS on the merged Phase 2 code (AU2: "follows (audit probe); test only"): not stub failures (listed with the reason in
the P3-T4b report).
"""
import ast
import types

import numpy as np
import pytest

import p2lib
import parcels
import parcels.kelp.run.interfaces as ri
from p0lib import REPO

DT = p2lib.DT


def _pset(fieldset=None, n=10):
    lon, lat, z = p2lib.release_set()[:n].T
    return parcels.ParticleSet(fieldset=fieldset or p2lib.shared_fieldset(), x=lon.copy(), y=lat.copy(), z=z.copy())


def _execute(tmp_path, kernels, fieldset=None):
    pset = _pset(fieldset)
    with p2lib.kelp_env(config=p2lib.default_config(tmp_path)):
        pset.execute(kernels, dt=DT, runtime=DT, verbose_progress=False)
    return pset


def UserKernel(particles, fieldset):                      # noqa: N802
    UserKernel.calls += 1


UserKernel.calls = 0


def test_k1_one_kernel_object_a_plain_function_and_a_direct_call_is_refused():
    assert parcels.kernels.AdvectionRK4_3D_KELP is ri.AdvectionRK4_3D_KELP
    assert isinstance(ri.AdvectionRK4_3D_KELP, types.FunctionType)
    assert ri.AdvectionRK4_3D_KELP.__name__ == "AdvectionRK4_3D_KELP"
    with pytest.raises(RuntimeError) as ei:
        ri.AdvectionRK4_3D_KELP(None, None)
    assert "ParticleSet.execute" in str(ei.value)


def test_k2_kelp_alone_and_kelp_then_a_user_kernel_run_one_step(tmp_path):
    p = _execute(tmp_path, [ri.AdvectionRK4_3D_KELP])
    assert (ri.kelp_state(p).kelp_status == 1).all()
    UserKernel.calls = 0
    p = _execute(tmp_path, [ri.AdvectionRK4_3D_KELP, UserKernel])
    assert UserKernel.calls == 1
    assert (ri.kelp_state(p).kelp_status == 1).all()


@pytest.mark.parametrize("kernels,names", [
    (lambda: [UserKernel, ri.AdvectionRK4_3D_KELP], ("AdvectionRK4_3D_KELP",)),
    (lambda: [ri.AdvectionRK4_3D_KELP, ri.AdvectionRK4_3D_KELP], ("AdvectionRK4_3D_KELP",)),
    (lambda: [ri.AdvectionRK4_3D_KELP, parcels.kernels.AdvectionRK4_3D], ("AdvectionRK4_3D_KELP", "AdvectionRK4_3D")),
    (lambda: [ri.AdvectionRK4_3D_KELP, parcels.kernels.DiffusionUniformKh], ("AdvectionRK4_3D_KELP", "DiffusionUniformKh")),
], ids=["user_first", "kelp_twice", "kelp_and_stock_rk4", "kelp_and_diffusion"])
def test_k2_refused_kernel_lists_raise_value_error_naming_both_kernels(tmp_path, kernels, names):
    with pytest.raises(ValueError) as ei:
        _execute(tmp_path, kernels())
    msg = str(ei.value)
    for n in names:
        assert n in msg, f"{n!r} not named in {msg!r}"


@pytest.mark.parametrize("which", ["UVW", "UV"])
def test_k9_the_fieldset_vector_field_interpolator_is_never_called_on_the_kelp_path(tmp_path, monkeypatch, which):
    fs = p2lib.make_fieldset()
    field = getattr(fs, which, None)
    assert field is not None, f"fieldset.{which} does not exist"
    calls = []

    def raiser(self, *a, **k):
        calls.append(1)
        raise RuntimeError(f"fieldset.{which}.__getitem__ called")

    monkeypatch.setattr(type(field), "__getitem__", raiser)
    # control: the stock kernel reaches the patched interpolator
    ctl = _pset(fs, n=3)
    with pytest.raises(Exception):
        ctl.execute(parcels.kernels.AdvectionRK4_3D, dt=DT, runtime=DT, verbose_progress=False)
    assert calls, "the control did not reach the monkeypatched __getitem__ (the patch is ineffective)"
    calls.clear()
    pset = _execute(tmp_path, [ri.AdvectionRK4_3D_KELP], fieldset=fs)
    assert calls == [], f"fieldset.{which}.__getitem__ was called {len(calls)} times on the KELP path"
    assert (ri.kelp_state(pset).kelp_status == 1).all()


def test_pk3_no_kelp_import_in_src_parcels():
    bad = []
    for p in sorted((REPO / "src" / "parcels").rglob("*.py")):
        if "__pycache__" in p.parts:
            continue
        for n in ast.walk(ast.parse(p.read_text(), str(p))):
            if isinstance(n, ast.Import):
                bad += [f"{p.relative_to(REPO)}:{n.lineno}: import {a.name}" for a in n.names if a.name == "kelp" or a.name.startswith("kelp.")]
            elif isinstance(n, ast.ImportFrom) and n.level == 0 and n.module and (n.module == "kelp" or n.module.startswith("kelp.")):
                bad.append(f"{p.relative_to(REPO)}:{n.lineno}: from {n.module} import ...")
    assert not bad, bad
