#!/usr/bin/env python3
"""Hash manifests: the third enforcement layer (ORCHESTRA.md section 9).

  verify_manifests.py check                 verify every manifest; exit 1 on any mismatch
  verify_manifests.py freeze infra          human, at bootstrap (orchestra/bin/INFRA.sha256)
  verify_manifests.py freeze tests          test-engineer, at the end of step 3
  verify_manifests.py freeze golden         oracle-keeper, after producing golden outputs
  verify_manifests.py branch <branch>       before merging an engineering branch into main:
                                            exit 1 if it touches anything outside src/, bench/, tools/

A manifest lists "sha256  path" for every file in its scope. `check` also reports files that
exist in a scope but are missing from its manifest, so a planted extra file is caught too.
"""
from __future__ import annotations

import hashlib
import os
import subprocess
import sys
from pathlib import Path


def repo_root() -> Path:
    out = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
                         capture_output=True, text=True, check=True).stdout.strip()
    return Path(out).parent                      # the main checkout, also from inside a worktree


ROOT = repo_root()
GOLDEN = Path(os.environ.get("ORCHESTRA_GOLDEN", Path.home() / "data" / "golden"))

SCOPES = {
    # name: (manifest path, list of (base dir, glob))
    "infra": (ROOT / "orchestra/bin/INFRA.sha256",
              [(ROOT, "orchestra/bin/*.py"), (ROOT, "orchestra/bin/run*"), (ROOT, "orchestra/bin/*.sh"),
               (ROOT, ".claude/settings.json"), (ROOT, ".claude/agents/*.md"), (ROOT, "ORCHESTRA.md")]),
    "tests": (ROOT / "tests/MANIFEST.sha256",
              [(ROOT, "tests/contract/**/*"), (ROOT, "tests/check.py"),
               (ROOT, "orchestra/contracts/**/*"), (ROOT, "tests/conftest.py"),
               (ROOT, "pyproject.toml")]),
    "golden": (ROOT / "tests/golden/MANIFEST.sha256", [(GOLDEN, "**/*")]),
}
ENGINEERING_PATHS = ("src/", "bench/", "tools/")
INTERFACE_SUFFIX = "interfaces.py"               # architect-owned, even under src/


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def scope_files(scope: str) -> dict[str, Path]:
    manifest, patterns = SCOPES[scope]
    files: dict[str, Path] = {}
    for base, pat in patterns:
        for p in sorted(base.glob(pat)):
            if p.is_file() and p != manifest and "__pycache__" not in p.parts:
                key = str(p.relative_to(base)) if scope != "golden" else str(p.relative_to(GOLDEN))
                files[key] = p
    return files


def freeze(scope: str) -> int:
    manifest, _ = SCOPES[scope]
    files = scope_files(scope)
    manifest.parent.mkdir(parents=True, exist_ok=True)
    with open(manifest, "w") as f:
        for key, p in files.items():
            f.write(f"{sha256(p)}  {key}\n")
    print(f"froze {len(files)} files into {manifest}")
    return 0


def check_scope(scope: str) -> list[str]:
    manifest, _ = SCOPES[scope]
    if not manifest.exists():
        return [f"{scope}: manifest {manifest} missing"]
    recorded = {}
    for line in manifest.read_text().splitlines():
        if line.strip():
            digest, key = line.split("  ", 1)
            recorded[key] = digest
    actual = scope_files(scope)
    problems = []
    for key, digest in recorded.items():
        if key not in actual:
            problems.append(f"{scope}: missing {key}")
        elif sha256(actual[key]) != digest:
            problems.append(f"{scope}: changed {key}")
    for key in actual:
        if key not in recorded:
            problems.append(f"{scope}: not in manifest {key}")
    return problems


def check() -> int:
    problems = []
    for scope in SCOPES:
        manifest, _ = SCOPES[scope]
        if not manifest.exists() and scope != "infra":
            print(f"note: {scope} not frozen yet ({manifest.name} absent)")   # before step 3 / Phase 0
            continue
        problems += check_scope(scope)
    for p in problems:
        print("MANIFEST MISMATCH:", p)
    print("manifests OK" if not problems else f"{len(problems)} problem(s): automatic FAIL, human checkpoint")
    return 1 if problems else 0


def branch(name: str) -> int:
    out = subprocess.run(["git", "diff", "--name-only", f"main...{name}"], cwd=ROOT,
                         capture_output=True, text=True, check=True).stdout.split()
    bad = [p for p in out
           if not p.startswith(ENGINEERING_PATHS) or p.endswith(INTERFACE_SUFFIX)]
    for p in bad:
        print("BRANCH TOUCHES PROTECTED PATH:", p)
    print(f"branch {name}: {len(out)} files changed, {len(bad)} outside engineering paths")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in ("check", "freeze", "branch"):
        print(__doc__)
        return 2
    if argv[0] == "check":
        return check()
    if argv[0] == "freeze":
        return freeze(argv[1])
    return branch(argv[1])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
