import json, os, sys
R = os.path.expanduser("~/.orchestra-results")
p = os.path.join(R, sys.argv[1])
d = json.load(open(p))
print(list(d.keys()))
for k, v in d.items():
    if isinstance(v, (list, dict)):
        s = json.dumps(v)[:600]
    else:
        s = repr(v)[:200]
    print(k, "=>", s)
