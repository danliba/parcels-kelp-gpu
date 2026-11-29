"""Shared helpers of the Phase 4 fixtures (MERGE_SPEC v1.65): sha256, PROVENANCE.json writer. Imports neither the fork nor tools/.
Plain python + numpy only (works in the oracle env and in the default env). Its sha256 is recorded in every PROVENANCE.json."""
import hashlib
import json
import os
import platform
import subprocess
import sys
from datetime import datetime, timezone

REPO = "/home/danliba/parcels-gpu"
G = "/home/danliba/data/golden"
P4 = f"{G}/p4"
KELP_COMMIT = "e72e3b76f5463d13eb1ee9081c89236b6356ac91"
PARCELS_COMMIT = "6befcc7005014dd9e97f438137d4ef71a8b4770a"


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
    st = subprocess.run(["git", "-C", REPO, "status", "--short", "--"] + [os.path.relpath(p, REPO) for p in paths if p.startswith(REPO)],
                        capture_output=True, text=True).stdout.strip()
    return head, st


def write_provenance(out_dir, task, script, extra_scripts, inputs, command, checks, files, code, env_extra=None, extra=None):
    import numpy
    paths = [script] + list(extra_scripts)
    head, st = git_info(*paths)
    env = dict(python=sys.version, platform=platform.platform(), numpy=numpy.__version__)
    env.update(env_extra or {})
    prov = dict(task=task, contract="MERGE_SPEC v1.65 (D-104)",
                created_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                code=code, script=script, script_sha256=sha(script),
                producing_scripts=[dict(path=p, sha256=sha(p)) for p in paths],
                repo_git_head=head, git_status_of_scripts=st or "clean (tracked, unmodified)",
                command=command, inputs=inputs, files=files, self_checks=checks, env=env, **(extra or {}))
    with open(f"{out_dir}/PROVENANCE.json", "w") as f:
        json.dump(prov, f, indent=1, default=str)
    return prov
