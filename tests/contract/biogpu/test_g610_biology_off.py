"""G6.10 biology_off_identity (tolerances.yaml P6.G6.10; MERGE_SPEC v1.83 BS14, v1.98 VG5a (a)-(f); D-270 F5, D-273 M7, D-276 Q1, D-281 F1,
F2). DRAFT (P6-T2c, aligned P6-T2f), not frozen.

The Phase 6 build run WITHOUT a [biology] table, on the CPU build and on the GPU build, through the scripts that made F-OFF
(scripts/run_child.py, the mechanics of oracle/p6/p6_off_run.py: segment A steps 0-72 straight, B steps 0-36 with a checkpoint, C a new
process resuming 36-72; output every 14400 s; default config continuity + fixw, no setting changed), against F-OFF r2 (the VG5a (c) starting
set, layout (f): group 1 the W10 10k set, ids 0-9999; group 2 the 108 F-E starts, ids 10000-10107; group 3 the coastal-adjacent starts, ids
from 10108; group 4 the dry-ring starts, after group 3). CPU build vs its own F-OFF, GPU build vs its own F-OFF, never CPU vs GPU (that is
P4.G4.1's). abs 0, rel 0, bitwise per particle_id (float64 by bits, NaN payloads included, integers by value).

Checked, per device and segment: per particle_id lon, lat, z, elem, kelp_status, failure_reason, state (mismatch counts for the subsets
all / edges (group 2) / coast (group 3) / ring (group 4)); every member of the state dump bit for bit EXCEPT the diagnostic `builds` member
(D-281 F1), which is held to RT8's rule (the same records and counts up to one trailing lookahead record); the output file (schema names
and types, field metadata, schema metadata except parcels_fork_commit, row order, every value; no bio_* column, no kelp_biology key); the
checkpoint (member names, values; no bio__ member; `meta` except created_utc and parcels_fork_commit); the C6 INFO line (and on the GPU the
device plan line); the GPU's device plan (bytes per slot 47, reservations output_staging 68 and biology 24, 139 B, tracers empty), launched
kernel names and launch counts per segment equal F-OFF's (names exact; `_kelp_step_kernel` and `_soa_scatter_kernel` counts exact;
`_w_record_kernel` equal or one trailing lookahead record apart, as RT8; today `_kelp_step_kernel` x 72, `_w_record_kernel` x 3,
`_soa_scatter_kernel` x 3 over A; no hooked variant, no biology kernel); no BiologySoA / biology settings object in the set (BS14 (3)); the
kelp_status values over EVERY OCCUPIED SLOT (slot_state PENDING, ACTIVE or RETIRED; FREE slots are the only ones excluded) are a subset of
{1, 3, 4}, so BEACHED 2 and DEAD 5 are never set, and the number of occupied slots equals the number of particles released by then (N minus
the release queue); C resumed == A straight, bitwise (builds excepted).

Self-checks of the starting set (VG5a (d)): every "in a dry-ring element" count uses the CPU `find_elements` on the dumped float64 lon / lat,
never soa__elem (-1 for occupied slots on both builds): every group-4 start in a dry-ring element at t = 0 and at step 72, ALIVE, count >= 50;
the S7 ring starts likewise, count >= 3; every group-3 start in its wet element at t = 0 (recorded, not required: group-3 starts in a dry-ring
element at a dump, 0 on this build); >= 1 OUTSIDE per open edge (S, N, W) and >= 1 with OUT_OF_BOUNDS 2; BEACHED and DEAD count 0.

Fixture: `_bglib.FOFF_ROOT` (ONE line) = <P6 root>/biology_off_r2 with layout (f): <cpu|cuda>_run1/{A,B,C}_call0.parquet, A_s72.npz,
B_s36.npz, C_s72.npz, B_ckpt.npz, A/B/C_info.json, release.npz (particle_id, lon, lat, z, t_release_s, group, subgroup, elem_start,
ring_start) and PROVENANCE.json. The P6 root is _biolib.P6_FIXTURE_ROOT (staging until the golden copy is complete and checked). Missing
pieces FAIL (assert) with the list of what is missing; the tests never skip.
"""
import json

import numpy as np
import pytest

import _bglib as G

DEVICES = ("cpu", "cuda")
SEGMENT_FILES = {"A": ("A_call0.parquet", "A_s72.npz", 72), "B": ("B_call0.parquet", "B_s36.npz", 36),
                 "C": ("C_call0.parquet", "C_s72.npz", 72)}


@pytest.fixture(scope="module")
def off_runs(tmp_path_factory):
    """{device: [(tag, CompletedProcess), ...], "dir_<device>": Path, "problems": [...]}: the three segments per device, started only when
    F-OFF is complete (nothing asserts here)."""
    problems = G.foff_problems()
    out = {"problems": problems}
    if problems:
        return out
    d = tmp_path_factory.mktemp("g610")
    for dev in DEVICES:
        o = d / dev
        out[f"dir_{dev}"] = o
        out[dev] = G.segments(dev, o, G.FOFF_ROOT / "release.npz")
    return out


def _need(off_runs):
    assert not off_runs["problems"], "F-OFF is not complete: " + "; ".join(off_runs["problems"][:6])


def test_foff_holds_the_extended_starting_set():
    """VG5a (c), (d), (f): the fixture's release table and PROVENANCE: N = n_total with groups 1-4 (10000 + 108 + coastal-adjacent + >= 50
    dry-ring starts), contiguous id ranges, release times, elem_start / ring_start by find_elements, S7's elements excluded from the
    ring list, every group-4 start in the ring at t = 0 and >= 3 S7 ring starts; per device the recorded counts and the run's particle
    count."""
    problems = G.foff_problems()
    assert not problems, "F-OFF is not complete: " + "; ".join(problems[:6])
    prov, rel = G.foff_provenance(), G.foff_release()
    layout = G.release_layout_problems(rel, prov)
    assert not layout, "; ".join(layout[:8])
    n = int(prov["n_total"])
    assert prov["n_dry_ring_starts"] >= 50
    for dev in DEVICES:
        p = prov[dev]
        assert p["n_dry_ring_starts_in_ring_t0"] == p["n_dry_ring_starts_in_ring_s72"] == prov["n_dry_ring_starts"], dev
        assert p["n_s7_in_dry_ring_s72"] >= 3 and p["n_beached"] == 0 and p["n_dead"] == 0, dev
        assert p["n_out_of_bounds"] >= 1 and all(p["n_outside_by_edge"][e] >= 1 for e in ("S", "N", "W")), (dev, p["n_outside_by_edge"])
        assert "find_elements" in (G.ring_count_method(prov, dev) or ""), G.ring_count_method(prov, dev)
        info = json.loads((G.FOFF_ROOT / f"{dev}_run1" / "A_info.json").read_text())
        assert info["n_particles"] == n, f"{dev}: F-OFF run released {info['n_particles']} != {n}"


@pytest.mark.parametrize("device", DEVICES)
def test_biology_off_identity(off_runs, device, record_property):
    _need(off_runs)
    assert G.tol("biology_off_identity")["abs"] == 0 and G.tol("biology_off_identity")["rel"] == 0
    # test of the test (D-281 F1): `_w_record_kernel` counts and `builds` accept one trailing lookahead record and nothing else; the other
    # kernel counts and the names are exact; the bitwise dump comparison skips only the diagnostic `builds` member
    assert not G.f1_rule_problems(), G.f1_rule_problems()
    for tag, p in off_runs[device]:
        assert p.returncode == 0, f"{device} segment {tag}: {G.child_tail(p)}"
    assert [t for t, _ in off_runs[device]] == ["A", "B", "C"]
    out, ref = off_runs[f"dir_{device}"], G.FOFF_ROOT / f"{device}_run1"
    prov, rel = G.foff_provenance(), G.foff_release()
    n_total = int(prov["n_total"])
    subsets = G.id_ranges(n_total, prov)
    dumps, problems, counts_total = {}, [], {}
    for tag, (pq_name, dump_name, step) in SEGMENT_FILES.items():
        got, want = G.load_npz(out / dump_name), G.load_npz(ref / dump_name)
        dumps[tag] = got
        pr, counts = G.dump_problems(got, want, subsets)
        problems += [f"{tag} dump: {x}" for x in pr]
        problems += [f"{tag} dump: {x}" for x in G.builds_problems(got, want)]         # D-281 F1: the lookahead rule, not bitwise
        counts_total[tag] = counts
        problems += [f"{tag} output: {x}" for x in G.parquet_problems(out / pq_name, ref / pq_name)]
        ginfo = json.loads((out / f"{tag}_info.json").read_text())
        rinfo = json.loads((ref / f"{tag}_info.json").read_text())
        problems += [f"{tag} info: {x}" for x in G.info_problems(ginfo, rinfo, device)]
        # VG5a (a): every occupied slot, FREE excluded; the checked count equals the particles released by then
        occ = G.occupied(got)
        n_queue = len(got["queue__particle_id"])
        if len(occ) != n_total - n_queue:
            problems.append(f"{tag}: occupied slots {len(occ)} != released {n_total - n_queue}")
        seen = set(np.unique(got["soa__kelp_status"][occ]).tolist())
        if not seen <= {1, 3, 4}:
            problems.append(f"{tag}: kelp_status values over occupied slots {sorted(seen)} not a subset of {{1, 3, 4}}")
        seen_out = G.status_values_in_output(out / pq_name)
        if not seen_out <= {1, 3, 4}:
            problems.append(f"{tag}: kelp_status values in the output {sorted(seen_out)} not a subset of {{1, 3, 4}}")
    problems += [f"checkpoint: {x}" for x in G.checkpoint_problems(out / "B_ckpt.npz", ref / "B_ckpt.npz")]
    ra, rc = dumps["A"], dumps["C"]                                  # resume 36 -> 72 equals the straight run, every member but builds
    problems += [f"C vs A: member {k}" for k in G.dump_bits_only_builds_differ(ra, rc)]
    for tag, counts in counts_total.items():
        for name, cols in counts.items():
            record_property(f"mismatches_{tag}_{name}", int(sum(cols.values())))
    assert not problems, f"{device}: " + "; ".join(problems[:12]) + f" ... ({len(problems)} problems)"
    total = sum(sum(c.values()) for counts in counts_total.values() for c in counts.values())
    assert total == 0, counts_total


@pytest.mark.parametrize("device", DEVICES)
def test_biology_off_exercises_dry_ring_coastal_and_edge_cases(off_runs, device, record_property):
    """The starting set is not trivial (VG5a (c), (d)), ring counts by find_elements on the dumped lon / lat: at step 72 (A) and step 36 (B)
    every group-4 start is in a dry-ring element and ALIVE (count == n_dry_ring_starts >= 50), the S7 ring starts too (>= 3); the F-E
    edge-of-domain starts include larvae that left the domain (OUTSIDE 3) with a failure reason, >= 1 with OUT_OF_BOUNDS 2; BEACHED 2 and
    DEAD 5 never occur; the counts equal the ones recorded in PROVENANCE for this device. Group-3 starts in a dry-ring element are recorded,
    not required. Without these the identity above would pass on an easy set."""
    _need(off_runs)
    for tag, p in off_runs[device]:
        assert p.returncode == 0, f"{device} segment {tag}: {G.child_tail(p)}"
    prov, rel = G.foff_provenance(), G.foff_release()
    rec = prov[device]
    for tag, name in (("A", "A_s72.npz"), ("B", "B_s36.npz"), ("C", "C_s72.npz")):
        rep = G.ring_report(G.load_npz(off_runs[f"dir_{device}"] / name), rel)
        record_property(f"ring_report_{tag}", rep)
        assert rep["n_dry_ring_starts_in_ring_alive"] == prov["n_dry_ring_starts"] >= 50, (tag, rep)
        assert rep["n_s7_in_ring_alive"] >= 3, (tag, rep)
        assert rep["n_beached"] == 0 and rep["n_dead"] == 0, (tag, rep)
        if tag in ("A", "C"):
            assert rep["n_dry_ring_starts_in_ring_alive"] == rec["n_dry_ring_starts_in_ring_s72"], (tag, rep, rec)
            assert rep["n_s7_in_ring_alive"] == rec["n_s7_in_dry_ring_s72"], (tag, rep, rec)
            assert rep["n_out_of_bounds"] == rec["n_out_of_bounds"] >= 1, (tag, rep, rec)
            assert rep["n_outside_fe"] >= 3, (tag, rep)
            assert rep["n_outside_fe"] == sum(rec["n_outside_by_edge"].values()) + rec["n_out_of_bounds"], (tag, rep, rec)
    assert all(rec["n_outside_by_edge"][e] >= 1 for e in ("S", "N", "W")), rec["n_outside_by_edge"]
