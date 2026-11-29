import json, sys, collections, glob, os
sys.path.insert(0, "/home/danliba/parcels-gpu/tests")
sys.path.insert(0, "/home/danliba/parcels-gpu/orchestra/bin")
import check  # noqa: E402

R = os.path.expanduser("~/.orchestra-results")
EMPTY = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
cfg, man = check.config_hashes(), check.manifest_hashes()
print("current cfg", cfg)
print("current man", man)
for f in sorted(glob.glob(f"{R}/*/*08e5e56528*.json")):
    r = json.load(open(f))
    oc = collections.Counter(t["outcome"] for t in r["tests"])
    suite = r["suite"]
    why = check.reject_reason(r, "08e5e56528", "main", EMPTY, cfg, man)
    exf = f"/home/danliba/parcels-gpu/tests/contract/expected_ids/{suite}.json"
    ids = set(json.load(open(exf))["ids"]) if os.path.exists(exf) else set()
    got = {t["nodeid"] for t in r["tests"]}
    dup = len(r["tests"]) - len(got)
    print(f"== {f.split('/')[-2]}/{f.split('/')[-1]}")
    print(f"   exit {r['exitstatus']} outcomes {dict(oc)} dirty {r['dirty']} heavy {r.get('heavy')} rss {r.get('peak_rss_mb')} MB "
          f"elapsed {r.get('elapsed_s')} s lockwait {r.get('lock_wait_s')}")
    print(f"   kexpr {r['kexpr']} cmd {r.get('pytest_cmd')} pytest_env {r['pytest_env']} data_env {r['data_env']}")
    print(f"   tree_fp empty {r['tree_fp']==EMPTY} end empty {r['tree_fp_end']==EMPTY} cfg same {r['config_sha256']==cfg} "
          f"man same {(r['derived_manifest_sha256'], r['golden_manifest_sha256'])==(man['derived_manifest_sha256'], man['golden_manifest_sha256'])}")
    print(f"   expected {len(ids)} got {len(got)} missing {len(ids-got)} unexpected {len(got-ids)} dup {dup} reject={why}")
    for t in r["tests"]:
        if t["outcome"] not in ("passed",):
            print("     NONPASS", t["nodeid"], t["outcome"])
