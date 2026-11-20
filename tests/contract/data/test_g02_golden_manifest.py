"""G0.2 golden_manifest: `orchestra/bin/verify_manifests.py check` exits 0 with the golden manifest verified (no missing or
changed file under ~/data/golden/) and every file under ~/data/golden/p0/ is listed in it."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

from p0lib import GOLDEN, GOLDEN_ROOT, REPO

MAIN = Path(os.environ.get("ORCHESTRA_MAIN", REPO))


def test_verify_manifests_check_passes_with_golden_frozen():
    if not GOLDEN.exists() or not any(p.is_file() for p in GOLDEN.rglob("*")):
        pytest.skip(f"no golden outputs yet under {GOLDEN}")
    manifest = MAIN / "tests" / "golden" / "MANIFEST.sha256"
    assert manifest.exists(), "golden manifest not frozen (python3 -I orchestra/bin/verify_manifests.py freeze golden)"
    p = subprocess.run([sys.executable, "-I", str(REPO / "orchestra" / "bin" / "verify_manifests.py"), "check"],
                       cwd=REPO, capture_output=True, text=True)
    assert p.returncode == 0, p.stdout + p.stderr
    assert "golden not frozen" not in p.stdout
    assert "manifests OK" in p.stdout


def test_every_golden_file_is_in_the_manifest():
    files = sorted(p for p in GOLDEN.rglob("*") if p.is_file()) if GOLDEN.exists() else []
    if not files:
        pytest.skip(f"no golden outputs yet under {GOLDEN}")
    manifest = MAIN / "tests" / "golden" / "MANIFEST.sha256"
    assert manifest.exists(), "golden manifest not frozen"
    listed = {line.split("  ", 1)[1] for line in manifest.read_text().splitlines() if line.strip()}
    unlisted = [str(p.relative_to(GOLDEN_ROOT)) for p in files if str(p.relative_to(GOLDEN_ROOT)) not in listed]
    assert not unlisted, f"{len(unlisted)} golden files not in the manifest, e.g. {unlisted[:3]}"
    assert any(k.startswith("p0/") for k in listed)
