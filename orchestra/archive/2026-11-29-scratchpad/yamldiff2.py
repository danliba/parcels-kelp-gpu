import subprocess, sys, yaml
REPO = "/home/danliba/parcels-gpu"
TEXT = {"quantity", "reason", "note", "status", "reference", "metric", "nan_rule", "dataset", "horizon", "description",
        "notes", "why", "comment"}
commits = sys.argv[1:]

def load(c, f):
    s = subprocess.run(["git", "-C", REPO, "show", f"{c}:{f}"], capture_output=True, text=True)
    if s.returncode:
        return None
    return yaml.safe_load(s.stdout)

def flat(o, p=""):
    out = {}
    if isinstance(o, dict):
        for k, v in o.items():
            out.update(flat(v, f"{p}/{k}"))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            out.update(flat(v, f"{p}[{i}]"))
    else:
        out[p] = o
    return out

def last_key(path):
    k = path.rsplit("/", 1)[-1]
    return k.split("[")[0]

for f in ["orchestra/contracts/tolerances.yaml", "orchestra/contracts/gates.yaml"]:
    print("=====", f)
    prev = None
    for c in commits:
        cur = flat(load(c, f))
        if prev is not None:
            keys = sorted(set(prev) | set(cur))
            ntext = []
            textonly = []
            for k in keys:
                a, b = prev.get(k, "<absent>"), cur.get(k, "<absent>")
                if a == b:
                    continue
                if last_key(k) in TEXT:
                    textonly.append(k)
                    if k in prev: print("   [modified text]", k)
                else:
                    ntext.append((k, a, b))
            print(f"--- {pc} -> {c}: {len(textonly)} text-field changes, {len(ntext)} non-text changes")
            for k, a, b in ntext:
                sa, sb = repr(a)[:90], repr(b)[:90]
                print(f"   {k}: {sa} -> {sb}")
            for k in textonly:
                if last_key(k) in ("metric", "horizon", "dataset", "nan_rule"):
                    print(f"   [text-but-check] {k}: {repr(prev.get(k,'<absent>'))[:160]} -> {repr(cur.get(k,'<absent>'))[:160]}")
        prev, pc = cur, c
