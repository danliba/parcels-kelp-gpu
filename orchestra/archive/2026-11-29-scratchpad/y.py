import json, glob, os
for s in ["output", "runloop"]:
    fs = sorted(glob.glob(os.path.expanduser(f"~/.orchestra-results/{s}/*08e5e56528-main.json")))
    d = json.load(open(fs[-1]))
    print(s, json.dumps(d["extra"], indent=1, sort_keys=True))
