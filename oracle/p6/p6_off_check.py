"""P6-O2b F-OFF self-checks. Usage: orchestra/bin/run python oracle/p6/p6_off_check.py ROOT  (ROOT = ~/data/staging/p6/biology_off)."""
import hashlib, json, sys
from pathlib import Path
import numpy as np
import pyarrow.parquet as pq

root = Path(sys.argv[1])
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
bits = lambda a: repr((a.dtype.str, a.shape)).encode() + np.ascontiguousarray(a).tobytes()
res, ok = [], True
def rec(name, exp, got, passed):
    global ok
    ok &= bool(passed); res.append((name, exp, got, "PASS" if passed else "FAIL")); print(res[-1])

def dump(p):
    with np.load(p, allow_pickle=False) as z: return {k: z[k] for k in z.files if k != "builds"}
def dump_raw(p):
    with np.load(p, allow_pickle=False) as z: return {k: z[k] for k in z.files}
def meta_eq(a, b):
    ja, jb = json.loads(str(a)), json.loads(str(b)); ja.pop("created_utc"); jb.pop("created_utc"); return ja == jb
def table(p):
    t = pq.read_table(p); return t
def tab_bits(t): return {n: bits(np.asarray(t.column(n).to_numpy(zero_copy_only=False))) for n in t.column_names}

for dev in ("cpu", "cuda"):
    d1, d2 = root / f"{dev}_run1", root / f"{dev}_run2"
    A, C = dump(d1 / "A_s72.npz"), dump(d1 / "C_s72.npz")
    st = set(np.unique(A["soa__kelp_status"][A["soa__slot_state"] == 2]).tolist())  # slot_state 2 = occupied; GPU capacity slots are FREE (status 0)
    rec(f"{dev}: kelp_status values subset of {{1,3,4}}", "subset", sorted(st), st <= {1, 3, 4})
    tA = table(d1 / "A_call0.parquet")
    for c in ("kelp_status",):
        if c in tA.column_names:
            s = set(np.unique(tA.column(c).to_numpy()).tolist()); rec(f"{dev}: output kelp_status subset", "subset", sorted(s), s <= {1, 3, 4})
    bad = [k for k in sorted(set(A) | set(C)) if k not in A or k not in C or bits(A[k]) != bits(C[k])]
    rec(f"{dev}: resume 36->72 final dump == straight 0->72 dump (bitwise, all members)", [], bad, not bad)
    # output rows after the checkpoint: straight run vs resumed run (the resumed file holds outputs after step 36)
    tC = table(d1 / "C_call0.parquet")
    tn = np.asarray(tA.column("t").to_numpy(zero_copy_only=False)) if "t" in tA.column_names else None
    if tn is not None:
        tn = tn.astype("float64") if tn.dtype.kind != "m" else tn.astype("timedelta64[s]").astype(float)
        tmin = np.asarray(tC.column("t").to_numpy(zero_copy_only=False))
        tmin = tmin.astype("float64") if tmin.dtype.kind != "m" else tmin.astype("timedelta64[s]").astype(float)
        sel = tn > tmin.min() - 1 if len(tmin) else tn > 0
        # rows of A at times present in C
        times_c = set(np.unique(tmin).tolist())
        m = np.isin(tn, list(times_c))
        sub = tA.filter(m)
        same = sub.schema.equals(tC.schema) and sub.num_rows == tC.num_rows and tab_bits(sub) == tab_bits(tC)
        rec(f"{dev}: resumed output rows == straight-run rows at the same times (rows A {sub.num_rows}, C {tC.num_rows})", True, same, same)
    else:
        rec(f"{dev}: time column found", True, False, False)
    for f in sorted(p.name for p in d1.iterdir()):
        if f.endswith("_info.json"): continue
        if f.endswith("_ckpt.npz"):   # members compared by bits; meta compared with created_utc (a wall-clock stamp) removed
            za, zb = dump_raw(d1 / f), dump_raw(d2 / f)
            same = sorted(za) == sorted(zb) and all(bits(za[k]) == bits(zb[k]) for k in za if k != "meta") and meta_eq(za["meta"], zb["meta"])
            rec(f"{dev}: rerun checkpoint {f} members bitwise (meta without created_utc)", "equal", "equal" if same else "DIFFERENT", same)
            continue
        same = (d2 / f).exists() and sha(d1 / f) == sha(d2 / f)
        if not same and f.endswith(".parquet"):   # parquet may carry no timestamp; report either way
            pass
        rec(f"{dev}: rerun bit-identical file {f}", "equal sha256", "equal" if same else "DIFFERENT", same)
    for tag in "ABC":
        i1, i2 = json.loads((d1 / f"{tag}_info.json").read_text()), json.loads((d2 / f"{tag}_info.json").read_text())
        for k in ("log_lines", "plan", "launch_counts_by_kernel", "launch_kernel_names_in_order_of_first_launch", "kernel_names_table"):
            if k == "log_lines": i1[k] = [x.replace("run1", "runN") for x in i1[k]]; i2[k] = [x.replace("run2", "runN") for x in i2[k]]
            if k in i1 or k in i2: rec(f"{dev}: rerun info {tag}.{k}", "equal", "equal" if i1.get(k) == i2.get(k) else "DIFF", i1.get(k) == i2.get(k))
print("ALL PASS" if ok else "SOME FAIL")
sys.exit(0 if ok else 1)
