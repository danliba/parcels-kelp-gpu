"""P6-O4b F-OFF r2 release set (MERGE_SPEC v1.97 VG5a (c) (1)-(4) and (f)), NOT golden. Run from the detached worktree of main b823e362 through ITS run:

  cd ~/bench-runs/p6-o4b/wt
  orchestra/bin/run python /home/danli/parcels-gpu/oracle/p6/p6_off_r2_release.py --out ~/data/staging/p6/biology_off_r2

Writes <out>/release.npz (VG5a (f) layout) and <out>/release_design.json. No run is made: nothing is selected by a run.
  group 1: W10 10k, ids 0-9999.
  group 2: the 108 F-E starts, ids 10000-10107 (subgroup = the F-E row name S1 ... S10).
  group 3: every candidate of the P6-O4 coastal-adjacent design (p6_off_r2_design.candidates), ids from 10108 in KELP element order
           (per element: T point, then edge points S,E,N,W; per point 1 m before 10 m); t = 0; subgroup "tpoint" / "edge".
  group 4: dry-ring starts. Dry-ring elements = step-mesh elements with index >= n_wet, in KELP element order. The list excludes the elements
           holding S7's three ring starts (VG5a: "other than S7's three"); n_ring = its length. Positions round(i * n_ring / 100), i = 0..99
           (numpy round-half-even of the float product), T point (mean of the 4 corners), z = 5 m, t = 0; an element is kept only if
           find_elements places its T point in that element. ids after group 3.
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

TOP = Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip())
sys.path.insert(0, str(TOP / "tests" / "contract" / "runloop"))
sys.path.insert(0, str(TOP / "tests" / "contract"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402

import p2lib  # noqa: E402
import parcels  # noqa: E402
import parcels.gpu.step.interfaces as si  # noqa: E402
from p6_off_r2_design import candidates  # noqa: E402  (group-3 design of P6-O4, unchanged)
from p6_off_run import release as base_release  # noqa: E402  (W10 10k + 108 F-E starts)

NEED, AIM = 50, 100


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    assert os.path.realpath(parcels.__file__).startswith(str(TOP.resolve()) + "/src/"), parcels.__file__
    sm = p2lib.step_mesh()
    n_wet = int(sm.n_wet)
    n_elem = len(sm.elem_ji)
    lon0, lat0, z0, t0 = base_release()
    assert len(lon0) == 10108
    ec = p2lib.edge_cases()
    rows = ec["row"].astype(str)
    # group 3
    cand, nw = candidates()
    assert nw == n_wet
    found3 = si.find_elements(sm, cand["lon"].astype(np.float64), cand["lat"].astype(np.float64))
    n_mismatch = int((found3 != cand["elem"]).sum())
    assert n_mismatch == 0, f"{n_mismatch} group-3 candidates do not start in their own element: report, do not fake"
    n3 = len(cand["lon"])
    sub3 = np.where(cand["kind"] == "T", "tpoint", "edge")
    # group 4
    fe_found = si.find_elements(sm, lon0[10000:], lat0[10000:])
    s7_all = np.nonzero(rows == "S7")[0]   # 5 rows: 3 dry-ring centres + 2 deeper inland in no element
    s7_idx = s7_all[fe_found[s7_all] >= n_wet]
    s7_elems = fe_found[s7_idx]
    s7_other = fe_found[s7_all][fe_found[s7_all] < n_wet]
    assert len(s7_all) == 5 and len(s7_idx) == 3 and (s7_other == -1).all(), (s7_all, fe_found[s7_all])
    ring_all = np.arange(n_wet, n_elem)
    ring_list = ring_all[~np.isin(ring_all, s7_elems)]
    n_ring = len(ring_list)
    pos = np.round(np.arange(AIM) * n_ring / AIM).astype(np.int64)
    assert len(set(pos.tolist())) == AIM and pos.max() < n_ring
    el4 = ring_list[pos]
    cl, cb = sm.corner_lon, sm.corner_lat
    lon4 = np.array([float(cl[e].mean()) for e in el4])
    lat4 = np.array([float(cb[e].mean()) for e in el4])
    f4 = si.find_elements(sm, lon4, lat4)
    keep = f4 == el4
    n4_dropped = int((~keep).sum())
    lon4, lat4, el4 = lon4[keep], lat4[keep], el4[keep]
    n4 = len(lon4)
    assert n4 >= NEED, f"only {n4} dry-ring starts (< {NEED}): report, do not fake"
    z4 = np.full(n4, 5.0)
    lon = np.concatenate([lon0, cand["lon"].astype(np.float64), lon4])
    lat = np.concatenate([lat0, cand["lat"].astype(np.float64), lat4])
    z = np.concatenate([z0, cand["z"].astype(np.float64), z4])
    t = np.concatenate([t0, np.zeros(n3 + n4)]).astype(np.float64)
    n = len(lon)
    group = np.concatenate([np.ones(10000), np.full(108, 2), np.full(n3, 3), np.full(n4, 4)]).astype(np.int8)
    subgroup = np.concatenate([np.full(10000, ""), rows, sub3, np.full(n4, "ring")]).astype(str)
    elem_start = si.find_elements(sm, lon, lat).astype(np.int64)
    ring_start = elem_start >= n_wet
    np.savez(out / "release.npz", particle_id=np.arange(n, dtype=np.int64), lon=lon, lat=lat, z=z, t_release_s=t, group=group,
             subgroup=subgroup, elem_start=elem_start, ring_start=ring_start)
    g = lambda k: [int(np.nonzero(group == k)[0][0]), int(np.nonzero(group == k)[0][-1])]
    d = dict(n_total=int(n), n_w10=10000, n_fe=108, n_coastal_adjacent=int(n3), n_coastal_adjacent_elements=int(cand["n_coastal_elements"]),
             n_dry_ring_starts=int(n4), n_dry_ring_elements=int(n_ring), n_dry_ring_elements_incl_s7=int(n_elem - n_wet),
             n_dry_ring_candidates_dropped_find_elements=n4_dropped,
             id_ranges={"w10": g(1), "fe": g(2), "coastal_adjacent": g(3), "dry_ring": g(4)},
             s7_start_ids=[10000 + int(i) for i in s7_idx], s7_elements=[int(e) for e in s7_elems], n_wet=n_wet, n_elem=int(n_elem),
             group3_kinds={k: int((cand["kind"] == k).sum()) for k in sorted(set(cand["kind"].tolist()))},
             group4_element_positions_first_last=[int(pos[0]), int(pos[-1])], group4_elements_first_last=[int(el4[0]), int(el4[-1])],
             fe_row_counts={k: int((rows == k).sum()) for k in sorted(set(rows.tolist()))},
             n_ring_start_total=int(ring_start.sum()), n_ring_start_by_group={str(k): int(ring_start[group == k].sum()) for k in (1, 2, 3, 4)},
             head=subprocess.run(["git", "rev-parse", "HEAD"], cwd=TOP, capture_output=True, text=True).stdout.strip())
    (out / "release_design.json").write_text(json.dumps(d, indent=1))
    print(json.dumps(d, indent=1))


if __name__ == "__main__":
    main()
