import json, sys
r = json.load(open(sys.argv[1]))
pat = sys.argv[2]
lim = int(sys.argv[3]) if len(sys.argv) > 3 else 6000
for k, v in (r.get("extra") or {}).items():
    if pat in k:
        print("==", k)
        print(json.dumps(v, indent=1)[:lim])
