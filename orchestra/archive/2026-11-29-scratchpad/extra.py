import json, os, sys
R = os.path.expanduser("~/.orchestra-results")
d = json.load(open(os.path.join(R, sys.argv[1])))
pat = sys.argv[2]
out = {t["nodeid"]: t["outcome"] for t in d["tests"]}
for k, v in (d.get("extra") or {}).items():
    if pat in k:
        print(out.get(k), k, json.dumps(v)[:700])
print("outcomes matching:", {k: v for k, v in out.items() if pat in k and k not in (d.get("extra") or {})})
for k in ("commit", "dirty", "kexpr", "pytest_env", "pytest_cmd", "peak_rss_mb", "elapsed_s"):
    print(k, d.get(k))
print("tree_fp == end", d["tree_fp"] == d["tree_fp_end"], "counts", {o: sum(1 for x in out.values() if x == o) for o in set(out.values())})
