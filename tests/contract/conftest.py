"""Shared pytest plumbing for tests/contract/** (owned by the test-engineer).

1. Sidecar: per-test properties (record_property) and skip reasons are written to "<$ORCHESTRA_RESULTS_FILE>.extra";
   tests/check.py merges them into the results JSON under "extra" (the pytest_results plugin does not keep them).
2. Fixtures for the harness suite: scratch sparse clones of this checkout (never the checkout itself).
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))      # p0lib.py lives next to this file
from p0lib import REPO, run  # noqa: E402



_extra: dict[str, dict] = {}


def pytest_runtest_logreport(report):
    ent = _extra.setdefault(report.nodeid, {})
    for k, v in report.user_properties:
        ent[k] = v
    if report.skipped and report.longrepr is not None:
        lr = report.longrepr
        reason = lr[2] if isinstance(lr, tuple) and len(lr) == 3 else str(lr)
        ent["skip_reason"] = reason.removeprefix("Skipped: ")


# ---- failure classification (MERGE_SPEC v1.37 E5): stub / assert / code / other, from the innermost repository frame
_SKIP_PARTS = {"site-packages", ".pixi", ".git", "__pycache__"}


def _repo_rel(path) -> Path | None:
    try:
        pth = Path(str(path))
        if pth.suffix != ".py" or not pth.resolve().is_file():     # compiled / third-party frame (e.g. scipy _ckdtree.pyx, whose
            return None                                           # relative path would resolve under the repo root by mistake)
        rel = pth.resolve().relative_to(REPO.resolve())
    except (ValueError, OSError):
        return None
    return None if _SKIP_PARTS & set(rel.parts) else rel


def classify_failure(excinfo) -> dict:
    """stub = NotImplementedError raised in src/parcels/**/interfaces.py; assert = AssertionError or pytest's Failed
    raised in a test file (tests/contract/**/test_*.py); code = any other exception (or an assertion outside a test
    file) whose innermost repository frame is under src/parcels/; other = everything else (test code, conftest, p0lib /
    p1lib / p2lib helpers). The innermost frame is the last traceback entry inside the repository (site-packages and the
    pixi environment are not the repository)."""
    exc = excinfo.value
    exc_type = type(exc).__name__
    crash = None
    for entry in excinfo.traceback:
        rel = _repo_rel(entry.path)
        if rel is not None:
            crash = rel
    info = {"exc_type": exc_type, "crash_path": str(crash) if crash else None,
            "message": str(exc).strip().splitlines()[0][:300] if str(exc).strip() else ""}
    parts = crash.parts if crash else ()
    if crash and parts[:2] == ("src", "parcels"):
        cls = "stub" if isinstance(exc, NotImplementedError) and crash.name == "interfaces.py" else "code"
    elif crash and parts[:2] == ("tests", "contract") and crash.name.startswith("test_") \
            and (isinstance(exc, AssertionError) or exc_type == "Failed"):
        cls = "assert"
    else:
        cls = "other"
    info["failure_class"] = cls
    return info


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    if rep.failed and call.excinfo is not None:
        ent = _extra.setdefault(item.nodeid, {})
        if "failure_class" not in ent:                   # the first failing phase decides
            ent.update(classify_failure(call.excinfo))


def pytest_collectreport(report):
    if report.failed:
        ent = _extra.setdefault(report.nodeid or "<collection>", {})
        crash = getattr(getattr(report.longrepr, "reprcrash", None), "message", "") or str(report.longrepr)[-300:]
        ent.update({"exc_type": "collection error", "crash_path": str(report.nodeid), "failure_class": "other",
                    "message": crash.strip().splitlines()[-1][:300] if crash.strip() else ""})


def pytest_sessionfinish(session, exitstatus):
    out = os.environ.get("ORCHESTRA_RESULTS_FILE")
    if out:
        ent = {k: v for k, v in _extra.items() if v}
        Path(str(out) + ".extra").parent.mkdir(parents=True, exist_ok=True)
        Path(str(out) + ".extra").write_text(json.dumps(ent, indent=1, default=str))


# ---------------------------------------------------------------- harness fixtures

@pytest.fixture(scope="session")
def repo() -> Path:
    return REPO


@pytest.fixture
def make_clone(tmp_path):
    """Factory: a scratch sparse `git clone --shared` of this checkout's HEAD, with this checkout's working copies of
    tests/check.py, tests/contract/, orchestra/bin and orchestra/contracts overlaid. Nothing is ever written to
    the checkout itself."""
    n = [0]

    def make(name: str | None = None) -> Path:
        n[0] += 1
        dst = tmp_path / (name or f"clone{n[0]}")
        run(["git", "clone", "-q", "--shared", "--no-checkout", str(REPO), str(dst)], tmp_path, check=True)
        # no tests/__init__.py and no tests/conftest.py: both import the whole fork (about 9 s on this machine)
        run(["git", "sparse-checkout", "set", "--no-cone", "/src/", "/orchestra/", "/pyproject.toml", "/.claude/",
             "/ORCHESTRA.md", "/tests/check.py"], dst, check=True)
        run(["git", "checkout", "-q"], dst, check=True)
        (dst / "tests" / "contract").mkdir(parents=True, exist_ok=True)
        ign = shutil.ignore_patterns("__pycache__", "*.pyc")
        shutil.copy2(REPO / "tests" / "check.py", dst / "tests" / "check.py")
        shutil.copytree(REPO / "tests" / "contract", dst / "tests" / "contract", dirs_exist_ok=True, ignore=ign)
        shutil.copytree(REPO / "orchestra" / "bin", dst / "orchestra" / "bin", dirs_exist_ok=True, ignore=ign)
        shutil.copytree(REPO / "orchestra" / "contracts", dst / "orchestra" / "contracts", dirs_exist_ok=True,
                        ignore=ign)
        return dst
    return make


# ---------------------------------------------------------------- data/mesh fixtures (numpy + netCDF4 only)

@pytest.fixture(scope="session")
def crop():
    import p0lib
    return p0lib.Crop()


@pytest.fixture(scope="session")
def crop_peru():
    import p0lib
    if p0lib.DATASET != "peru":
        pytest.skip("this test needs the full Peru crop (ORCHESTRA_P0_DATASET=piece skips it)")
    return p0lib.Crop("peru")


def _oracle(args, scratch):
    import p0lib
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    p = run([REPO / "orchestra" / "bin" / "run-oracle", "python", "-I", *args], REPO, env=env, timeout=1800)
    return p


@pytest.fixture(scope="session")
def kelp_mesh(crop, tmp_path_factory):
    """KELP (orchestra/bin/run-oracle subprocess) loads the derived mesh in cgrid mode; the dump is compared by the
    tests in the default env."""
    import numpy as np
    import p0lib
    p0lib.require(crop.mesh_path)
    out = tmp_path_factory.mktemp("kelp_mesh") / "mesh.npz"
    script = Path(__file__).resolve().parent / "kelp_dump.py"
    p = _oracle([script, "mesh", "--mesh", crop.mesh_path, "--out", out], out.parent)
    assert out.exists(), f"KELP dump failed rc={p.returncode}\n{p.stdout[-3000:]}\n{p.stderr[-3000:]}"
    z = np.load(out, allow_pickle=False)
    d = {k: z[k] for k in z.files}
    d["info"] = json.loads(str(d["info"]))
    d["log"] = str(d["log"])
    return d


@pytest.fixture(scope="session")
def kelp_forcing(crop, tmp_path_factory):
    """KELP's NemoReader values at the sampled points of every subset (one subprocess for all subsets)."""
    import numpy as np
    import p0lib
    p0lib.require(crop.mesh_path, *crop.forc.values())
    samples = p0lib.sample_points(crop)
    names = [n for n in samples if not n.startswith("_")]
    rec, k, j, i = (np.concatenate([samples[n][q] for n in names]) for q in range(4))
    d = tmp_path_factory.mktemp("kelp_forcing")
    idx = {f"{v}_{c}": a for v in "uvts" for c, a in zip(("rec", "k", "j", "i"), (rec, k, j, i))}
    np.savez(d / "idx.npz", **idx)
    script = Path(__file__).resolve().parent / "kelp_dump.py"
    out = d / "forcing.npz"
    p = _oracle([script, "forcing", "--mesh", crop.mesh_path, "--forcing-t", crop.forc["T"], "--idx", d / "idx.npz",
                 "--out", out], d)
    assert out.exists(), f"KELP dump failed rc={p.returncode}\n{p.stdout[-3000:]}\n{p.stderr[-3000:]}"
    z = np.load(out, allow_pickle=False)
    info = json.loads(str(z["info"]))
    assert info["ok"], info.get("error")
    sizes = np.cumsum([0] + [len(samples[n][0]) for n in names])
    return {"samples": samples, "names": names, "bounds": dict(zip(names, zip(sizes[:-1], sizes[1:]))),
            "rec": rec, "k": k, "j": j, "i": i, "vals": {v: z[f"{v}_val"] for v in "uvts"}, "log": str(z["log"])}


# ---------------------------------------------------------------- mesh fixtures (G0.5b): oracle-keeper's Fix_W reference
@pytest.fixture(scope="session")
def fixw(crop, tmp_path_factory):
    """oracle/fixw_mesh.py (P0-T2, Fix_W.ipynb cells 3-6 verbatim) run once per session through orchestra/bin/run-oracle on the
    crop's global 0-based inclusive slice; one extra row north and column east. -> dict e3t_full (50, ny+1, nx+1),
    depthw_ps, H_bottom. No fork, kelp or tools/ import (R-001)."""
    import numpy as np
    import p0lib
    p0lib.require(crop.mesh_path)
    script = p0lib.ORACLE_DIR / "fixw_mesh.py"
    if not script.exists():
        pytest.skip(f"oracle-keeper's reference script not present yet: {script}")
    out = tmp_path_factory.mktemp("fixw") / "fixw.nc"
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    p = run([REPO / "orchestra" / "bin" / "run-oracle", "python", "-I", script, "--slice", crop.ys, crop.ye, crop.xs,
             crop.xe, "--out", out], REPO, env=env, timeout=1800)
    assert out.exists(), f"oracle/fixw_mesh.py failed rc={p.returncode}\n{p.stdout[-2000:]}\n{p.stderr[-3000:]}"
    res = {}
    with p0lib.nc(out) as d:
        for v in ("e3t_full", "depthw_ps", "H_bottom"):
            dims = tuple("z" if q == "depthw" else q for q in d[v].dimensions)     # depthw_ps carries the dim "depthw"
            want = ("z", "y", "x") if len(dims) == 3 else ("y", "x")
            assert set(dims) == set(want), f"{v}: unexpected dims {dims}"
            res[v] = np.transpose(np.asarray(d[v][...]), [dims.index(w) for w in want])
            res[v + "_dtype"] = str(res[v].dtype)
    assert res["e3t_full"].shape == (50, crop.ny + 1, crop.nx + 1), res["e3t_full"].shape
    assert res["H_bottom"].shape == (crop.ny + 1, crop.nx + 1)
    return res
