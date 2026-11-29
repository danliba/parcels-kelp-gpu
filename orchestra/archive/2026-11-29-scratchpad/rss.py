import json, glob, os
R = os.path.expanduser("~/.orchestra-results")
for suite in ("harness", "data", "mesh", "conversion", "wfield", "kelpstep", "runloop", "output"):
    rows = []
    for f in sorted(glob.glob(f"{R}/{suite}/*.json")):
        try:
            r = json.load(open(f))
        except ValueError:
            continue
        if "peak_rss_mb" not in r:
            continue
        n = len(r.get("tests") or [])
        rows.append((os.path.basename(f)[:40], r["peak_rss_mb"], r.get("heavy"), n, r.get("kexpr"), r.get("exitstatus")))
    full = [x for x in rows if not x[4]]
    if not rows:
        continue
    mx = max(full or rows, key=lambda x: x[1])
    print(f"{suite:10s} records with rss: {len(rows)}; full runs {len(full)}; max full-run rss {mx[1]} MB ({mx[0]}, {mx[3]} tests, exit {mx[5]})")
    for x in (full or rows)[-4:]:
        print("     ", x)
