"""G6.7 prototype_restart and prototype_rerun_permuted (tolerances.yaml P6.G6.7; MERGE_SPEC v1.83 BS12, v1.82 MB5; D-270 F1). DRAFT (P6-T2c).

SKIP while F-PROTO does not exist (made at BUILD task 6 after the human defines Exp A / B, OPEN-P6-17; see test_g67_prototype_replay.py):
the skip message says so; once F-PROTO exists the tests RUN.

prototype_restart: the prototype (F-PROTO release set, M31 forcing, continuity + fixw, the scenario's [biology] table) on the CPU build and on
the GPU build, each: an unbroken run (segment A, steps 0 - N), and a run to step N/2 with a checkpoint (B) resumed in a NEW process to step N
(C); every biology column, z, lon, lat, codes, state per particle_id of C equals A bitwise (N = 720 in the contract's text: checkpoint at step
360). Both through scripts/run_child.py (one process per segment); nothing is compared across builds.

prototype_rerun_permuted (VG7 "How the permuted rerun keeps the ids", precision 2026-12-17, P6-T1g, reason D-276 Q5, gap G-2; aligned
P6-T2f): the GPU prototype's checkpoint B_ckpt.npz (written after its first execute call, CK1) is copied with ONE seeded permutation pi
of the slot index applied to every soa__<field> and bio__<column> member alike (FREE and RETIRED slots included; every other member
unchanged; copy[member] = original[member][pi]); the original and the copy are resumed (CK11) in NEW processes to the end, and per
particle_id every biology column, lon, lat, z and the codes are bitwise equal. Slots, the launch list and later release slots differ,
ids (so every draw, keyed by particle_id) are kept (MB5, I5). Both resumes run to the end of the whole prototype run (the
scenario's "steps"); the checkpoint is the one of the GPU restart run, written at step 360.

Horizons as tolerances.yaml P6.G6.7 states them (aligned by P6-T2x, D-316): restart 360 / 720 steps; permuted rerun the
whole prototype run.
"""
import json

import numpy as np
import pytest

import _bglib as G

DEVICES = ("cpu", "cuda")
RESTART_STEPS = 720          # tolerances.yaml P6.G6.7 prototype_restart: checkpoint at step 360, resume to step 720
CHILD_TIMEOUT_S = 14400.0    # one segment of the full prototype (220,000 larvae)
BIO = ("bio__bio_stage", "bio__bio_cause", "bio__bio_age_steps", "bio__bio_stage_steps", "bio__bio_length", "bio__bio_out_steps",
       "bio__bio_temperature")
COLS = ("soa__lon", "soa__lat", "soa__z", "soa__kelp_status", "soa__failure_reason", "soa__state") + BIO


def _skip_without_proto():
    problems = G.proto_problems()
    if problems:
        pytest.skip("F-PROTO does not exist yet (made at BUILD task 6 after the human defines Exp A/B, OPEN-P6-17): " + "; ".join(problems[:3]))


def _by_id(d: dict) -> dict:
    occ = G.occupied(d)
    pid = d["soa__particle_id"][occ]
    order = np.argsort(pid, kind="stable")
    out = {c: d[c][occ][order] for c in COLS}
    out["particle_id"] = pid[order]
    return out


@pytest.fixture(scope="module")
def proto_runs(tmp_path_factory):
    """{device: {"A": dict, "B": ..., "C": ..., "rc": [...]}} + {"perm": ...}; nothing asserts here (the tests do)."""
    if G.proto_problems():
        return {"skip": True}
    d = tmp_path_factory.mktemp("g67")
    sc = G.proto_scenario()
    bj = G.proto_biology_json(d / "biology.json")
    kw = dict(biology_json=bj, scenario=G.PROTO_ROOT / "scenario.json", timeout=CHILD_TIMEOUT_S)
    out = {"skip": False, "total": RESTART_STEPS, "full": int(sc["steps"])}
    for dev in DEVICES:
        o = d / dev
        res = G.segments(dev, o, G.PROTO_ROOT / "release.npz", total=RESTART_STEPS, **kw)
        out[dev] = {"rc": [(t, p.returncode, G.child_tail(p)) for t, p in res], "dir": o}
    # VG7 G-2: the GPU run's checkpoint (step 360) and a slot-permuted COPY of it, each resumed in a new process to the end
    # of the prototype run
    ckpt = out["cuda"]["dir"] / "B_ckpt.npz"
    for key, name in (("default", "cuda_full"), ("perm", "cuda_perm")):
        (d / name).mkdir()
        out[key] = {"rc": [], "dir": d / name, "pi": np.arange(0)}
    if ckpt.is_file():
        copy = out["perm"]["dir"] / "B_ckpt_perm.npz"
        out["perm"]["pi"] = G.permute_checkpoint(ckpt, copy, 20131001)
        for key, c in (("default", ckpt), ("perm", copy)):
            p = G.resume_segment("cuda", out[key]["dir"], c, total=out["full"], from_step=RESTART_STEPS // 2, **kw)
            out[key]["rc"] = [("C", p.returncode, G.child_tail(p))]
    return out


@pytest.mark.parametrize("device", DEVICES)
def test_prototype_restart_resume_equals_unbroken_run_bitwise_per_id(proto_runs, device):
    _skip_without_proto()
    assert G.tol("prototype_restart")["abs"] == 0
    r = proto_runs[device]
    for tag, rc, tail in r["rc"]:
        assert rc == 0, f"{device} segment {tag}: {tail}"
    total = proto_runs["total"]
    a = _by_id(G.load_npz(r["dir"] / f"A_s{total}.npz"))
    c = _by_id(G.load_npz(r["dir"] / f"C_s{total}.npz"))
    assert np.array_equal(a["particle_id"], c["particle_id"])
    bad = {k: G.n_bits(a[k], c[k]) for k in COLS}
    assert not any(bad.values()), f"{device}: resume (checkpoint at step {total // 2}) differs from the unbroken run: {bad}"
    assert set(np.unique(a["bio__bio_stage"]).tolist()) - {0} , "the prototype must hold living larvae at the end"


def test_prototype_rerun_with_permuted_release_equals_default_run_bitwise_per_particle(proto_runs):
    _skip_without_proto()
    assert G.tol("prototype_rerun_permuted")["abs"] == 0
    for run in (proto_runs["cuda"], proto_runs["default"], proto_runs["perm"]):
        assert run["rc"], "no segment was run (the checkpoint of the GPU prototype run is missing)"
        for tag, rc, tail in run["rc"]:
            assert rc == 0, f"segment {tag}: {tail}"
    total = proto_runs["full"]
    pi = proto_runs["perm"]["pi"]
    assert len(pi) > 1 and not np.array_equal(pi, np.arange(len(pi))), "the permutation must move the slots (soa__ / bio__ members of equal length)"
    # the ids are kept, so the two resumed runs are compared per particle_id (not per row)
    default = _by_id(G.load_npz(proto_runs["default"]["dir"] / f"C_s{total}.npz"))
    perm_dump = _by_id(G.load_npz(proto_runs["perm"]["dir"] / f"C_s{total}.npz"))
    assert np.array_equal(default["particle_id"], perm_dump["particle_id"])
    bad = {k: G.n_bits(perm_dump[k], default[k]) for k in COLS}
    assert not any(bad.values()), f"resume of the slot-permuted checkpoint differs from the resume of the original per particle_id: {bad}"
