import subprocess
import sys

import yaml

REPO = "/home/danliba/parcels-gpu"
results = {}
for name in ("gates.yaml", "tolerances.yaml"):
    rel = f"orchestra/contracts/{name}"
    old = yaml.safe_load(subprocess.run(["git", "-C", REPO, "show", f"HEAD:{rel}"], capture_output=True, text=True, check=True).stdout)
    with open(f"{REPO}/{rel}") as fh:
        new = yaml.safe_load(fh)
    results[name] = (old, new)


def diff(a, b, path=""):
    out = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b), key=str):
            if k not in a:
                out.append(f"ADDED {path}/{k}")
            elif k not in b:
                out.append(f"REMOVED {path}/{k}")
            else:
                out += diff(a[k], b[k], f"{path}/{k}")
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            out += diff(x, y, f"{path}[{i}]")
    elif a != b:
        out.append(f"CHANGED {path}: {str(a)[:60]!r} -> {str(b)[:60]!r}")
    return out


for name, (old, new) in results.items():
    d = diff(old, new)
    print(name, "parses;", len(d), "changes")
    for line in d:
        print("  ", line)
sys.exit(0)
