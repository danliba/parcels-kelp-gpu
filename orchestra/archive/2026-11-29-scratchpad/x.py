import json, glob, os
for s in ["harness", "data", "mesh", "conversion", "wfield", "kelpstep", "output", "runloop"]:
    fs = sorted(glob.glob(os.path.expanduser(f"~/.orchestra-results/{s}/*08e5e56528-main.json")))
    d = json.load(open(fs[-1]))
    print(s, os.path.basename(fs[-1]))
    print("  scalars:", {k: v for k, v in d.items() if not isinstance(v, (dict, list))})
    print("  containers:", {k: (type(v).__name__, len(v)) for k, v in d.items() if isinstance(v, (dict, list))})
