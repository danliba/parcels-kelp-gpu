"""G6.10 biology_off_identity (tolerances.yaml P6.G6.10; MERGE_SPEC v1.83 BS14, v1.93 VG5a (a)-(e); D-270 F5, D-273 M7). DRAFT (P6-T2c).

The Phase 6 build run WITHOUT a [biology] table, on the CPU build and on the GPU build, through the scripts that made F-OFF
(scripts/run_child.py, the mechanics of oracle/p6/p6_off_run.py: segment A steps 0-72 straight, B steps 0-36 with a checkpoint, C a new
process resuming 36-72; output every 14400 s; default config continuity + fixw, no setting changed), against F-OFF (REBUILT with the
VG5a (c) starting set: the W10 10k set, ids 0-9999; the 108 F-E starts, ids 10000-10107, i.e. the S7 ring starts, the S8 rule-4
wall starts, the edge-of-domain exits of S2 / S3, S5 / S6 / S9 / S10; the coastal arrivals that enter the dry ring, ids from 10108).
CPU build vs its own F-OFF, GPU build vs its own F-OFF, never CPU vs GPU (that is P4.G4.1's). abs 0, rel 0, bitwise per particle_id
(float64 by bits, NaN payloads included, integers by value).

Checked, per device and segment: per particle_id lon, lat, z, elem, kelp_status, failure_reason, state (mismatch counts for the subsets
all / edges (F-E ids) / coast (arrival ids)); every member of the state dump bit for bit; the output file (schema names and types, field
metadata, schema metadata except parcels_fork_commit, row order, every value; no bio_* column, no kelp_biology key); the checkpoint (member
names, values; no bio__ member; `meta` except created_utc and parcels_fork_commit); the C6 INFO line (and on the GPU the device plan line);
the GPU's device plan (bytes per slot 47, reservations output_staging 68 and biology 24, 139 B, tracers empty), launched kernel names and
launch counts equal F-OFF's (today `_kelp_step_kernel` x 72, `_w_record_kernel` x 3, `_soa_scatter_kernel` x 3 over A; no hooked variant,
no biology kernel); no BiologySoA / biology settings object in the set (BS14 (3)); the kelp_status values over EVERY OCCUPIED SLOT
(slot_state PENDING, ACTIVE or RETIRED; FREE slots, status 0 by design, are the only ones excluded) are a subset of {1, 3, 4}, so BEACHED 2
and DEAD 5 are never set (a coastal larva stays ALIVE in the dry ring with zero velocity, S7), and the number of occupied slots equals the
number of particles released by then (N minus the release queue); C resumed == A straight, bitwise.

Fixture layout assumed (to be matched by the oracle-keeper's rebuild; the root is `_bglib.FOFF_ROOT`, ONE line): the P6-O2b layout
(<cpu|cuda>_run1/{A,B,C}_call0.parquet, A_s72.npz, B_s36.npz, C_s72.npz, B_ckpt.npz, A/B/C_info.json) plus <root>/release.npz (lon, lat, z,
t_release_s of the whole set in id order, read by the children so that the set is defined once, by the fixture) and <root>/PROVENANCE.json
with n_w10, n_fe, n_arrivals, n_arrivals_in_dry_ring (>= 50), n_s7_in_dry_ring (>= 3). Until it exists these tests FAIL (assert) with the
list of what is missing; they never skip. The staging build of P6-O2b (09df13ab, 10,108 particles) does not satisfy VG5a (c).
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
    """VG5a (c), (d): N and the group counts recorded in PROVENANCE: W10 10k, 108 F-E starts, >= 50 coastal arrivals that enter the dry
    ring, >= 3 S7 ring starts; the release table has N rows with the arrivals at t = 0."""
    problems = G.foff_problems()
    assert not problems, "F-OFF is not complete: " + "; ".join(problems[:6])
    prov, rel = G.foff_provenance(), G.foff_release()
    assert prov["n_w10"] == 10000 and prov["n_fe"] == 108
    assert prov["n_arrivals"] >= 50 and prov["n_arrivals_in_dry_ring"] >= 50 and prov["n_s7_in_dry_ring"] >= 3
    n = prov["n_w10"] + prov["n_fe"] + prov["n_arrivals"]
    assert all(len(rel[k]) == n for k in ("lon", "lat", "z", "t_release_s"))
    assert (rel["t_release_s"][prov["n_w10"] + prov["n_fe"]:] == 0.0).all()
    for dev in DEVICES:
        info = json.loads((G.FOFF_ROOT / f"{dev}_run1" / "A_info.json").read_text())
        assert info["n_particles"] == n, f"{dev}: F-OFF run released {info['n_particles']} != {n}"


@pytest.mark.parametrize("device", DEVICES)
def test_biology_off_identity(off_runs, device, record_property):
    _need(off_runs)
    assert G.tol("biology_off_identity")["abs"] == 0 and G.tol("biology_off_identity")["rel"] == 0
    for tag, p in off_runs[device]:
        assert p.returncode == 0, f"{device} segment {tag}: {G.child_tail(p)}"
    assert [t for t, _ in off_runs[device]] == ["A", "B", "C"]
    out, ref = off_runs[f"dir_{device}"], G.FOFF_ROOT / f"{device}_run1"
    prov, rel = G.foff_provenance(), G.foff_release()
    n_total = len(rel["lon"])
    subsets = G.id_ranges(n_total, prov)
    dumps, problems, counts_total = {}, [], {}
    for tag, (pq_name, dump_name, step) in SEGMENT_FILES.items():
        got, want = G.load_npz(out / dump_name), G.load_npz(ref / dump_name)
        dumps[tag] = got
        pr, counts = G.dump_problems(got, want, subsets)
        problems += [f"{tag} dump: {x}" for x in pr]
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
    ra, rc = dumps["A"], dumps["C"]                                  # resume 36 -> 72 equals the straight run, every member
    problems += [f"C vs A: member {k}" for k in sorted(set(ra) & set(rc)) if not G.same_bytes(ra[k], rc[k])]
    for tag, counts in counts_total.items():
        for name, cols in counts.items():
            record_property(f"mismatches_{tag}_{name}", int(sum(cols.values())))
    assert not problems, f"{device}: " + "; ".join(problems[:12]) + f" ... ({len(problems)} problems)"
    total = sum(sum(c.values()) for counts in counts_total.values() for c in counts.values())
    assert total == 0, counts_total


@pytest.mark.parametrize("device", DEVICES)
def test_biology_off_exercises_coastal_beaching_and_edge_cases(off_runs, device):
    """The starting set is not trivial (VG5a (c), (d)): at the end of the straight run some of the coastal arrivals sit in a dry-ring element
    (zero velocity, ALIVE), and the F-E edge-of-domain starts include larvae that left the domain (OUTSIDE 3) with a failure reason; BEACHED 2
    and DEAD 5 never occur. Without them the identity above would pass on an easy set."""
    _need(off_runs)
    for tag, p in off_runs[device]:
        assert p.returncode == 0, f"{device} segment {tag}: {G.child_tail(p)}"
    got = G.load_npz(off_runs[f"dir_{device}"] / "A_s72.npz")
    prov = G.foff_provenance()
    a, b = prov["n_w10"], prov["n_w10"] + prov["n_fe"]
    occ = G.occupied(got)
    pid = got["soa__particle_id"][occ]
    status, elem = got["soa__kelp_status"][occ], got["soa__elem"][occ]
    reason = got["soa__failure_reason"][occ]
    import _biolib as BL
    n_wet = int(BL.smesh().n_wet)
    arrivals_ring = int(((pid >= b) & (status == G.ALIVE) & (elem >= n_wet)).sum())
    assert arrivals_ring >= 1, "no coastal arrival is in a dry-ring element at step 72 (at least one of the first 100 must stay there)"
    assert int(((pid >= a) & (pid < b) & (status == G.OUTSIDE) & (reason > 0)).sum()) >= 3, "the F-E edge-of-domain exits are missing"
    assert not ((status == G.BEACHED) | (status == G.DEAD)).any()
