"""G6.7 prototype_replay (tolerances.yaml P6.G6.7 prototype_replay; MERGE_SPEC v1.93 VG7, v1.82 MB5, v1.83 BS6; D-270 F1). DRAFT (P6-T2c).

SKIPS while F-PROTO does not exist: the release set of the October 2013 prototype (M31 forcing, continuity + fixw) is made at BUILD task 6
after the human defines Exp A / B (OPEN-P6-17, parked, D-268 (2)); `_bglib.proto_problems()` lists what is missing and the skip message
says so. When F-PROTO exists the test RUNS (no skip) and a missing piece fails it.

The CPU-vs-GPU rule of the prototype (OPEN-P6-1 (a), D-270 F1): a GPU run with the test capture (`BioCapture` inside `BiologyLaunch`,
v1.95) records, at every step, the pre-biology state of every evaluated slot (post-kinematic lon, lat, z, the end element, kelp_status
before / after the kinematic step, failure_reason, the biology columns before B); the CPU twin `bio_apply` / `bio_record_exit` applied to
that captured state, with the step's tracers, Kz records, sun table, constants and scalars, must give the GPU's post-step z, codes and every
biology column bitwise (NaN == NaN, MB3): count of mismatching (step, particle, column) == 0, abs 0, at EVERY step of the run (>= 3 days).
Whole CPU and GPU runs are never compared bit for bit here (G6.8, statistically).

The capture driver `_capture_prototype_run` is the part that needs the BUILD. How the capture is switched on is DECIDED (VG7, precision
2026-12-17, P6-T1g, reason D-276 Q5, gap G-3; aligned P6-T2f): there is no run-path switch (`ParticleSet.execute` always passes
`BiologyLaunch.capture = None`); the driver steps the GPU build itself, as P4's per-step tests do (v1.58 CR7 input builders): per step
`ci.device_step(..., bio_hook=BiologyLaunch(..., capture=allocate_bio_capture(capacity, numpy.float32)))` with the step's records, tracer and
Kz slots, sun table, `bio_step_scalars` and constants built by the same public host functions the run path uses, and the capture
downloaded after the step. It is specified in its docstring and completed against the implementation at BUILD task 6. Until then, with
F-PROTO present, it FAILS with that message (never passes silently).
"""
import numpy as np
import pytest

import parcels.gpu.bio.interfaces as bi
import _biolib as BL
import _bglib as G


def _capture_prototype_run(proto: dict) -> list[dict]:
    """Specification (BUILD task 6 completes it): run the prototype on the GPU build for proto["steps"] steps of proto["dt"], F-PROTO's
    release set, the scenario's [biology] settings, stepping the device itself (VG7 G-3, D-276 Q5): per step
    `device_step(..., bio_hook=BiologyLaunch(..., capture=allocate_bio_capture(capacity, numpy.float32)))`, the capture downloaded after
    the step (no run-path switch exists or is added). Returns one dict per step with
    arrays aligned over the evaluated slots: slots, particle_id, lon, lat, z (captured, pre-B), status_before, status_after, reason_after,
    elem_end, pre_<column> for the seven biology columns (captured, pre-B), the GPU's post-step post_z, post_status, post_reason and
    post_<column> for the seven biology columns, and the objects the step used: tracer_a, tracer_b (RecordTracer), kz_a, kz_b (KzRecord or None), nsub_const (or None), sun (SunTable or None), scalars
    (BioStepScalars), constants (BiologyConstants)."""
    pytest.fail("F-PROTO exists but the capture driver of test_g67_prototype_replay is not completed (needs the BUILD: device_step with "
                "bio_hook=BiologyLaunch(..., capture=allocate_bio_capture(capacity, numpy.float32)), VG7 G-3); complete "
                "`_capture_prototype_run` at BUILD task 6")


def test_prototype_replay_cpu_twin_on_captured_state_equals_gpu_bitwise_at_every_step(record_property):
    problems = G.proto_problems()
    if problems:
        pytest.skip("F-PROTO does not exist yet (made at BUILD task 6 after the human defines Exp A/B, OPEN-P6-17): " + "; ".join(problems[:3]))
    assert G.tol("prototype_replay")["abs"] == 0 and G.tol("prototype_replay")["rel"] == 0
    assert not G.nan_rule_problems()
    proto = G.proto_scenario()
    assert proto["steps"] >= 3 * 72, "the prototype runs at least 3 simulated days (tolerances.yaml horizon)"
    steps = _capture_prototype_run(proto)
    assert len(steps) == proto["steps"]
    sm = BL.smesh()
    mismatches, n_pairs, first = 0, 0, None
    for n, c in enumerate(steps):
        bsoa = bi.BiologySoA(**{k: np.array(c[f"pre_{k}"]) for k in G.BIO_COLUMNS})
        every = np.arange(len(c["particle_id"]), dtype=np.int64)
        alive = (c["status_before"] == G.ALIVE) & (c["status_after"] == G.ALIVE)
        al = every[alive]                                   # B runs only for slots ALIVE before and after the kinematic step (BS7)
        zc, sc, rc = bi.bio_apply(sm, bsoa, al, c["particle_id"][al], c["lon"][al], c["lat"][al], c["z"][al], c["status_after"][al],
                                  c["reason_after"][al], c["tracer_a"], c["tracer_b"], c["kz_a"], c["kz_b"], c["nsub_const"], c["sun"],
                                  c["constants"], c["scalars"], elem_end=c["elem_end"][al])
        bi.bio_record_exit(bsoa, every, c["status_before"], c["status_after"])      # ALIVE -> OUTSIDE (BS6 (3))
        z_ref, st_ref, rs_ref = c["z"].copy(), c["status_after"].copy(), c["reason_after"].copy()
        z_ref[al], st_ref[al], rs_ref[al] = zc, sc, rc
        cols = {"z": (z_ref, c["post_z"]), "kelp_status": (st_ref, c["post_status"]), "failure_reason": (rs_ref, c["post_reason"])}
        for k in G.BIO_COLUMNS:
            cols[k] = (np.asarray(getattr(bsoa, k)), np.asarray(c[f"post_{k}"]))
        for k, (a, b) in cols.items():
            m = G.n_mismatch(a, b)
            mismatches += m
            if m and first is None:
                first = (n, k)
        n_pairs += len(c["particle_id"])
    record_property("mismatching_step_particle_column", mismatches)
    record_property("step_particle_pairs", n_pairs)
    assert mismatches == 0, f"{mismatches} mismatching (step, particle, column); first at {first}"
