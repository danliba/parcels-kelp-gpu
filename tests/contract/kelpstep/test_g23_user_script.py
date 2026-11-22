"""G2.3 user_script_diff and user_script_runs (tolerances.yaml P2.G2.3 user_script_diff, user_script_runs; MERGE_SPEC v1.29 D1-D5,
v1.25 C1 (i) (a), C6).

user_script_diff (pure text, needs no fork code): the stock script oracle/golden_parcels.py and the fork's copy
tests/contract/kelpstep/scripts/golden_parcels_kelp.py are read as bytes and tokenized with tokenize.tokenize; the ENCODING
token is dropped; the sequences of (token type, token string) are compared position by position, comments, docstrings, blank
lines and import lines included. Pass iff equal length and exactly one differing position: stock NAME "AdvectionRK4_3D",
fork NAME "AdvectionRK4_3D_KELP". The stock file's sha256 equals the value recorded below at the freeze (the stock side
cannot drift). This entry is a text test and PASSES on the stubs (stated in the P2-T3 report).

user_script_runs: the copy runs in the fork env (orchestra/bin/run python <copy> --days 1 --out-dir <scratch> --release <the
G2.1 release set file>) with PARCELS_KELP_CONFIG and PARCELS_KELP_MESH both removed from the subprocess environment (case (i) (a):
no config file, nothing set, the mesh inferred from the source of the script's glamf / gphif), the production default
continuity + fixw. Pass iff: exit code 0; parcels_traj.parquet holds exactly the output times 0, 14400, ..., 86400 s; 10000
distinct particle ids at t = 0; every written lon / lat within [min, max] of the mesh glamf / gphif and every z within [0, max
column depth H]; the median horizontal displacement between t = 0 and t = 86400 s of particles never deleted > 1 m;
parcels_deletions.csv exists and every status_code in it is 51 or 60; stdout / stderr contain the C6 INFO line naming
w_source=continuity, w_surface=fixw and mesh_source=fieldset.
"""
import hashlib
import io
import os
import re
import subprocess
import tokenize
from pathlib import Path

import numpy as np
import pytest

import p1lib
import p2lib
import parcels.kelp.run.interfaces as ri
from p0lib import REPO

STOCK = REPO / "oracle" / "golden_parcels.py"
FORK = REPO / "tests" / "contract" / "kelpstep" / "scripts" / "golden_parcels_kelp.py"
STOCK_SHA256 = "3f82c639df6e7d60046216c4d7e5f40939759c57bca395dc2016f68d239d0632"     # recorded at the freeze (P2-T3)


def tokens(data: bytes):
    toks = list(tokenize.tokenize(io.BytesIO(data).readline))
    return [(t.type, t.string) for t in toks if t.type != tokenize.ENCODING]


def token_diff(stock: bytes, fork: bytes):
    """(equal_length, [(position, stock_token, fork_token)]) of two sources."""
    a, b = tokens(stock), tokens(fork)
    if len(a) != len(b):
        return False, []
    return True, [(i, x, y) for i, (x, y) in enumerate(zip(a, b)) if x != y]


NAME = tokenize.NAME


def test_stock_script_is_the_recorded_one():
    assert hashlib.sha256(STOCK.read_bytes()).hexdigest() == STOCK_SHA256, "oracle/golden_parcels.py changed since the freeze"


def test_fork_copy_differs_in_exactly_one_name_token():
    same_len, diff = token_diff(STOCK.read_bytes(), FORK.read_bytes())
    assert same_len, "the token sequences have different lengths"
    assert len(diff) == 1, f"{len(diff)} differing tokens: {diff[:5]}"
    pos, stock_tok, fork_tok = diff[0]
    assert stock_tok == (NAME, "AdvectionRK4_3D") and fork_tok == (NAME, "AdvectionRK4_3D_KELP"), (stock_tok, fork_tok)


def test_token_diff_rejects_changed_copies():
    """The mechanism itself: an added comment, an added import, or AdvectionRK4_3D replaced in two places fail; the unchanged
    copy passes (D3 cell-level test idea)."""
    stock = STOCK.read_bytes()
    good = FORK.read_bytes()
    same, diff = token_diff(stock, good)
    assert same and len(diff) == 1

    def verdict(fork_bytes):
        same, d = token_diff(stock, fork_bytes)
        return same and len(d) == 1 and d[0][1] == (NAME, "AdvectionRK4_3D") and d[0][2] == (NAME, "AdvectionRK4_3D_KELP")

    assert verdict(good)
    assert not verdict(good + b"# a comment\n")
    assert not verdict(b"import os\n" + good)
    two = good.replace(b"3-D RK4 (AdvectionRK4_3D,", b"3-D RK4 (AdvectionRK4_3D_KELP,", 1)     # the name also changed in the docstring
    assert two != good
    assert not verdict(two)
    assert not verdict(stock), "the stock script itself (no change) is not a valid fork copy"


def _env_without_kelp_vars():
    env = dict(os.environ)
    env.pop("PARCELS_KELP_CONFIG", None)
    env.pop("PARCELS_KELP_MESH", None)
    return env


@pytest.fixture(scope="module")
def script_run(tmp_path_factory):
    """One run of the fork copy for one day (a plain function of the module; failures surface in the tests)."""
    out = tmp_path_factory.mktemp("g23_script_run")
    p2lib.need(p2lib.RELEASE_TXT, p2lib.PERU_MESH, *p2lib.W10.values(), what="release set / derived data")
    p = subprocess.run([str(REPO / "orchestra" / "bin" / "run"), "python", str(FORK), "--days", "1", "--out-dir", str(out),
                        "--release", str(p2lib.RELEASE_TXT)], cwd=REPO, env=_env_without_kelp_vars(),
                       capture_output=True, text=True, timeout=3000)
    return {"out": out, "rc": p.returncode, "log": p.stdout + "\n" + p.stderr}


def test_script_exit_code_zero(script_run):
    assert script_run["rc"] == 0, script_run["log"][-3000:]


def test_script_logs_the_c6_line_with_the_defaults_and_mesh_source_fieldset(script_run):
    assert script_run["rc"] == 0, script_run["log"][-3000:]
    lines = [ln for ln in script_run["log"].splitlines() if "KELP path:" in ln and "mesh_path=" in ln]
    assert lines, "no 'KELP path: mesh_path=...' INFO line in stdout / stderr"
    line = lines[-1]
    assert "w_source=continuity" in line and "w_surface=fixw" in line, line
    assert line.rstrip().endswith("mesh_source=fieldset"), line


def test_script_output_times_ids_and_positions(script_run, record_property):
    assert script_run["rc"] == 0, script_run["log"][-3000:]
    import pandas as pd
    traj = script_run["out"] / "parcels_traj.parquet"
    assert traj.exists()
    df = pd.read_parquet(traj)
    times = np.sort(df["t"].unique())
    assert np.array_equal(times, np.arange(0.0, 86401.0, 14400.0)), f"output times {times}"
    assert df.loc[df["t"] == 0.0, "particle_id"].nunique() == p2lib.N_PART
    mf = p1lib.mesh_file()
    for col, arr in (("x", mf["glamf"]), ("y", mf["gphif"])):
        assert df[col].min() >= arr.min() and df[col].max() <= arr.max(), f"{col} outside the mesh"
    s = p1lib.static()
    nlev, zw, e3b = s["nlev"], s["zw"], s["e3b"]
    H = np.where(nlev > 0, zw[np.maximum(nlev.astype(np.int64) - 1, 0)] + e3b, 0.0)
    assert df["z"].min() >= 0.0 and df["z"].max() <= H.max(), f"z range [{df['z'].min()}, {df['z'].max()}], H max {H.max()}"
    dele = pd.read_csv(script_run["out"] / "parcels_deletions.csv")
    deleted = set(dele["particle_id"].tolist())
    a = df[df["t"] == 0.0].set_index("particle_id")
    b = df[df["t"] == 86400.0].set_index("particle_id")
    ids = [i for i in a.index if i not in deleted and i in b.index]
    assert len(ids) > 0
    c = p2lib.kelp_constants()
    dx = (b.loc[ids, "x"].to_numpy(np.float64) - a.loc[ids, "x"].to_numpy(np.float64)) * c["M"] * np.cos(
        a.loc[ids, "y"].to_numpy(np.float64) * c["D2R"])
    dy = (b.loc[ids, "y"].to_numpy(np.float64) - a.loc[ids, "y"].to_numpy(np.float64)) * c["M"]
    med = float(np.median(np.hypot(dx, dy)))
    record_property("median_displacement_m", med)
    record_property("n_deleted", len(deleted))
    assert med > 1.0, f"median horizontal displacement {med} m: the kernel did not move the particles"


def test_script_deletions_are_only_51_or_60(script_run, record_property):
    assert script_run["rc"] == 0, script_run["log"][-3000:]
    import pandas as pd
    path = script_run["out"] / "parcels_deletions.csv"
    assert path.exists()
    dele = pd.read_csv(path)
    codes = sorted(set(dele["status_code"].tolist()))
    record_property("status_codes", codes)
    assert set(codes) <= {51, 60}, f"deletion status codes {codes}: 52 / 61 never occur on the KELP path (v1.12)"
