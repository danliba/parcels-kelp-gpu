"""Shared helpers of the Phase 3 fixtures (MERGE_SPEC v1.43): sha256, PROVENANCE.json writer. Oracle env only (or plain numpy).
Imports neither the fork nor tools/. Its sha256 is recorded in every PROVENANCE.json next to the script's own."""
import hashlib
import json
import os
import platform
import subprocess
import sys
from datetime import datetime, timezone

REPO = "/home/danliba/parcels-gpu"
D = "/home/danliba/data/derived/p0"
G = "/home/danliba/data/golden"
P3 = f"{G}/p3"
KELP_COMMIT = "e72e3b76f5463d13eb1ee9081c89236b6356ac91"
PARCELS_COMMIT = "6befcc7005014dd9e97f438137d4ef71a8b4770a"
RUN_ORACLE = f"{REPO}/orchestra/bin/run-oracle"
LOCK = f"{REPO}/orchestra/bin/lock.py"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def file_entry(p):
    return dict(bytes=os.path.getsize(p), sha256=sha(p))


def git_info(*paths):
    head = subprocess.run(["git", "-C", REPO, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    st = subprocess.run(["git", "-C", REPO, "status", "--short", "--"] + [os.path.relpath(p, REPO) for p in paths],
                        capture_output=True, text=True).stdout.strip()
    return head, st


def provenance(out_dir, task, script, extra_scripts, inputs, command, checks, files, codes, extra=None):
    """codes: 'kelp', 'parcels' or 'both'."""
    import numpy
    import xarray
    paths = [script] + list(extra_scripts)
    head, st = git_info(*paths)
    env = dict(python=sys.version, platform=platform.platform(), numpy=numpy.__version__, xarray=xarray.__version__,
               oracle_env="orchestra/bin/run-oracle (.pixi/envs/oracle)")
    code = {}
    if codes in ("kelp", "both"):
        import kelp
        env["kelp"] = kelp.__version__
        code["kelp"] = f"KELP (CliDyn/kelp PR #6) commit {KELP_COMMIT}, kelp-tracker {kelp.__version__} in the oracle env (unmodified)"
    if codes in ("parcels", "both"):
        import parcels
        env["parcels"] = parcels.__version__
        code["stock_parcels"] = (f"stock Parcels v4 commit {PARCELS_COMMIT} (6befcc70), parcels {parcels.__version__} "
                                 f"in the oracle env (unmodified)")
    prov = dict(task=task, contract="MERGE_SPEC v1.43 (D-073)",
                created_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                code=code, script=script, script_sha256=sha(script),
                producing_scripts=[dict(path=p, sha256=sha(p)) for p in paths],
                repo_git_head=head, git_status_of_scripts=st or "clean (tracked, unmodified)",
                command=command, inputs=inputs, files=files, self_checks=checks, env=env, **(extra or {}))
    with open(f"{out_dir}/PROVENANCE.json", "w") as f:
        json.dump(prov, f, indent=1, default=str)
    return prov
