"""Read-only audit helper: stub-failure records vs the frozen expected ids (P3-AUD1 item 5)."""
import json, os, glob, subprocess, sys
REPO = "/home/danliba/parcels-gpu"
R = os.path.expanduser("~/.orchestra-results")

def load(rel):
    return json.load(open(os.path.join(R, rel)))

def expected(suite):
    d = json.load(open(os.path.join(REPO, "tests/contract/expected_ids", suite + ".json")))
    return d if isinstance(d, list) else d.get("ids", d)

STUB = {
    "runloop": "runloop/20261128T190744040349Z-37bd046b15-main.json",
    "output": "output/20261128T192639229031Z-499677fcc9-main.json",
    "kelpstep": "kelpstep/20261128T204156143604Z-d785d12350-dirty-main.json",
    "conversion": "conversion/20261128T191548788078Z-eaaaa17e70-dirty-main.json",
}
NEW = {
    "runloop": lambda n: True,
    "output": lambda n: True,
    "kelpstep": lambda n: "/test_g2" in n and "a_" in n.split("/")[-1].split("::")[0],
    "conversion": lambda n: "test_g11b_" in n,
    "harness": lambda n: "test_g0" in n and "a_" in n.split("/")[-1].split("::")[0],
}

if 0: print("== results dir listing (P3 window)")
for s in ([] if 1 else ["harness", "runloop", "output", "kelpstep", "conversion"]):
    fs = sorted(os.path.basename(f) for f in glob.glob(os.path.join(R, s, "202611*.json")))
    fs = [f for f in fs if f >= "20261122T2"]
    print(s, len(fs))
    for f in fs:
        print("   ", f)

for suite, rel in STUB.items():
    d = load(rel)
    exp = expected(suite)
    if isinstance(exp, dict):
        print(suite, "expected ids is a dict with keys", list(exp)[:5]); exp = list(exp)
    out = {t["nodeid"]: t["outcome"] for t in d["tests"]}
    ext = d.get("extra") or {}
    new = [n for n in exp if NEW[suite](n)]
    print(f"\n== {suite}: stub record {rel} commit {d['commit']} dirty {d['dirty']} kexpr {d['kexpr']} tree_fp==end {d['tree_fp']==d['tree_fp_end']}")
    print(f"   expected {len(exp)}, new-in-P3 {len(new)}, in record {len(out)}")
    missing = [n for n in new if n not in out]
    passed = [n for n in new if out.get(n) == "passed"]
    skipped = [n for n in new if out.get(n) == "skipped"]
    print(f"   new ids missing from stub record: {len(missing)}")
    for n in missing: print("      MISSING", n)
    print(f"   new ids PASSED on the stub record: {len(passed)}")
    for n in passed: print("      PASSED", n)
    print(f"   new ids skipped: {len(skipped)}")
    cls = {}
    for n in new:
        if out.get(n) == "failed":
            c = (ext.get(n) or {}).get("failure_class", "?")
            cls[c] = cls.get(c, 0) + 1
    print("   classes of new failures:", cls)
    # test files changed between the stub-record commit and the freeze cbda5286
    r = subprocess.run(["git", "-C", REPO, "diff", "--stat", d["commit"], "cbda5286", "--", "tests/contract/" + suite], capture_output=True, text=True)
    print("   test-file changes between the record commit and the freeze:\n" + "\n".join("      " + l for l in r.stdout.splitlines()))
