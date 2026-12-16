"""Shared helpers of the output suite (G3.2a, G3.2b) -- test-engineer, P3-T4b. Not a test module.

RULE OF THIS MODULE: nothing here asserts or fails. A failure raised from a helper is classified "other" by
tests/contract/conftest.py (MERGE_SPEC v1.37 E5), so helpers return data (a missing column is None, a failed subprocess is
(rc, log)) and the test files assert. Fixtures are READ from ~/data/golden (p0, p2, p3); nothing is regenerated.
KELP values come from fixtures only; nothing here imports kelp or oracle/.
"""
from __future__ import annotations

import contextlib
import functools
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

import p0lib
import p2lib
from p0lib import DERIVED, GOLDEN_ROOT, REPO

GP3 = GOLDEN_ROOT / "p3"
FM_DIR = GP3 / "kelp_multistep"
FA_DIR = GP3 / "analytic_sphere"
FO_DIR = GP3 / "parcels_schema"
SHORT_DIR = GOLDEN_ROOT / "p0" / "parcels" / "short_1k_1d"
SHORT_REF = SHORT_DIR / "parcels_traj.parquet"
SHORT_RELEASE = SHORT_DIR / "release_set.txt"
FO_REF = FO_DIR / "parcels_traj.parquet"

SCRIPTS = Path(__file__).resolve().parent / "scripts"
G23_COPY = REPO / "tests" / "contract" / "kelpstep" / "scripts" / "golden_parcels_kelp.py"
G23_STOCK = REPO / "oracle" / "golden_parcels.py"
FO_STOCK = REPO / "oracle" / "p3_parcels_schema.py"
FO_COPY = SCRIPTS / "p3_parcels_schema_kelp.py"
ORACLE_READ = SCRIPTS / "oracle_read.py"

DT = 1200.0
DAY = 86400.0
OUTPUT_METADATA_KEYS = ("parcels_fork_commit", "kelp_output_version", "kelp_mesh_path", "kelp_mesh_source", "kelp_w_source",
                        "kelp_w_surface", "kelp_w_file", "kelp_on_exhausted", "kelp_dt_s", "kelp_t_run_start_s",
                        "kelp_device")
STOCK_METADATA_KEYS = ("feature_type", "Conventions", "ncei_template_version", "parcels_version", "parcels_grid_mesh",
                       "parcels_kernels")
STATUS_ATTRS = {"long_name": "KELP particle status", "flag_values": "1 2 3 4",
                "flag_meanings": "alive beached outside not_released"}
REASON_ATTRS = {"long_name": "KELP particle failure reason", "flag_values": "0 1 2 3 4",
                "flag_meanings": "none interpolation_failed out_of_bounds surface_hit bottom_hit"}
EXTRA_COLUMNS = ("kelp_status", "failure_reason")
PAIRS = {(1, 0), (2, 0), (3, 1), (3, 2), (4, 0)}          # v1.12: the five pairs the KELP path writes (BEACHED never)
PAIRS_V112 = {(1, 0), (3, 1), (3, 2), (4, 0)}


# ------------------------------------------------------------------------------------------------- subprocesses
def env_without_kelp_vars() -> dict:
    env = dict(os.environ)
    env.pop("PARCELS_KELP_CONFIG", None)
    env.pop("PARCELS_KELP_MESH", None)
    return env


def run_cmd(cmd, env=None, timeout=3000, cwd=REPO) -> dict:
    p = subprocess.run([str(c) for c in cmd], cwd=cwd, env=env if env is not None else env_without_kelp_vars(),
                       capture_output=True, text=True, timeout=timeout)
    return {"rc": p.returncode, "log": p.stdout + "\n" + p.stderr}


def run_fork_python(args, env=None, timeout=3000) -> dict:
    return run_cmd([REPO / "orchestra" / "bin" / "run", "python", *args], env=env, timeout=timeout)


def run_oracle_python(args, timeout=1800) -> dict:
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    return run_cmd([REPO / "orchestra" / "bin" / "run-oracle", "python", "-I", *args], env=env, timeout=timeout)


def run_g23_script(script: Path, out_dir: Path, release: Path = SHORT_RELEASE, days: int = 1) -> dict:
    """A script with the G2.3 command line (oracle/golden_parcels.py or its one-token copy) in the fork env, config variables
    removed; writes parcels_traj.parquet and parcels_deletions.csv into out_dir."""
    r = run_fork_python([script, "--days", days, "--out-dir", out_dir, "--release", release])
    r["out"] = Path(out_dir) / "parcels_traj.parquet"
    return r


_FAKE_COMMON = '''"""Scratch stand-in for oracle/p3_common.py: the F-O script writes under P3 (here: the scratch directory) and calls
provenance (no-op here). Everything the script reads comes from the real derived / golden trees."""
D = {derived!r}
G = {golden!r}
P3 = {p3!r}
PARCELS_COMMIT = "6befcc7005014dd9e97f438137d4ef71a8b4770a"
LOCK = RUN_ORACLE = REPO = ""
def sha(p): return ""
def file_entry(p): return {{}}
def provenance(*a, **k): return None
'''

_DRIVER = '''import sys
src = open(sys.argv[1]).read()
cut = src.index("pf = pq.ParquetFile(outp)")          # the stock script's own self-check / provenance part follows here
ns = {{"__name__": "__main__", "__file__": sys.argv[1]}}
exec(compile(src[:cut], sys.argv[1], "exec"), ns)
print("DRIVER_OK")
'''


def run_fo_script(script: Path, scratch: Path) -> dict:
    """oracle/p3_parcels_schema.py or its one-token copy, executed byte for byte up to the end of the run (the part before
    `pf = pq.ParquetFile(outp)`; the stock self-check below it asserts the stock schema and would fail on the KELP-path
    extras), with a scratch stand-in for p3_common so nothing under ~/data/golden is written. Output:
    scratch/parcels_schema/parcels_traj.parquet."""
    scratch = Path(scratch)
    scratch.mkdir(parents=True, exist_ok=True)
    (scratch / "p3_common.py").write_text(_FAKE_COMMON.format(derived=str(DERIVED), golden=str(GOLDEN_ROOT), p3=str(scratch)))
    (scratch / "driver.py").write_text(_DRIVER.format())
    copy = scratch / script.name
    copy.write_bytes(Path(script).read_bytes())
    r = run_fork_python([scratch / "driver.py", copy])
    r["out"] = scratch / "parcels_schema" / "parcels_traj.parquet"
    return r


# ------------------------------------------------------------------------------------------------- parquet reading
def read_pq(path):
    """(pyarrow.parquet.ParquetFile, schema, {column: np.ndarray}) of a file; (None, None, {}) if it does not exist."""
    import pyarrow.parquet as pq
    if not Path(path).exists():
        return None, None, {}
    pf = pq.ParquetFile(str(path))
    tab = pf.read()
    return pf, pf.schema_arrow, {n: tab.column(n).to_numpy() for n in tab.column_names}


def row_groups(path):
    """[{column: np.ndarray}] one dict per row group (write order); [] if the file does not exist."""
    import pyarrow.parquet as pq
    if not Path(path).exists():
        return []
    pf = pq.ParquetFile(str(path))
    return [{n: t.column(n).to_numpy() for n in t.column_names} for t in (pf.read_row_group(g) for g in range(pf.num_row_groups))]


def schema_meta(schema) -> dict:
    return {k.decode(): v.decode() for k, v in (schema.metadata or {}).items()}


def field_meta(schema, name):
    """Field metadata as {str: str}; None if the field does not exist."""
    if name not in schema.names:
        return None
    f = schema.field(name)
    return {k.decode(): v.decode() for k, v in (f.metadata or {}).items()}


def fields_of(schema):
    return [(f.name, str(f.type)) for f in schema]


def bits32(a):
    return np.ascontiguousarray(a, dtype=np.float32).view(np.uint32)


def bits64(a):
    return np.ascontiguousarray(a, dtype=np.float64).view(np.uint64)


def col_hash(a) -> str:
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


# ------------------------------------------------------------------------------------------------- runs on the KELP path
def pset_of(lon, lat, z, t=None, pclass=None, fieldset=None, particle_ids=None):
    """ParticleSet from float64 arrays (the default float32 Particle unless pclass is given); t: seconds from the fieldset
    origin as float or None (all start at the run start)."""
    import parcels
    kw = {}
    if t is not None:
        kw["t"] = np.asarray(t, dtype=np.float64).astype("timedelta64[s]")
    if pclass is not None:
        kw["pclass"] = pclass
    if particle_ids is not None:
        kw["particle_ids"] = np.asarray(particle_ids)
    return parcels.ParticleSet(fieldset=fieldset if fieldset is not None else p2lib.shared_fieldset(),
                               x=np.asarray(lon, np.float64), y=np.asarray(lat, np.float64), z=np.asarray(z, np.float64), **kw)


def execute(pset, kernels, runtime, out=None, outputdt=None, dt=DT, config=None, mode="w"):
    """pset.execute with a KELP-path env (the config named by `config`; the default helper `default_cfg` or, in PX5 / KX tests, p2lib.parity_config), an optional ParticleFile at `out`."""
    import parcels
    pfile = None
    if out is not None:
        pfile = parcels.ParticleFile(str(out), outputdt=float(outputdt if outputdt is not None else abs(dt)), mode=mode)
    with p2lib.kelp_env(config=config):
        pset.execute(kernels, dt=dt, runtime=float(runtime), output_file=pfile, verbose_progress=False)
    return pfile


def default_cfg(tmp) -> Path:
    """The default run config (continuity + fixw, written explicitly; WD1, WD5) of every output test outside PX5 / KX (the PX5 and KX tests call
    p2lib.parity_config themselves)."""
    return p2lib.default_config(Path(tmp))


def user_kernel(fn, name="UserKernel"):
    fn.__name__ = name
    return fn


def release_xyz(n, start=0):
    """Rows start .. start + n - 1 of the G2.1 release set (main set, 300 m): lon, lat, z float64."""
    rel = p2lib.release_set()[start:start + n]
    return rel[:, 0].copy(), rel[:, 1].copy(), rel[:, 2].copy()


def edge_case(row: str, which: int = 0):
    """(lon, lat, z, case index) of the `which`-th F-E case of a row (index 0 start values); None if absent."""
    ec = p2lib.edge_cases()
    idx = [c for c in range(len(ec["row"])) if str(ec["row"][c]) == row]
    if len(idx) <= which:
        return None
    c = idx[which]
    return float(ec["lon"][c, 0]), float(ec["lat"][c, 0]), float(ec["z"][c, 0]), c


# ------------------------------------------------------------------------------------------------- status counts (SC1)
def pairs_at(rows: dict, ids, t_release, times):
    """SC1 on a file's rows. rows: {column: array} (t, particle_id, kelp_status, failure_reason), ids (P,) int64 in the order
    of t_release (P,), times (T,). Returns status (P, T) int16, reason (P, T) int16: the row's pair; (4, 0) where the particle
    has no row and T < t_release; (-1, -1) where a row is missing for a released particle (a failure)."""
    ids = np.asarray(ids)
    P, T = len(ids), len(times)
    st = np.full((P, T), -1, np.int16)
    fr = np.full((P, T), -1, np.int16)
    tcol = rows["t"]
    pid = rows["particle_id"]
    slot_of = {int(p): k for k, p in enumerate(ids)}
    tix = {float(t): k for k, t in enumerate(times)}
    for tt, pp, s, r in zip(tcol.tolist(), pid.tolist(), rows["kelp_status"].tolist(), rows["failure_reason"].tolist()):
        k, p = tix.get(float(tt)), slot_of.get(int(pp))
        if k is None or p is None:
            continue
        st[p, k], fr[p, k] = s, r
    tr = np.asarray(t_release, np.float64)
    for k, t in enumerate(times):
        pre = (st[:, k] == -1) & (t < tr)
        st[pre, k], fr[pre, k] = 4, 0
    return st, fr


def counts_of(st, fr):
    """(T, 5, 5) int64 count[T, status, reason] of the pairs (values outside 0..4, e.g. the missing marker, are not counted)."""
    P, T = st.shape
    out = np.zeros((T, 5, 5), np.int64)
    ok = (st >= 0) & (st <= 4) & (fr >= 0) & (fr <= 4)
    for k in range(T):
        np.add.at(out[k], (st[ok[:, k], k], fr[ok[:, k], k]), 1)
    return out


def separation(lon_a, lat_a, z_a, lon_b, lat_b, z_b):
    """p2lib.separation (P2 definition of h and v), float64."""
    return p2lib.separation(np.asarray(lon_a, np.float64), np.asarray(lat_a, np.float64), np.asarray(z_a, np.float64),
                            np.asarray(lon_b, np.float64), np.asarray(lat_b, np.float64), np.asarray(z_b, np.float64))


def stats_all(a) -> dict:
    """median, p95, max over ALL values, nothing dropped (SC6 (2); p0lib.stats drops non-finite values and is not used)."""
    a = np.asarray(a, np.float64)
    if a.size == 0:
        return {"median": None, "p95": None, "max": None, "n": 0}
    return {"median": float(np.median(a)), "p95": float(np.percentile(a, 95)), "max": float(a.max()), "n": int(a.size)}


def tmp_dir():
    return tempfile.TemporaryDirectory()


@contextlib.contextmanager
def scratch():
    with tempfile.TemporaryDirectory() as d:
        yield Path(d)


@functools.cache
def fm_release():
    """F-M release set: lon, lat, z, t_release, day, group (P = 2000), in particle_id order."""
    with np.load(FM_DIR / "release_set.npz", allow_pickle=False) as z:
        return {k: z[k] for k in z.files}


@functools.cache
def fm_codes():
    with np.load(FM_DIR / "codes.npz", allow_pickle=False) as z:
        d = {k: z[k] for k in z.files}
    d["info"] = json.loads(str(d["info"]))
    return d


def missing(*paths):
    """The paths that do not exist (for skip decisions; never fails)."""
    return [str(p) for p in paths if not Path(p).exists()]


def sha256_of(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def git_out(args, cwd):
    p = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True)
    return p.returncode, p.stdout.strip()


def python_path_note():
    return sys.executable


def sc1_problems(st, fr):
    """SC1 failures of a pair table (P, T): [(p, k, 'missing' | 'pair (s, r)')] for a missing row of a released, undeleted
    particle (the (-1, -1) marker of pairs_at) and for any pair outside the five of v1.12."""
    bad = []
    for p, k in zip(*np.nonzero((st == -1) | (fr == -1))):
        bad.append((int(p), int(k), "missing"))
    for p, k in zip(*np.nonzero((st != -1) & (fr != -1))):
        if (int(st[p, k]), int(fr[p, k])) not in PAIRS:
            bad.append((int(p), int(k), f"pair ({int(st[p, k])}, {int(fr[p, k])})"))
    return bad


def read_kelp_traj(path):
    """KELP's output file as {time (T,), lon, lat, z (P, T)} with the trajectory axis sorted; None if it cannot be read
    (this helper never raises)."""
    try:
        with p0lib.nc(path) as d:
            order = np.argsort(np.asarray(d["trajectory"][...]))
            out = {"time": np.asarray(d["time"][...], np.float64)}
            for v in ("lon", "lat", "z"):
                out[v] = np.asarray(d[v][...], np.float64)[order]
        return out
    except Exception:                                   # noqa: BLE001
        return None
