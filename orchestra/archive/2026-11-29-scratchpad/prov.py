import json, sys
for name in ("parcels_schema", "kelp_multistep", "analytic_sphere"):
    p = f"/home/danliba/data/golden/p3/{name}/PROVENANCE.json"
    d = json.load(open(p))
    print("=====", name)
    def show(o, pre="", depth=0):
        if isinstance(o, dict):
            for k, v in o.items():
                if isinstance(v, (dict, list)) and depth < 3:
                    print(f"{pre}{k}:")
                    show(v, pre + "  ", depth + 1)
                else:
                    s = json.dumps(v)
                    print(f"{pre}{k}: {s[:220]}")
        elif isinstance(o, list):
            for i, v in enumerate(o[:40]):
                if isinstance(v, (dict, list)):
                    print(f"{pre}[{i}]")
                    show(v, pre + "  ", depth + 1)
                else:
                    print(f"{pre}[{i}] {json.dumps(v)[:220]}")
    show(d)
