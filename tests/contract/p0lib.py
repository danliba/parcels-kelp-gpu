"""Shared helpers for tests/contract/** (test-engineer). Harness helpers first, Phase 0 data helpers below."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

REPO = Path(os.environ.get("ORCHESTRA_WORKTREE", Path(__file__).resolve().parents[2]))


def run(cmd, cwd, env=None, timeout=300, check=False):
    p = subprocess.run([str(c) for c in cmd], cwd=str(cwd), env=env, capture_output=True, text=True, timeout=timeout)
    if check and p.returncode != 0:
        raise AssertionError(f"{cmd} failed rc={p.returncode}\nSTDOUT:\n{p.stdout}\nSTDERR:\n{p.stderr}")
    return p


def clone_env(scratch: Path, **extra) -> dict:
    """Environment for running things inside a scratch clone through ITS orchestra/bin/run: the shared pixi env of
    the running interpreter, scratch results and lock directories, no inherited PYTHONPATH/results file."""
    env = dict(os.environ)
    for k in ("PYTHONPATH", "ORCHESTRA_RESULTS_FILE", "ORCHESTRA_P0_DATASET", "ORCHESTRA_WORKTREE", "ORCHESTRA_MAIN",
              "NUMBA_CACHE_DIR"):
        env.pop(k, None)
    env["ORCHESTRA_PIXI_ENV"] = str(Path(sys.executable).parent.parent)
    # the pytest plugin imports the fork at session start (8 s on this machine); probes do not need that
    env["ORCHESTRA_FORK_PACKAGE"] = "p0_no_such_fork_package"
    env["ORCHESTRA_RESULTS"] = str(scratch / "results")
    env["ORCHESTRA_LOCKDIR"] = str(scratch / "locks")
    env.update({k: str(v) for k, v in extra.items()})
    return env


def write_probe(clone: Path, name: str, body: str) -> None:
    d = clone / "tests" / "contract" / name
    d.mkdir(parents=True, exist_ok=True)
    (d / f"test_{name}.py").write_text(body)


# =====================================================================================================================
# Phase 0 data helpers: numpy + netCDF4 only. No fork, no kelp, no tools/make_kelp_mesh.py (R-001 common mode).
# Conventions of MERGE_SPEC "Derived mesh for KELP (Phase 0)": global indices are 1-based in files and coordinates,
# 0-based in code; crop-local (jc, ic) <-> global 0-based (ys + jc, xs + ic).
# =====================================================================================================================
import functools  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402

HOME = Path.home()
RAW = Path(os.environ.get("ORCHESTRA_RAW", HOME / "data" / "raw"))
DERIVED = Path(os.environ.get("ORCHESTRA_DERIVED", HOME / "data" / "derived" / "p0"))
GOLDEN_ROOT = Path(os.environ.get("ORCHESTRA_GOLDEN", HOME / "data" / "golden"))     # same variable as verify_manifests
GOLDEN = GOLDEN_ROOT / "p0"
DATASET = os.environ.get("ORCHESTRA_P0_DATASET", "peru") or "peru"
ORACLE_DIR = REPO / "oracle"

RAW_HGR = RAW / "PSY4V3R1_mesh_hgr.nc"
RAW_ZGR = RAW / "PSY4V3R1_mesh_zgr.nc"
RAW_FORCING = {"votemper": RAW / "T_2013-10.nc", "vosaline": RAW / "S_2013-10.nc", "vozocrtx": RAW / "U_2013-10.nc",
               "vomecrty": RAW / "V_2013-10.nc", "vovecrtz": RAW / "W_2013-10.nc"}
GRID_OF = {"votemper": "T", "vosaline": "T", "vozocrtx": "U", "vomecrty": "V", "vovecrtz": "W"}
LAST_FORCING_X0 = 2604          # 0-based global column of the last forcing column (rule 4 applies there)
KRNG = 50
RNG_SEED = 20131001
W10_NREC, M31_NREC, PIECE_NREC = 11, 31, 3
NAME = {"peru": "peru", "piece": "piece"}

MESH_PATHS = {"peru": DERIVED / "mesh" / "PSY4V3R1_peru_mesh_mask.nc",
              "piece": DERIVED / "piece" / "PSY4V3R1_piece_mesh_mask.nc"}


def forcing_paths(kind: str) -> dict:
    """kind: w10 | m31 | piece -> {'T','U','V','W': Path}"""
    if kind == "piece":
        d, stem = DERIVED / "piece", "PSY4V3R1_piece_1d_20131001_20131003"
    elif kind == "w10":
        d, stem = DERIVED / "forcing" / "w10", "PSY4V3R1_peru_1d_20131001_20131011"
    elif kind == "m31":
        d, stem = DERIVED / "forcing" / "m31", "PSY4V3R1_peru_1d_20131001_20131031"
    else:
        raise ValueError(kind)
    return {g: d / f"{stem}_grid_{g}.nc" for g in "TUVW"}


def require(*paths, what="derived data (data-clerk P0-T5)"):
    missing = [str(p) for p in paths if not Path(p).exists()]
    if missing:
        pytest.skip(f"{what} not present yet: {missing[0]}" + (f" (+{len(missing) - 1} more)" if len(missing) > 1 else ""))


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def readme_hashes() -> dict:
    """{filename: sha256} from ~/data/raw/README.md (the table of the raw files)."""
    out = {}
    for line in (RAW / "README.md").read_text().splitlines():
        m = re.match(r"\|\s*(\S+\.(?:nc|ipynb))\s*\|.*\|\s*([0-9a-f]{64})\s*\|\s*$", line)
        if m:
            out[m.group(1)] = m.group(2)
    return out


def hex64_in(obj) -> set:
    return set(re.findall(r"[0-9a-f]{64}", json.dumps(obj)))


def nc(path):
    import netCDF4
    d = netCDF4.Dataset(str(path))
    d.set_auto_maskandscale(False)
    return d


def read_var(path, name, *idx):
    with nc(path) as d:
        v = d[name]
        return np.asarray(v[idx] if idx else v[...])


import numpy as np  # noqa: E402
import pytest  # noqa: E402


# ---------------------------------------------------------------------------------------------- raw global fields
def raw_hgr(var, ys, ye, xs, xe):
    """Raw hgr field on global 0-based inclusive rows ys..ye, columns xs..xe, float as stored."""
    with nc(RAW_HGR) as d:
        return np.asarray(d[var][0, ys:ye + 1, xs:xe + 1])


def raw_zgr(var, ys, ye, xs, xe):
    with nc(RAW_ZGR) as d:
        return np.asarray(d[var][0, ys:ye + 1, xs:xe + 1])


def raw_zgr_1d(var):
    with nc(RAW_ZGR) as d:
        return np.asarray(d[var][0, :])


@functools.cache
def raw_forcing_origin():
    """0-based global (y0, x0) of the raw forcing files' first row/column (1-based coordinates y[0], x[0])."""
    with nc(RAW_FORCING["votemper"]) as d:
        return int(d["y"][0]) - 1, int(d["x"][0]) - 1


# ------------------------------------------------------------------------------------------------- the dataset
class Crop:
    """The derived dataset under test (peru crop or G0.1 piece): mesh arrays (lazy), the crop offsets read from the
    mesh file's own x/y coordinates (1-based global ORCA), the raw reference masks and the rule-4 sets."""

    def __init__(self, name=None):
        self.name = name or DATASET
        if self.name not in MESH_PATHS:
            pytest.fail(f"ORCHESTRA_P0_DATASET must be peru or piece, got {self.name!r}")
        self.mesh_path = MESH_PATHS[self.name]
        require(self.mesh_path)
        with nc(self.mesh_path) as d:
            self.attrs = {k: d.getncattr(k) for k in d.ncattrs()}
            y, x = np.asarray(d["y"][:]), np.asarray(d["x"][:])
        self.ys, self.xs = int(y[0]) - 1, int(x[0]) - 1
        self.ny, self.nx = len(y), len(x)
        self.ye, self.xe = self.ys + self.ny - 1, self.xs + self.nx - 1
        self.y1, self.x1 = y, x
        self.forc_kind = "piece" if self.name == "piece" else "w10"
        self.nrec = PIECE_NREC if self.name == "piece" else W10_NREC
        self.forc = forcing_paths(self.forc_kind)
        self._cache = {}

    # --- derived mesh variables
    def mv(self, name):
        if name not in self._cache:
            with nc(self.mesh_path) as d:
                self._cache[name] = np.asarray(d[name][...])
        return self._cache[name]

    @property
    def mbathy(self):
        return self.mv("mbathy").astype(np.int64)

    # --- independent reference: raw zgr on the crop extended by one row north and one column east
    @property
    def raw_ext(self):
        if "raw_ext" not in self._cache:
            self._cache["raw_ext"] = raw_zgr("mbathy", self.ys, self.ye + 1, self.xs, self.xe + 1).astype(np.int64)
        return self._cache["raw_ext"]

    @property
    def last_col_is_forcing_edge(self):
        return self.xe == LAST_FORCING_X0

    @property
    def R(self):
        """Rule-4 columns recomputed from the RAW zgr (not from the derived file): crop rows whose last-column T cell
        is wet in the raw mbathy, if the crop ends at the last forcing column. -> array of crop-local rows."""
        if not self.last_col_is_forcing_edge:
            return np.zeros(0, dtype=np.int64)
        return np.nonzero(self.raw_ext[:self.ny, self.nx - 1] > 0)[0]

    # --- level counts (wet <=> k < level) of T, U, V, raw and derived; neighbours beyond the crop from the global raw
    @property
    def lev_t_raw(self):
        return self.raw_ext[:self.ny, :self.nx]

    @property
    def lev_t_der(self):
        return self.mbathy

    def _ext_der(self):
        e = self.raw_ext.copy()                   # extension row/column: global raw, rule 4 does not apply there
        e[:self.ny, :self.nx] = self.mbathy
        return e

    def levels(self, which, kind):
        """kind 'raw'|'der'; which 'U'|'V'|'T' -> (ny, nx) integer level counts."""
        e = self.raw_ext if kind == "raw" else self._ext_der()
        if which == "T":
            return e[:self.ny, :self.nx]
        if which == "U":
            return np.minimum(e[:self.ny, :self.nx], e[:self.ny, 1:self.nx + 1])
        return np.minimum(e[:self.ny, :self.nx], e[1:self.ny + 1, :self.nx])

    def E_points(self):
        """{'T','U','V'} -> (k, j, i) integer arrays of the rule-4 sets E_T, E_U, E_V (tolerances.yaml header)."""
        out = {}
        for w in "TUV":
            raw, der = self.levels(w, "raw"), self.levels(w, "der")
            k = np.arange(KRNG)[:, None, None]
            m = (k < raw[None]) & ~(k < der[None])
            out[w] = np.argwhere(m)
        return out

    # --- grid helpers
    def edge_lines(self):
        """ic0 (100W column) and jc0 (0N row) from the derived glamt/gphit (section 3 rules 2-3)."""
        glamt, gphit = self.mv("glamt"), self.mv("gphit")
        ic0 = int(np.nonzero(glamt.min(axis=0) >= -100.0)[0][0])
        jc0 = int(np.nonzero(gphit.max(axis=1) <= 0.0)[0][-1])
        return jc0, ic0

    def coast(self):
        wet = self.mbathy > 0
        land = ~wet
        pad = np.pad(land, 1, constant_values=False)
        near = np.zeros_like(wet)
        for dj in (-1, 0, 1):
            for di in (-1, 0, 1):
                if dj or di:
                    near |= pad[1 + dj:1 + dj + self.ny, 1 + di:1 + di + self.nx]
        return wet & near

    def element(self):
        el = np.zeros((self.ny, self.nx), bool)
        el[1:, 1:] = True
        return el


def recs_for(crop, wanted):
    return [r for r in wanted if r < crop.nrec]


def _grid(ks, js, is_, recs):
    ks, js, is_, recs = map(np.asarray, (ks, js, is_, recs))
    R_, K_ = np.meshgrid(recs, ks, indexing="ij")
    out_rec = np.repeat(R_.ravel(), len(js))
    out_k = np.repeat(K_.ravel(), len(js))
    return out_rec, out_k, np.tile(js, R_.size), np.tile(is_, R_.size)


def sample_points(crop, subsets=("edges", "coast", "partial_bottom", "interior", "rule4"), month=False):
    """The sampled subsets of MERGE_SPEC section 8 / tolerances forcing_kelp 'sample'. -> {subset: (rec, k, j, i)}.
    RNG numpy.random.default_rng(20131001), drawn once per subset in the order edges, coast, partial_bottom, interior,
    rule4 (edges and rule4 draw nothing). month=True uses the forcing_raw_month record sets (M31 records {0, 15, 30})."""
    rng = np.random.default_rng(RNG_SEED)
    mb, ny, nx = crop.mbathy, crop.ny, crop.nx
    nrec = M31_NREC if month else crop.nrec
    last = nrec - 1
    out = {}
    wet2 = mb > 0
    # edges
    jc0, ic0 = crop.edge_lines()
    cells = np.zeros((ny, nx), bool)
    cells[0, :] = cells[:, 0] = True
    for r in (1, ny - 1):
        cells[r, :] = True
    for c in (1, nx - 1):
        cells[:, c] = True
    cells[:, ic0] = True
    cells[jc0, :] = True
    jj, ii = np.nonzero(cells)
    recs = [0, 15, 30] if month else [0, 10]
    out["edges"] = _grid([0, 25, 49], jj, ii, [r for r in recs if r <= last])
    # coast: every coastal wet cell at k=0, records {0, 10}; plus 500 random coastal cells, random wet k, random record
    cj, ci = np.nonzero(crop.coast())
    a = _grid([0], cj, ci, [r for r in ([0, 15, 30] if month else [0, 10]) if r <= last])
    n = min(500, len(cj))
    sel = rng.choice(len(cj), n, replace=False)
    kk = np.floor(rng.random(n) * mb[cj[sel], ci[sel]]).astype(int)
    rr = rng.integers(0, nrec, n)
    out["coast"] = tuple(np.concatenate([a[q], b]) for q, b in zip(range(4), (rr, kk, cj[sel], ci[sel])))
    # partial_bottom
    e1d = crop.mv("e3t_1d")
    e3ps = crop.mv("e3t_ps")
    mm1 = np.maximum(mb - 1, 0)
    pb = wet2 & (e3ps < e1d[mm1] * (1 - 1e-4))
    pj, pi = np.nonzero(pb)
    n = min(2000, len(pj))
    sel = rng.choice(len(pj), n, replace=False) if len(pj) else np.zeros(0, int)
    pj, pi = pj[sel], pi[sel]
    ks_a, js_a, is_a, rs_a = [], [], [], []
    for rec in [0, 5, 10] if not month else [0, 15, 30]:
        if rec > last:
            continue
        for kfun in (lambda m: m - 1, lambda m: m):
            k = kfun(mb[pj, pi])
            ok = k < KRNG
            ks_a.append(k[ok]); js_a.append(pj[ok]); is_a.append(pi[ok]); rs_a.append(np.full(ok.sum(), rec))
    cat = lambda L: np.concatenate(L) if L else np.zeros(0, int)  # noqa: E731
    out["partial_bottom"] = (cat(rs_a), cat(ks_a), cat(js_a), cat(is_a))
    # interior: wet element cells that are not coast and not on an edge line
    inter = wet2 & crop.element() & ~crop.coast() & ~cells
    ij, ii2 = np.nonzero(inter)
    n = min(2000, len(ij))
    sel = rng.choice(len(ij), n, replace=False) if len(ij) else np.zeros(0, int)
    ij, ii2 = ij[sel], ii2[sel]
    ks_a, js_a, is_a, rs_a = [], [], [], []
    for rec in [0, 1, 5, 10] if not month else [0, 15, 30]:
        if rec > last:
            continue
        for k in (np.zeros_like(ij), np.full_like(ij, 10), np.full_like(ij, 25), mb[ij, ii2] - 1):
            ks_a.append(k); js_a.append(ij); is_a.append(ii2); rs_a.append(np.full(len(ij), rec))
    out["interior"] = (cat(rs_a), cat(ks_a), cat(js_a), cat(is_a))
    # rule4: every point of E_T, E_U, E_V (no RNG); one tagged array per kind -> concatenated, kind in out_kinds
    E = crop.E_points()
    pts = [np.concatenate([E[w], np.full((len(E[w]), 1), "TUV".index(w))], axis=1) for w in "TUV"]
    allp = np.concatenate(pts) if pts else np.zeros((0, 4), int)
    recs = [r for r in ([0, 15, 30] if month else [0, 10]) if r <= last]
    rr_, kk_, jj_, ii_, tt_ = [], [], [], [], []
    for rec in recs:
        rr_.append(np.full(len(allp), rec)); kk_.append(allp[:, 0]); jj_.append(allp[:, 1]); ii_.append(allp[:, 2])
        tt_.append(allp[:, 3])
    out["rule4"] = (cat(rr_), cat(kk_), cat(jj_), cat(ii_))
    out["_rule4_kind"] = cat(tt_)
    return {k: v for k, v in out.items() if k in subsets or k == "_rule4_kind"}


def jsonable_sample(samples):
    return {k: ([a.tolist() for a in v] if isinstance(v, tuple) else v.tolist()) for k, v in samples.items()}


def decode_fill(arr, v):
    """What xarray / KELP see: float values equal to the variable's _FillValue become NaN (the raw T and S files store land as
    the NetCDF fill 9.96921e+36, not as NaN); everything else is returned as stored (no scale/offset in these files)."""
    arr = np.asarray(arr)
    if arr.dtype.kind == "f" and "_FillValue" in v.ncattrs():
        fv = arr.dtype.type(v.getncattr("_FillValue"))
        arr = np.where(arr == fv, np.array(np.nan, arr.dtype), arr)
    return arr


def gather(path, var, rec, k, j, i, j0, i0, nrec_chunk=None):
    """Values of `var` in `path` at (rec, k, j, i) with row/column offsets (j0, i0) into the file; reads one record at
    a time (whole record, one block) and picks the points. _FillValue decoded to NaN (decode_fill)."""
    out = np.empty(len(rec), dtype=np.float32)
    with nc(path) as d:
        v = d[var]
        for r in np.unique(rec):
            m = rec == r
            blk = decode_fill(v[int(r), :, :, :], v)
            out[m] = blk[k[m], j[m] + j0, i[m] + i0]
    return out


def tuple_cat(samples, names):
    return tuple(np.concatenate([samples[n][q] for n in names]) for q in range(4))


# ------------------------------------------------------------------------------------------------ comparison helpers
def stats(d):
    d = np.asarray(d, np.float64)
    d = d[np.isfinite(d)]
    if d.size == 0:
        return {"max": 0.0, "median": 0.0, "p95": 0.0, "n": 0}
    return {"max": float(d.max()), "median": float(np.median(d)), "p95": float(np.percentile(d, 95)), "n": int(d.size)}


def exact_diff(a, b):
    """Boolean mask of points where float64(a) != float64(b), NaN == NaN."""
    a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
    return ~((a == b) | (np.isnan(a) & np.isnan(b)))


def assert_exact(a, b, what, record_property, mask=None):
    a, b = np.asarray(a), np.asarray(b)
    assert a.shape == b.shape, f"{what}: shape {a.shape} != {b.shape}"
    bad = exact_diff(a, b)
    if mask is not None:
        bad &= mask
    n = int(mask.sum()) if mask is not None else int(a.size)
    record_property(f"{what}.n_compared", n)
    record_property(f"{what}.n_fail", int(bad.sum()))
    assert not bad.any(), f"{what}: {int(bad.sum())} of {n} points differ, first at {np.argwhere(bad)[:3].tolist()}"


def assert_within(a, b, abs_, rel, what, record_property, mask=None):
    """|a - b| <= abs_ + rel*|b| at every point of mask (float64); reports max/median/p95 of |a - b|."""
    a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
    if mask is None:
        mask = np.ones(a.shape, bool)
    d = np.abs(a - b)[mask]
    tol = (abs_ + rel * np.abs(b))[mask]
    s = stats(d)
    for q, v in s.items():
        record_property(f"{what}.{q}", v)
    nonfinite = int((~np.isfinite(d)).sum())
    record_property(f"{what}.n_nonfinite", nonfinite)
    n_fail = int((d > tol).sum()) + nonfinite
    record_property(f"{what}.n_fail", n_fail)
    assert nonfinite == 0, f"{what}: {nonfinite} non-finite differences"
    assert n_fail == 0, f"{what}: {n_fail} of {d.size} points exceed abs {abs_} + rel {rel}; max |diff| {s['max']:.6g}"
