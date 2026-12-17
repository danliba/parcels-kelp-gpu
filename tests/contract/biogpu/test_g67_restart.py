"""G6.7 prototype_restart and prototype_rerun_permuted (tolerances.yaml P6.G6.7; MERGE_SPEC v1.83 BS12, v1.82 MB5; D-270 F1). DRAFT (P6-T2c).

SKIP while F-PROTO does not exist (made at BUILD task 6 after the human defines Exp A / B, OPEN-P6-17; see test_g67_prototype_replay.py):
the skip message says so; once F-PROTO exists the tests RUN.

prototype_restart: the prototype (F-PROTO release set, M31 forcing, continuity + fixw, the scenario's [biology] table) on the CPU build and on
the GPU build, each: an unbroken run (segment A, steps 0 - N), and a run to step N/2 with a checkpoint (B) resumed in a NEW process to step N
(C); every biology column, z, lon, lat, codes, state per particle_id of C equals A bitwise (N = 720 in the contract's text: checkpoint at step
360). Both through scripts/run_child.py (one process per segment); nothing is compared across builds.

prototype_rerun_permuted: the GPU run with the release rows shuffled (seeded permutation; ids are assigned in creation order, I1, so new
id k is the particle that the default run holds as id perm[k], as tests/contract/gpu/test_g42_rerun.py maps it) against the default GPU run,
per particle: every biology column, lon, lat, z, codes bitwise. CONTRACT GAP G-2 (reported): the random-walk draws are keyed by
particle_id (BS13, I5), so a creation-order shuffle changes the ids and with them the draws; the entry's reason ("G4.2's rule: slot and
launch order cannot matter; draws keyed by particle_id") needs a shuffle of SLOTS that keeps the ids, and the contract names no way to make
one through the public API (no id argument of ParticleSet, no slot control). The test states the contract's claim with the G4.2 mapping and
will fail for any biology that draws, until the architect defines how slots are permuted with ids kept; Kz-constant-zero scenarios have no
draw effect.
"""
import json

import numpy as np
import pytest

import _bglib as G

DEVICES = ("cpu", "cuda")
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
    total = int(sc["steps"])
    out = {"skip": False, "total": total}
    for dev in DEVICES:
        o = d / dev
        res = G.segments(dev, o, G.PROTO_ROOT / "release.npz", biology_json=bj, total=total)
        out[dev] = {"rc": [(t, p.returncode, G.child_tail(p)) for t, p in res], "dir": o}
    o = d / "cuda_perm"
    res = G.segments("cuda", o, G.PROTO_ROOT / "release.npz", biology_json=bj, permutation=20131001, total=total, only="A")
    out["perm"] = {"rc": [(t, p.returncode, G.child_tail(p)) for t, p in res], "dir": o}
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
    for run in (proto_runs["cuda"], proto_runs["perm"]):
        for tag, rc, tail in run["rc"]:
            assert rc == 0, f"segment {tag}: {tail}"
    total = proto_runs["total"]
    default = _by_id(G.load_npz(proto_runs["cuda"]["dir"] / f"A_s{total}.npz"))
    perm_dump = _by_id(G.load_npz(proto_runs["perm"]["dir"] / f"A_s{total}.npz"))
    perm = np.array(json.loads((proto_runs["perm"]["dir"] / "A_info.json").read_text())["release_perm"], np.int64)
    assert not np.array_equal(perm, np.arange(len(perm))), "the permutation must move the particles"
    # new id k is the particle that the default run holds as id perm[k] (ids are assigned in creation order, I1)
    bad = {k: G.n_bits(perm_dump[k], default[k][perm]) for k in COLS}
    assert not any(bad.values()), f"slot-permuted rerun differs from the default run per particle: {bad} (see CONTRACT GAP G-2)"
