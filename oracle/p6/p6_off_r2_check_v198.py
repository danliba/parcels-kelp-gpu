"""P6-O4c F-OFF r2 self-checks aligned to MERGE_SPEC v1.98 (BS14 (2), VG5a (b), (c)(4), (d), (f); D-281 F1, F2). NOT golden.
Derived from p6_off_r2_check.py (P6-O4b, v1.97); that file is untouched. NO rerun of F-OFF: it only reads
~/data/staging/p6/biology_off_r2 (attempt 1 of P6-O4b, built at b823e362).
  cd /home/danli/parcels-gpu
  orchestra/bin/run python -I oracle/p6/p6_off_r2_check_v198.py ROOT     (ROOT = ~/data/staging/p6/biology_off_r2)
Differences from the v1.97 checker (and nothing else):
  F1 (a) `_w_record_kernel` launch counts of the same segment (A, B, C) in the two runs: equal or differ by exactly 1 (RT8);
         every other kernel count exact.
  F1 (b) the diagnostic `builds` member is out of the rerun bit-identity of the step dumps (every other member bitwise); it is held
         to the lookahead rule: the same records, except that the last (trailing lookahead) record may be present in one run only,
         every common record's build count equal.
  F2     one added confirmation: the ring list excludes S7's elements, n_ring = 711 - 3 = 708 (release.npz / release_design.json).
Ring counts use the CPU find_elements on the dumped float64 lon / lat, never soa__elem. Exit 0 iff every check passes.
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

TOP = Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip())
sys.path.insert(0, str(TOP / "tests" / "contract" / "runloop"))
sys.path.insert(0, str(TOP / "tests" / "contract"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402
import pyarrow.parquet as pq  # noqa: E402

import p2lib  # noqa: E402
import parcels.gpu.step.interfaces as si  # noqa: E402
from p6_off_r2_design import candidates  # noqa: E402

root = Path(sys.argv[1])
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
bits = lambda a: repr((a.dtype.str, a.shape)).encode() + np.ascontiguousarray(a).tobytes()
res, ok = [], True


def rec(name, exp, got, passed):
    global ok
    ok &= bool(passed)
    res.append((name, exp, got, "PASS" if passed else "FAIL"))
    print(res[-1], flush=True)


def dump(p):
    with np.load(p, allow_pickle=False) as z:
        return {k: z[k] for k in z.files if k != "builds"}


def dump_raw(p):
    with np.load(p, allow_pickle=False) as z:
        return {k: z[k] for k in z.files}


def meta_eq(a, b):
    ja, jb = json.loads(str(a)), json.loads(str(b))
    ja.pop("created_utc"), jb.pop("created_utc")
    return ja == jb


def tab_bits(t):
    return {n: bits(np.asarray(t.column(n).to_numpy(zero_copy_only=False))) for n in t.column_names}


def counts_f1(c1, c2):
    """BS14 (2) / VG5a (b): same kernel names; _w_record_kernel counts equal or differ by exactly 1; every other count exact."""
    if set(c1) != set(c2):
        return False
    return all((c1[k] == c2[k]) if k != "_w_record_kernel" else abs(c1[k] - c2[k]) <= 1 for k in c1)


def builds_f1(b1, b2):
    """The `builds` member (record -> build count): common records equal; the records present in only one run are at most the
    trailing lookahead record, i.e. the single highest record of the larger set."""
    d1, d2 = json.loads(str(b1)), json.loads(str(b2))
    only = set(d1) ^ set(d2)
    both = set(d1) & set(d2)
    if any(d1[k] != d2[k] for k in both):
        return False
    if not only:
        return True
    allk = set(d1) | set(d2)
    return len(only) == 1 and int(next(iter(only))) == max(int(k) for k in allk)


sm = p2lib.step_mesh()
n_wet = int(sm.n_wet)
with np.load(root / "release.npz", allow_pickle=False) as z:
    R = {k: z[k] for k in z.files}
n = len(R["lon"])
rd = json.loads((root / "release_design.json").read_text())
want = {"particle_id": "<i8", "lon": "<f8", "lat": "<f8", "z": "<f8", "t_release_s": "<f8", "group": "|i1", "elem_start": "<i8", "ring_start": "|b1"}
rec("release.npz layout (VG5a (f))", sorted(list(want) + ["subgroup"]), sorted(R),
    sorted(R) == sorted(list(want) + ["subgroup"]) and all(R[k].dtype.str == v and R[k].shape == (n,) for k, v in want.items())
    and R["subgroup"].dtype.kind == "U" and (R["particle_id"] == np.arange(n)).all())
g = R["group"]
rec("group counts 10000 / 108 / n3 / n4", [10000, 108, rd["n_coastal_adjacent"], rd["n_dry_ring_starts"]],
    [int((g == k).sum()) for k in (1, 2, 3, 4)],
    [int((g == k).sum()) for k in (1, 2, 3, 4)] == [10000, 108, rd["n_coastal_adjacent"], rd["n_dry_ring_starts"]])
rec("group 4 count >= 50", ">=50", rd["n_dry_ring_starts"], rd["n_dry_ring_starts"] >= 50)
# F2 (v1.98 VG5a (c)(4)): the ring list excludes S7's elements: 711 - 3 = 708 on this mesh
g4_elems = np.unique(R["elem_start"][g == 4])
s7_elems = set(rd["s7_elements"])
rec("F2 ring list excludes S7's elements: n_dry_ring_elements 708 == incl_s7 711 - 3; no group 4 start in an S7 element",
    [708, 711, 3, 0], [rd["n_dry_ring_elements"], rd["n_dry_ring_elements_incl_s7"], len(s7_elems), int(len(s7_elems & set(g4_elems.tolist())))],
    rd["n_dry_ring_elements"] == 708 and rd["n_dry_ring_elements_incl_s7"] == 711 and len(s7_elems) == 3
    and rd["n_dry_ring_elements"] == rd["n_dry_ring_elements_incl_s7"] - len(s7_elems) and not (s7_elems & set(g4_elems.tolist())))
# group 3 at t = 0: in its wet element (recomputed from the design, nothing from a run)
cand, _ = candidates()
g3 = np.nonzero(g == 3)[0]
f3 = si.find_elements(sm, R["lon"][g3], R["lat"][g3])
rec("group 3: every start in its (design) wet element at t=0", len(g3), int((f3 == cand["elem"]).sum()),
    len(g3) == len(cand["elem"]) and (f3 == cand["elem"]).all() and (f3 < n_wet).all() and (f3 >= 0).all()
    and (R["elem_start"][g3] == f3).all() and not R["ring_start"][g3].any() and (R["t_release_s"][g3] == 0).all())
g4 = np.nonzero(g == 4)[0]
rec("group 4: every start in a dry-ring element at t=0 (release.npz elem_start / ring_start)", len(g4),
    int((R["elem_start"][g4] >= n_wet).sum()), (R["elem_start"][g4] >= n_wet).all() and R["ring_start"][g4].all() and (R["t_release_s"][g4] == 0).all())
fe = np.nonzero(g == 2)[0]
case = np.load("/home/danli/data/golden/p2/kelp_edge/cases.npz", allow_pickle=False)["case"]
s7 = np.array(rd["s7_start_ids"])
rec("S7 ring starts (3) in a dry-ring element at t=0", 3, int(R["ring_start"][s7].sum()), len(s7) >= 3 and R["ring_start"][s7].all())
edge_of = np.array([(re.search(r"(?:ed|sw)_([SNW])", c) or [None, ""])[1] for c in case])
data = {}
for dev in ("cpu", "cuda"):
    d1, d2 = root / f"{dev}_run1", root / f"{dev}_run2"
    A, B36, C = dump(d1 / "A_s72.npz"), dump(d1 / "B_s36.npz"), dump(d1 / "C_s72.npz")
    occ = A["soa__slot_state"] != 0
    pid = A["soa__particle_id"][occ]
    rec(f"{dev}: A_s72 occupied slots (slot_state != FREE) == particles released by step 72 (n_total)", n, int(occ.sum()),
        int(occ.sum()) == n and len(set(pid.tolist())) == n and (np.sort(pid) == np.arange(n)).all())
    order = np.argsort(pid)
    st = A["soa__kelp_status"][occ][order]
    fr = A["soa__failure_reason"][occ][order]
    lon72, lat72 = A["soa__lon"][occ][order], A["soa__lat"][occ][order]
    rec(f"{dev}: every occupied slot kelp_status subset of {{1,3,4}}", "subset", sorted(set(st.tolist())), set(st.tolist()) <= {1, 3, 4})
    rec(f"{dev}: BEACHED 2 count 0 and DEAD 5 count 0 over occupied slots", [0, 0], [int((st == 2).sum()), int((st == 5).sum())],
        not (st == 2).any() and not (st == 5).any())
    rec(f"{dev}: FREE slots excluded are kelp_status 0", True, bool((A["soa__kelp_status"][~occ] == 0).all()), (A["soa__kelp_status"][~occ] == 0).all())
    tA = pq.read_table(d1 / "A_call0.parquet")
    so = set(np.unique(tA.column("kelp_status").to_numpy()).tolist())
    rec(f"{dev}: output kelp_status subset of {{1,3,4}}", "subset", sorted(so), so <= {1, 3, 4})
    # ring counts from find_elements on dumped float64 lon / lat
    el72 = si.find_elements(sm, lon72, lat72)
    ring72 = el72 >= n_wet
    s36occ = B36["soa__slot_state"] != 0
    o36 = np.argsort(B36["soa__particle_id"][s36occ])
    el36 = si.find_elements(sm, B36["soa__lon"][s36occ][o36], B36["soa__lat"][s36occ][o36])
    n4_t0 = int(R["ring_start"][g4].sum())
    n4_72 = int(((el72[g4] >= n_wet) & (st[g4] == 1)).sum())
    rec(f"{dev}: group 4 in a dry-ring element at t=0 and at step 72, ALIVE 1, count >= 50 and == n_dry_ring_starts",
        rd["n_dry_ring_starts"], [n4_t0, n4_72], n4_t0 == n4_72 == rd["n_dry_ring_starts"] and n4_72 >= 50)
    n7 = int(((el72[s7] >= n_wet) & (st[s7] == 1)).sum())
    rec(f"{dev}: S7 ring starts in a dry-ring element at step 72, ALIVE 1, count >= 3", ">=3", n7, n7 >= 3)
    out_by = {}
    for e in ("S", "N", "W"):
        ids = fe[edge_of == e]
        out_by[e] = int((st[10000 + np.arange(108)[edge_of == e]] == 3).sum())
        rec(f"{dev}: open edge {e}: F-E cases there {len(ids)}, OUTSIDE 3 count >= 1", ">=1", out_by[e], len(ids) == 0 or out_by[e] >= 1)
    n_oob = int((fr == 2).sum())
    rec(f"{dev}: OUTSIDE with OUT_OF_BOUNDS (failure_reason 2) >= 1", ">=1", n_oob, n_oob >= 1)
    rec(f"{dev}: OUTSIDE status always has failure_reason 1 or 2", True, bool(np.isin(fr[st == 3], [1, 2]).all()), np.isin(fr[st == 3], [1, 2]).all())
    # recorded: group 3 in a dry-ring element at any dump (36, 72) or output row (t incl. 0; positions as written, float32 cast)
    in_any = (el72[g3] >= n_wet) | (el36[g3] >= n_wet)
    px, py, pt = (np.asarray(tA.column(c).to_numpy(zero_copy_only=False), np.float64) for c in ("x", "y", "particle_id"))
    elo = si.find_elements(sm, px, py)
    in_out = np.zeros(n, bool)
    in_out[pt.astype(np.int64)[elo >= n_wet]] = True
    n3_any = int((in_any | in_out[g3]).sum())
    print(f"RECORDED {dev}: group 3 in a dry-ring element at a dump or output time: {n3_any} "
          f"(dumps {int(in_any.sum())}, output rows {int(in_out[g3].sum())})", flush=True)
    # P6-O2b checks (the straight / resumed comparison already leaves `builds` out: dump())
    bad = [k for k in sorted(set(A) | set(C)) if k not in A or k not in C or bits(A[k]) != bits(C[k])]
    rec(f"{dev}: resume 36->72 final dump == straight 0->72 dump (bitwise, all members except builds)", [], bad, not bad)
    tC = pq.read_table(d1 / "C_call0.parquet")
    tn = np.asarray(tA.column("t").to_numpy(zero_copy_only=False), np.float64)
    tc = np.asarray(tC.column("t").to_numpy(zero_copy_only=False), np.float64)
    sub = tA.filter(np.isin(tn, np.unique(tc)))
    same = sub.schema.equals(tC.schema) and sub.num_rows == tC.num_rows and tab_bits(sub) == tab_bits(tC)
    rec(f"{dev}: resumed output rows == straight-run rows at the same times (rows A {sub.num_rows}, C {tC.num_rows})", True, same, same)
    for f in sorted(p.name for p in d1.iterdir()):
        if f.endswith("_info.json"):
            continue
        if f.endswith("_ckpt.npz"):
            za, zb = dump_raw(d1 / f), dump_raw(d2 / f)
            same = sorted(za) == sorted(zb) and all(bits(za[k]) == bits(zb[k]) for k in za if k != "meta") and meta_eq(za["meta"], zb["meta"])
            rec(f"{dev}: rerun checkpoint {f} members bitwise (meta without created_utc)", "equal", "equal" if same else "DIFFERENT", same)
            continue
        if re.search(r"_s\d+\.npz$", f):
            # F1: step dump; every member except the diagnostic `builds` bitwise; `builds` under the lookahead rule
            za, zb = dump_raw(d1 / f), dump_raw(d2 / f)
            same = (d2 / f).exists() and sorted(za) == sorted(zb) and all(bits(za[k]) == bits(zb[k]) for k in za if k != "builds")
            rec(f"{dev}: rerun step dump {f} members bitwise (all except builds)", "equal", "equal" if same else "DIFFERENT", same)
            bl = builds_f1(za["builds"], zb["builds"])
            rec(f"{dev}: rerun step dump {f} builds member under the lookahead rule (VG5a (b))",
                "equal, or one trailing record in one run only", [str(za["builds"]), str(zb["builds"])], bl)
            continue
        same = (d2 / f).exists() and sha(d1 / f) == sha(d2 / f)
        rec(f"{dev}: rerun bit-identical file {f}", "equal sha256", "equal" if same else "DIFFERENT", same)
    infos = {}
    for tag in "ABC":
        i1, i2 = json.loads((d1 / f"{tag}_info.json").read_text()), json.loads((d2 / f"{tag}_info.json").read_text())
        infos[tag] = i1
        for k in ("log_lines", "plan", "launch_counts_by_kernel", "launch_kernel_names_in_order_of_first_launch", "kernel_names_table"):
            if k == "log_lines":
                i1[k] = [x.replace("run1", "runN") for x in i1[k]]
                i2[k] = [x.replace("run2", "runN") for x in i2[k]]
            if k in i1 or k in i2:
                if k == "launch_counts_by_kernel":
                    same = counts_f1(i1[k], i2[k])
                    rec(f"{dev}: rerun info {tag}.{k} (names and counts exact except _w_record_kernel within 1, F1)",
                        "equal (w_record +-1)", [i1[k], i2[k]], same)
                else:
                    rec(f"{dev}: rerun info {tag}.{k}", "equal", "equal" if i1.get(k) == i2.get(k) else "DIFF", i1.get(k) == i2.get(k))
    if dev == "cuda":
        lc = infos["A"]["launch_counts_by_kernel"]
        rec("cuda: A launched kernels == {_kelp_step_kernel 72, _w_record_kernel 3, _soa_scatter_kernel 3}",
            {"_kelp_step_kernel": 72, "_w_record_kernel": 3, "_soa_scatter_kernel": 3}, lc,
            lc == {"_kelp_step_kernel": 72, "_w_record_kernel": 3, "_soa_scatter_kernel": 3})
        for tag in "BC":
            lc2 = infos[tag]["launch_counts_by_kernel"]
            rec(f"cuda: {tag} launched kernel names within the BS14 (2) set, _kelp_step_kernel 36", "36", lc2,
                set(lc2) <= {"_kelp_step_kernel", "_w_record_kernel", "_soa_scatter_kernel"} and lc2.get("_kelp_step_kernel") == 36)
        allnames = [s for t in "ABC" for s in list(infos[t]["launch_counts_by_kernel"]) + list(infos[t]["jit_kernel_signatures"])]
        bad_n = [s for s in allnames if re.search(r"bio|hook|sample", s, re.I)]
        rec("cuda: no hooked / biology / sampling kernel in launches or jit signatures", [], bad_n, not bad_n)
        rec("cuda: device plan 47 B per slot, reservations {output_staging 68, biology 24}, tracers ()", True,
            [infos["A"]["plan"]["bytes_per_slot_sum"], infos["A"]["plan"]["reserved_per_slot"], infos["A"]["plan"]["tracers"]],
            infos["A"]["plan"]["bytes_per_slot_sum"] == 47 and infos["A"]["plan"]["reserved_per_slot"] == {"output_staging": 68, "biology": 24}
            and infos["A"]["plan"]["tracers"] == [])
    data[dev] = dict(
        n_dry_ring_starts_in_ring_t0=n4_t0, n_dry_ring_starts_in_ring_s72=n4_72, n_s7_in_dry_ring_s72=n7, n_coastal_adjacent_in_ring_any=n3_any,
        n_outside_by_edge=out_by, n_out_of_bounds=n_oob, n_beached=int((st == 2).sum()), n_dead=int((st == 5).sum()),
        status_counts_s72={str(k): int((st == k).sum()) for k in sorted(set(st.tolist()))},
        failure_reason_counts_s72={str(k): int((fr == k).sum()) for k in sorted(set(fr.tolist()))},
        status_counts_s72_by_group={str(k): {str(s): int(((st == s) & (g == k)).sum()) for s in sorted(set(st.tolist()))} for k in (1, 2, 3, 4)},
        n_in_dry_ring_s72_any_group=int(ring72.sum()), n_in_dry_ring_s36_any_group=int((el36 >= n_wet).sum()),
        wall_s={t: infos[t]["wall_s"] for t in "ABC"}, peak_rss_mb={t: infos[t]["peak_rss_mb"] for t in "ABC"},
        launch_counts_by_kernel={t: infos[t].get("launch_counts_by_kernel") for t in "ABC"}, config_text=infos["A"]["config_text"],
        log_lines_A=infos["A"]["log_lines"], plan=infos["A"].get("plan"))
    data[dev]["_pos"] = (lon72.copy(), lat72.copy(), st.copy())
a_, b_ = data["cpu"].pop("_pos"), data["cuda"].pop("_pos")
print("RECORDED cpu vs cuda final lon/lat/status bitwise equal:", bool(all(bits(x) == bits(y) for x, y in zip(a_, b_))), flush=True)
skip = ("PROVENANCE.json", "PROVENANCE.md", "selfcheck.txt", "selfcheck_v198.txt", "PROVENANCE_v197_attempt1.json", "driver.sh")
files = {}
for p in sorted(root.rglob("*")):
    if p.is_file() and p.name not in skip and "__pycache__" not in p.parts:
        files[str(p.relative_to(root))] = dict(sha256=sha(p), bytes=p.stat().st_size)
prov = {k: rd[k] for k in ("n_total", "n_w10", "n_fe", "n_coastal_adjacent", "n_coastal_adjacent_elements", "n_dry_ring_starts", "n_dry_ring_elements", "id_ranges")}
prov["n_dry_ring_elements_incl_s7"] = rd["n_dry_ring_elements_incl_s7"]
prov["cpu"] = {k: v for k, v in data["cpu"].items()}
prov["cuda"] = {k: v for k, v in data["cuda"].items()}
prov["ring_count_method"] = "find_elements on lon / lat; soa__elem is -1 for occupied slots"
prov["commit"] = rd["head"]  # the build the fixture was made at (b823e362), as in the attempt-1 PROVENANCE.json
prov["checker_main_commit"] = subprocess.run(["git", "rev-parse", "HEAD"], cwd=TOP, capture_output=True, text=True).stdout.strip()
prov["configuration"] = "p2lib.default_config (mesh + w_source=continuity + w_surface=fixw), no [biology]; 72 steps of 1200 s; outputdt 14400 s; " \
                        "A straight 0-72, B 0-36 + checkpoint, C resume 36-72 in a new process; two runs per device"
prov["release_design"] = rd
prov["files"] = files
prov["selfchecks_all_pass"] = bool(ok)
prov["selfcheck_history"] = [
    dict(log="selfcheck.txt", checker="oracle/p6/p6_off_r2_check.py (MERGE_SPEC v1.97)", result="SOME FAIL (71 checks): cuda rerun C_s72.npz sha256 "
         "(`builds` member) and cuda rerun info C.launch_counts_by_kernel (_w_record_kernel 3 vs 2); every particle value identical"),
    dict(log="selfcheck_v198.txt", checker="oracle/p6/p6_off_r2_check_v198.py (MERGE_SPEC v1.98, main bf9067b7 / 0477b792)", reason="D-281 F1 (+ F2 ring list 708)",
         result=("ALL PASS" if ok else "SOME FAIL") + f" ({len(res)} checks), no rerun of F-OFF"),
]
(root / "PROVENANCE.json").write_text(json.dumps(prov, indent=1, default=str))
print("ALL PASS" if ok else "SOME FAIL", f"({len(res)} checks)")
sys.exit(0 if ok else 1)
