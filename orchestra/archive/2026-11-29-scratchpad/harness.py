import json, os, glob
R = os.path.expanduser("~/.orchestra-results")
for f in sorted(glob.glob(os.path.join(R, "harness", "2026112*.json"))):
    d = json.load(open(f))
    out = {t["nodeid"]: t["outcome"] for t in d["tests"]}
    new = {k: v for k, v in out.items() if "test_g01a_" in k or "test_g06a_" in k}
    fails = {k.split("::")[-1]: v for k, v in new.items() if v != "passed"}
    print(os.path.basename(f), "commit", d.get("commit"), "dirty", d.get("dirty"), "kexpr", d.get("kexpr"), "n", len(out),
          "new", len(new), "new not passed", len(fails))
    for k, v in list(fails.items())[:12]:
        print("     ", v, k)
    sf = d.get("stub_failures")
    if sf:
        print("   stub_failures:", sf.get("counts"), "passed_on_stubs", sf.get("passed_on_stubs"))
