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

The capture driver `_capture_prototype_run` (completed by P6-T2x, D-316). How the capture is switched on is DECIDED (VG7,
precision 2026-12-17, P6-T1g, reason D-276 Q5, gap G-3; aligned P6-T2f): there is no run-path switch (`ParticleSet.execute` always
passes `BiologyLaunch.capture = None`); the driver steps the GPU build itself, as P4's per-step tests do (v1.58 CR7 input builders):
per step `ci.device_step(..., bio_hook=BiologyLaunch(..., capture=allocate_bio_capture(capacity, numpy.float32)))` with the step's
records, tracer and Kz slots, sun table, `bio_step_scalars` and constants built by the same public host functions the run path uses,
and the capture downloaded after the step. It does not observe the run path. It covers the prototype's modes only (clock day / night,
constant Kz, forward run) and fails on any other. The steps are handed to the test one at a time, so that 220,000 slots over the
whole run fit in memory: each captured step is compared and dropped.
"""
import datetime
import math

import numpy as np
import pytest

import parcels.gpu.bio.interfaces as bi
import _biolib as BL
import _bglib as G


class _CapturedSteps:
    """A sized, lazy sequence of the prototype's captured steps: iterating it runs the GPU build from step 0, one step per item."""

    def __init__(self, proto: dict):
        self.proto = proto

    def __len__(self) -> int:
        return int(self.proto["steps"])

    def __iter__(self):
        import xarray as xr
        from numba import cuda

        import parcels.gpu.cuda.bio.interfaces as gbi
        import parcels.gpu.cuda.interfaces as ci
        import parcels.kelp.interfaces as ki
        import parcels.kelp.run.interfaces as ri

        sc = self.proto
        dt = float(sc["dt"])
        st = bi.resolve_biology_table(sc["biology"])
        constants = bi.biology_constants(st, dt)
        if st.daynight_mode != "clock" or st.kz_source != "constant":
            pytest.fail("the G6.7 capture driver covers the prototype's modes only (daynight_mode clock, kz_source constant); "
                        f"the scenario has {st.daynight_mode!r} / {st.kz_source!r}")
        cfg = ri.resolve_run_config({"mesh_path": sc["mesh_path"], "w_source": "continuity", "w_surface": "fixw"})
        mesh = ki.convert_mesh(sc["mesh_path"])
        gm = ci.build_step_mesh(mesh)

        # the clock and the records (v1.16 T1, T2)
        file_times = np.asarray(sc["file_times_s"], np.float64)
        origin = datetime.datetime.fromisoformat(sc["date_utc"])
        origin_offset_s = float(origin.hour * 3600 + origin.minute * 60 + origin.second)
        vel = {k: xr.open_dataset(sc["forcing_stem"] + k + ".nc")[v] for k, v in (("U", "vozocrtx"), ("V", "vomecrty"))}
        u_time = vel["U"][vel["U"].dims[0]].values
        if not np.array_equal((u_time - u_time[0]) / np.timedelta64(1, "s"), file_times):
            pytest.fail("scenario.json file_times_s is not the time axis of the forcing files")

        def stored(kind, record):
            return np.ascontiguousarray(vel[kind][record].fillna(0.0).values)

        # the release set: slot = particle_id = release row (all written at once, PENDING until their release step)
        with np.load(G.PROTO_ROOT / "release.npz") as r:
            lon, lat, z, t = (np.array(r[k], np.float64) for k in ("lon", "lat", "z", "t_release_s"))
        n_slots = len(lon)
        t_run_start = float(t.min())
        soa = ri.allocate_soa(n_slots)
        slots = ri.release_into_soa(soa, lon, lat, z, t, 0)
        bsoa = bi.allocate_biology_soa(n_slots, np.float32)
        bi.release_biology(bsoa, slots, st)
        r_step = np.zeros(n_slots, np.int64)
        r_step[slots] = np.rint((t - t_run_start) / dt).astype(np.int64)
        releases = set(r_step.tolist())
        # built-in lifetime (BL2): retired at the end of step r + K_T - 1
        n_del = r_step + max(1, math.ceil(float(sc["lifetime_s"]) / abs(dt))) - 1

        K, ny, nx = BL.mesh().e3t.shape
        dsoa = ci.allocate_device_soa(n_slots)
        ci.soa_to_device(dsoa, soa)
        dbio = gbi.allocate_device_biology(n_slots, np.float32)
        gbi.biology_to_device(dbio, bsoa)
        nsub = bi.kz_substeps(float(constants.kz_constant), mesh, abs(dt), st.kz_substep_c_curv, st.kz_substep_c_jump,
                              st.kz_substep_max)[0]
        t_axes = np.concatenate([np.asarray(mesh.glamt, np.float64)[0, :], np.asarray(mesh.gphit, np.float64)[:, 0],
                                 np.asarray(mesh.gdept_1d, np.float64)])
        tables = gbi.upload_bio_tables(constants, nsub, ny, nx, t_axes)
        cap = gbi.allocate_bio_capture(n_slots, np.float32)
        zeros = np.zeros(n_slots, np.int8)

        ring, _ = ci.allocate_record_slots(2, K, ny, nx)
        for s in ring:
            s.temp = ci.device_alloc((K, ny, nx), np.float32, "ring")
        stream = cuda.stream()
        tracers = {}

        def resident(wanted):
            """The ring slots of the records `wanted` (velocity and temperature), loading what is missing."""
            for record in wanted:
                if any(s.record == record for s in ring):
                    continue
                slot = next(s for s in ring if s.record not in wanted)
                tracers.pop(slot.record, None)
                stream.synchronize()
                u, v = stored("U", record), stored("V", record)
                ci.load_record(slot, record, u, v, gm, cfg.w_source, cfg.w_surface, stream)
                tracers[record] = bi.build_record_tracer(st.temperature_file, st.temperature_variable, record, mesh)
                slot.temp.copy_to_device(tracers[record].temp)
                stream.synchronize()
            return [next(s for s in ring if s.record == record) for record in wanted]

        def host(a):
            return np.array(a.copy_to_host())

        for n in range(len(self)):
            now = t_run_start + n * dt
            if n in releases:                                    # S10: PENDING -> ACTIVE, NOT_RELEASED -> ALIVE
                pending = soa.slot_state == ri.SlotState.PENDING
                ri.activate_pending(soa, n, t_run_start, dt)
                new = np.nonzero(pending & (soa.slot_state == ri.SlotState.ACTIVE))[0].astype(np.int64)
                stream.synchronize()
                ci.soa_to_device(dsoa, soa, slots=new, columns=("kelp_status", "slot_state"))
            bracket = ri.resolve_time_bracket(now, file_times, "stop", 1)
            slot_a, slot_b = resident((bracket.idx_a, bracket.idx_b))
            scalars = ci.step_scalars(bracket, ri.velocity_payload(now, file_times, "stop", 1), dt, 1.0)
            bio = bi.bio_step_scalars(bracket, now, dt, n, constants, st, origin_offset_s)
            cap.status_before.copy_to_device(zeros)
            launch = gbi.BiologyLaunch(biology=dbio, tables=tables, constants=constants, scalars=bio, capture=cap)
            ci.device_step(dsoa, gm, slot_a, slot_b, scalars, stream=stream, bio_hook=launch)
            stream.synchronize()

            rows = np.nonzero(host(cap.status_before) == G.ALIVE)[0]
            c = {"slots": rows, "particle_id": host(dsoa.particle_id)[rows], "scalars": bio, "constants": constants,
                 "tracer_a": tracers[bracket.idx_a], "tracer_b": tracers[bracket.idx_b], "kz_a": None, "kz_b": None,
                 "nsub_const": nsub, "sun": None}
            for k in ("lon", "lat", "z", "status_before", "status_after", "reason_after", "elem_end"):
                c[k] = host(getattr(cap, k))[rows]
            for k in G.BIO_COLUMNS:
                c[f"pre_{k}"] = host(getattr(cap.biology, k))[rows]
                c[f"post_{k}"] = host(getattr(dbio, k))[rows]
            for k, col in (("post_z", dsoa.z), ("post_status", dsoa.kelp_status), ("post_reason", dsoa.failure_reason)):
                c[k] = host(col)[rows]

            done = np.nonzero((n_del == n) & (soa.slot_state == ri.SlotState.ACTIVE))[0].astype(np.int64)
            if len(done):                                        # BL4: ACTIVE -> RETIRED, nothing else
                soa.slot_state[done] = ri.SlotState.RETIRED
                ci.soa_to_device(dsoa, soa, slots=done, columns=("slot_state",))
            yield c


def _capture_prototype_run(proto: dict) -> _CapturedSteps:
    """Run the prototype on the GPU build for proto["steps"] steps of proto["dt"], F-PROTO's release set, the scenario's [biology]
    settings and built-in lifetime, M31 forcing, continuity + fixw, stepping the device itself (VG7 G-3, D-276 Q5): per step
    `device_step(..., bio_hook=BiologyLaunch(..., capture=allocate_bio_capture(capacity, numpy.float32)))`, the capture downloaded
    after the step (no run-path switch exists or is added). A sized, lazy sequence with one dict per step: arrays aligned over the
    evaluated slots: slots, particle_id, lon, lat, z (captured, pre-B), status_before, status_after, reason_after, elem_end,
    pre_<column> for the seven biology columns (captured, pre-B), the GPU's post-step post_z, post_status, post_reason and
    post_<column> for the seven biology columns, and the objects the step used: tracer_a, tracer_b (RecordTracer), kz_a, kz_b
    (KzRecord or None), nsub_const (or None), sun (SunTable or None), scalars (BioStepScalars), constants (BiologyConstants)."""
    return _CapturedSteps(proto)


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
    assert n_pairs > 0, "no larva was captured in any step"
    assert mismatches == 0, f"{mismatches} mismatching (step, particle, column); first at {first}"
