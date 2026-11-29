import json, sys
r = json.load(open(sys.argv[1]))
pat = sys.argv[2] if len(sys.argv) > 2 else None
for t in r["tests"]:
    if (pat and pat in t["nodeid"]) or (not pat and t["outcome"] != "passed"):
        print(json.dumps(t, indent=1)[:8000])
print("keys", list(r.keys()))
if "extra" in r:
    ex = r["extra"]
    print("extra keys", list(ex.keys())[:50] if isinstance(ex, dict) else type(ex))
