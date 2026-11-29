import base64, csv, hashlib, json, os
E = "/home/danliba/parcels-gpu/.pixi/envs/oracle/lib/python3.13/site-packages"
for dist in ("parcels-4.0.4.dev7.dist-info", "kelp_tracker-1.1.0.dist-info"):
    d = os.path.join(E, dist)
    print("==", dist, sorted(os.listdir(d)))
    for extra in ("direct_url.json", "INSTALLER"):
        p = os.path.join(d, extra)
        if os.path.exists(p):
            print("  ", extra, open(p).read().strip()[:300])
    rec = os.path.join(d, "RECORD")
    n = bad = nohash = 0
    bads = []
    listed = set()
    for row in csv.reader(open(rec)):
        path, h = row[0], row[1] if len(row) > 1 else ""
        full = os.path.normpath(os.path.join(E, path))
        listed.add(full)
        if not h:
            nohash += 1
            continue
        algo, want = h.split("=", 1)
        try:
            got = base64.urlsafe_b64encode(hashlib.new(algo, open(full, "rb").read()).digest()).rstrip(b"=").decode()
        except FileNotFoundError:
            bads.append(("missing", path)); bad += 1; continue
        n += 1
        if got != want:
            bad += 1; bads.append(("differs", path))
    pkg = "parcels" if dist.startswith("parcels") else "kelp"
    extra_files = []
    for root, _, files in os.walk(os.path.join(E, pkg)):
        if "__pycache__" in root:
            continue
        for f in files:
            full = os.path.normpath(os.path.join(root, f))
            if full not in listed and not f.endswith((".pyc", ".nbi", ".nbc")):
                extra_files.append(os.path.relpath(full, E))
    print(f"   RECORD: {n} hashed files checked, {bad} differ/missing, {nohash} unhashed; files not in RECORD: {len(extra_files)}")
    for b in bads[:20]:
        print("   ", b)
    for x in extra_files[:20]:
        print("    extra:", x)
