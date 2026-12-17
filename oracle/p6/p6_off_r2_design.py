"""P6-O4 F-OFF r2 starting set (MERGE_SPEC v1.96 VG5a (c)-(e)), NOT golden. Run from the detached worktree of main 882cb7fd through ITS run:

  cd ~/bench-runs/p6-o4/wt
  orchestra/bin/run python /home/danli/parcels-gpu/oracle/p6/p6_off_r2_design.py --out ~/data/staging/p6/biology_off_r2

Writes <out>/release.npz (lon, lat, z, t_release_s of the whole set in id order: W10 10k = ids 0-9999, the 108 F-E starts = ids 10000-10107,
the coastal arrivals = ids from 10108) and <out>/design.json (design rule, counts, per-step ring occupancy). Design of group 3 (VG5a (c) (3)):
  - coastal water elements = wet elements (index < n_wet of the step mesh) that share an edge or a node with a dry-ring element (index >= n_wet),
    in KELP element order;
  - per element: the T point (mean of the four F-point corners, the centre of the quadrilateral) and, for each shared EDGE with a dry-ring element
    (order S, E, N, W), the point at fraction 0.9 of the way from the T point to the midpoint of that edge (midpoint = mean of the edge's two corners);
  - z = min(1 m, H_e / 2) and min(10 m, H_e / 2) (z positive down, H_e = column depth zw[nlev-1] + e3b), released at t = 0;
  - candidates in the order element, point, z; start element checked with find_elements (must be the element itself);
  - each candidate is run through the pre-Phase-6 build (CPU, default config, no [biology], 72 steps of 1200 s, one step per execute) and kept iff
    its element (find_elements of its position; the SoA elem column is -1 on both devices in this build) after at least one of the 72 steps is a
    dry-ring element; the first 100 kept (at least 50 required) are group 3.
Then the whole set is run once more, one step per execute, to count per-step dry-ring occupancy of group 3 and of the S7 starts (VG5a (d)).
The fork's own step mesh and find_elements are used to design the set; the F-OFF outputs are regression baselines of the same build, not a reference
of another code.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

TOP = Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip())
sys.path.insert(0, str(TOP / "tests" / "contract" / "runloop"))
sys.path.insert(0, str(TOP / "tests" / "contract"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402

import _rl  # noqa: E402
import p2lib  # noqa: E402
import parcels  # noqa: E402
import parcels.gpu.step.interfaces as si  # noqa: E402
import parcels.kelp.run.interfaces as ri  # noqa: E402
from p6_off_run import release as base_release  # noqa: E402  (W10 10k + 108 F-E starts, the P6-O2b driver's function)

DT = 1200.0
STEPS = 72
NEED, KEEP = 50, 100


def candidates():
    mesh, sm = p2lib.get_mesh(), p2lib.step_mesh()
    _, H = p2lib.seam_dh()
    ej, n_wet = sm.elem_ji, int(sm.n_wet)
    ny, nx = mesh.nlev.shape
    idx = -np.ones((ny, nx), np.int64)
    idx[ej[:, 0], ej[:, 1]] = np.arange(len(ej))
    cl, cb = sm.corner_lon, sm.corner_lat   # SW, SE, NE, NW

    def nb(j, i):
        return idx[j, i] if 0 <= j < ny and 0 <= i < nx else -1
    # edge neighbours S (j-1), E (i+1), N (j+1), W (i-1); edge corner pairs (SW,SE), (SE,NE), (NE,NW), (NW,SW)
    edges = [((-1, 0), (0, 1), "S"), ((0, 1), (1, 2), "E"), ((1, 0), (2, 3), "N"), ((0, -1), (3, 0), "W")]
    diag = [(-1, -1), (-1, 1), (1, -1), (1, 1)]
    out = dict(lon=[], lat=[], z=[], elem=[], kind=[])
    n_coastal = 0
    for e in range(n_wet):
        j, i = int(ej[e, 0]), int(ej[e, 1])
        dry_edges = [(d, c, nm) for d, c, nm in edges if nb(j + d[0], i + d[1]) >= n_wet]
        dry_diag = any(nb(j + d[0], i + d[1]) >= n_wet for d in diag)
        if not dry_edges and not dry_diag:
            continue
        n_coastal += 1
        tlon, tlat = float(cl[e].mean()), float(cb[e].mean())
        pts = [(tlon, tlat, "T")]
        for d, c, nm in dry_edges:
            mlon, mlat = float(cl[e, list(c)].mean()), float(cb[e, list(c)].mean())
            pts.append((tlon + 0.9 * (mlon - tlon), tlat + 0.9 * (mlat - tlat), "E" + nm))
        he = float(H[j, i])
        for lon, lat, kind in pts:
            for zz in (min(1.0, he / 2), min(10.0, he / 2)):
                out["lon"].append(lon); out["lat"].append(lat); out["z"].append(zz); out["elem"].append(e); out["kind"].append(kind)
    r = {k: np.array(v) for k, v in out.items()}
    r["n_coastal_elements"] = n_coastal
    return r, n_wet


def run_tracking(fs, lon, lat, z, t, n_wet):
    """Run the set one step per execute (CPU); return (ring, alive_ring): (72, n) masks by particle id at the end of each step."""
    pset = parcels.ParticleSet(fieldset=fs, x=lon, y=lat, z=z, t=np.asarray(t, np.float64).astype("timedelta64[s]"))
    n = len(lon)
    ring = np.zeros((STEPS, n), bool)
    alive_ring = np.zeros((STEPS, n), bool)
    sm = p2lib.step_mesh()
    for s in range(STEPS):
        _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP], 1)
        soa = ri.kelp_state(pset)
        occ = np.asarray(soa.slot_state) != 0
        pid = np.asarray(soa.particle_id)[occ]
        el = si.find_elements(sm, np.asarray(soa.lon, np.float64)[occ], np.asarray(soa.lat, np.float64)[occ])
        st = np.asarray(soa.kelp_status)[occ]
        ring[s, pid] = el >= n_wet
        alive_ring[s, pid] = (el >= n_wet) & (st == 1)
    return ring, alive_ring


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    assert os.path.realpath(parcels.__file__).startswith(str(TOP.resolve()) + "/src/"), parcels.__file__
    t_wall = time.time()
    os.environ.pop("PARCELS_KELP_CAPACITY", None)
    os.environ["PARCELS_KELP_DEVICE"] = "cpu"
    cand, n_wet = candidates()
    sm = p2lib.step_mesh()
    found = si.find_elements(sm, cand["lon"].astype(np.float64), cand["lat"].astype(np.float64))
    start_ok = found == cand["elem"]
    print(f"candidates {len(cand['lon'])} in {cand['n_coastal_elements']} coastal wet elements; start element check: {int(start_ok.sum())} ok", flush=True)
    keep_c = np.nonzero(start_ok)[0]
    n_coastal_elements = cand["n_coastal_elements"]
    cand = {k: v[keep_c] for k, v in cand.items() if isinstance(v, np.ndarray)}
    chosen = []
    with tempfile.TemporaryDirectory() as tmp:
        cfg = p2lib.default_config(Path(tmp))
        with p2lib.kelp_env(config=cfg):
            n_c = len(cand["lon"])
            blk = 4000
            ring_any = np.zeros(n_c, bool)
            pos = 0
            n_run = 0
            while pos < n_c and len(chosen) < KEEP:
                sl = slice(pos, min(pos + blk, n_c))
                m = sl.stop - sl.start
                ring, _ = run_tracking(p2lib.make_fieldset(), cand["lon"][sl], cand["lat"][sl], cand["z"][sl], np.zeros(m), n_wet)
                ring_any[sl] = ring.any(axis=0)
                n_run += m
                chosen = list(np.nonzero(ring_any)[0])
                pos = sl.stop
                print(f"block done: run {n_run} candidates, kept {len(chosen)}", flush=True)
            chosen = np.array(chosen[:KEEP], np.int64)
            n_kept_in_run = int(ring_any.sum())
            assert len(chosen) >= NEED, f"only {len(chosen)} kept (< {NEED}): report, do not fake"
            lon0, lat0, z0, t0r = base_release()
            n_base = len(lon0)
            lon = np.concatenate([lon0, cand["lon"][chosen]])
            lat = np.concatenate([lat0, cand["lat"][chosen]])
            z = np.concatenate([z0, cand["z"][chosen]])
            t = np.concatenate([t0r, np.zeros(len(chosen))])
            np.savez(out / "release.npz", lon=lon, lat=lat, z=z, t_release_s=t)
            ec = p2lib.edge_cases()
            ring, alive_ring = run_tracking(p2lib.make_fieldset(), lon, lat, z, t, n_wet)
    g3 = slice(n_base, len(lon))
    labels = ec["row"].astype(str)
    s7 = 10000 + np.nonzero(labels == "S7")[0]
    d = dict(
        design=("coastal water elements (wet, edge or node shared with a dry-ring element), KELP element order; T point = mean of the 4 corners and 0.9 of "
                "the way to the midpoint of each edge shared with a dry-ring element (S,E,N,W); z = min(1, H/2) and min(10, H/2) m; t = 0; kept iff the "
                "pre-Phase-6 CPU build ends at least one of 72 steps in a dry-ring element (find_elements of the position); first 100 kept"),
        n_w10=10000, n_fe=int(len(ec["row"])), n_arrivals=int(len(chosen)), n_arrivals_in_dry_ring=int(alive_ring[:, g3].any(axis=0).sum()),
        n_arrivals_in_dry_ring_any_status=int(ring[:, g3].any(axis=0).sum()),
        n_s7_starts=int(len(s7)), n_s7_in_dry_ring=int(ring[:, s7].any(axis=0).sum()),
        n_coastal_wet_elements=int(n_coastal_elements), n_candidates_after_start_check=int(n_c),
        n_start_element_mismatch=int((~start_ok).sum()), n_candidates_run=int(n_run), n_kept_among_run=n_kept_in_run,
        arrival_start_kinds={k: int((cand["kind"][chosen] == k).sum()) for k in sorted(set(cand["kind"][chosen].tolist()))},
        arrival_candidate_index_last=int(chosen[-1]), arrival_elements_distinct=int(len(set(cand["elem"][chosen].tolist()))),
        n_w10_ids="0-9999", fe_ids="10000-10107", arrival_ids=f"10108-{10107 + len(chosen)}", n_total=int(len(lon)), n_wet=int(n_wet),
        group3_ring_occupancy_per_step=[int(x) for x in alive_ring[:, g3].sum(axis=1)],
        s7_ring_occupancy_per_step=[int(x) for x in ring[:, s7].sum(axis=1)],
        fe_case_row_counts={k: int((labels == k).sum()) for k in sorted(set(labels.tolist()))},
        max_group3_ring_occupancy=int(alive_ring[:, g3].sum(axis=1).max()), max_s7_ring_occupancy=int(ring[:, s7].sum(axis=1).max()),
        head=subprocess.run(["git", "rev-parse", "HEAD"], cwd=TOP, capture_output=True, text=True).stdout.strip(), wall_s=round(time.time() - t_wall, 1))
    (out / "design.json").write_text(json.dumps(d, indent=1))
    print(json.dumps({k: v for k, v in d.items() if not k.endswith("per_step")}, indent=1))


if __name__ == "__main__":
    main()
