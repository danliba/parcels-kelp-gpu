"""Shared helpers of the Phase 2 contract suites (kelpstep; scratch-forcing writers for the P2a conversion tests).
Owner: test-engineer (P2-T3).

Fixtures are READ from ~/data/golden/p2 and ~/data/golden/p0 (override: ORCHESTRA_GOLDEN, the same variable as p0lib and
verify_manifests); tests never regenerate them. KELP values come from the fixtures only: nothing here imports kelp.
A missing fixture or derived file is a FAILURE here (`need`), never a skip (MERGE_SPEC v1.27 binding rules).
The fork's interfaces are imported lazily inside the functions (the test modules import them with a plain `import`,
never importorskip, so a binding ImportError is a collection error = FAIL).
"""
from __future__ import annotations

import contextlib
import csv
import functools
import json
import logging
import os
import shutil
from pathlib import Path

import numpy as np
import pytest

import p0lib
import p1lib
from p0lib import GOLDEN_ROOT, REPO

GOLDEN_P2 = GOLDEN_ROOT / "p2"
STEP_DIR = GOLDEN_P2 / "kelp_step"
EDGE_FILE = GOLDEN_P2 / "kelp_edge" / "cases.npz"
BRACKET_FILE = GOLDEN_P2 / "kelp_bracket" / "bracket.npz"
P0_KELP = GOLDEN_ROOT / "p0" / "kelp"
P0_RUN = P0_KELP / "w10_10k"
RELEASE_TXT = P0_RUN / "release_set.txt"
RELEASE_CSV = P0_RUN / "release_set.csv"
GOLDEN_TRAJ = P0_RUN / "kelp_traj.nc"
PERU_MESH = p1lib.PERU_MESH
W10 = p1lib.W10
MAIN_MANIFEST = Path(os.environ.get("ORCHESTRA_MAIN", REPO)) / "tests" / "golden" / "MANIFEST.sha256"

DT = 1200.0                              # s, every Phase 2 run and fixture (D-018)
ABS_STEP = 1.0e-6                        # m, tolerances P2.G2.1 per_step abs (also status_mapping, soa (5), execute part)
HOURS = tuple(range(0, 241, 24))         # the 11 F-P starting states
W10_TIMES = np.arange(11) * 86400.0      # record times, s from record 0
SEGMENT_S = 14400.0                      # trajectory segment (4 h)
N_PART = 10000
SUBSETS = ("main", "edge_surface", "edge_bottom")
# WD5 (v1.81): the helpers write the W pair explicitly. PARITY is the parity mapping (continuity + residual + `parity = true`; WD2): only the
# tests of PX5 and the KX tests (TF20, TF32) use it, through parity_config / record_velocity or an explicit override of a default helper.
# DEFAULT is the pair every other run writes (continuity + fixw, WD1); a later change of the documented default cannot move a gated run.
PARITY = {"w_source": "continuity", "w_surface": "residual", "parity": True}
DEFAULT = {"w_source": "continuity", "w_surface": "fixw"}


def need(*paths, what="fixture / derived data"):
    """FAIL (never skip) when a file the test needs is missing."""
    missing = [str(p) for p in paths if not Path(p).exists()]
    if missing:
        pytest.fail(f"{what} missing: {missing[0]}" + (f" (+{len(missing) - 1} more)" if len(missing) > 1 else ""),
                    pytrace=False)


# ------------------------------------------------------------------------------------------------- fixture loaders
def need_p1():
    """FAIL unless the derived mesh, the W10 forcing and the P1 KELP-reader fixture exist (inputs of the P2a tests)."""
    need(p1lib.PERU_MESH, *p1lib.W10.values(), p1lib.KELP_DIR / "static.npz",
         *[p1lib.KELP_DIR / f"rec{r:03d}.npz" for r in p1lib.RECORDS], what="derived data / P1 fixture")


def _npz(path, what):
    need(path, what=what)
    with np.load(path, allow_pickle=False) as z:
        d = {k: z[k] for k in z.files}
    if "info" in d:
        d["info"] = json.loads(str(d["info"]))
    return d


@functools.cache
def step_static() -> dict:
    """F-S: ~/data/golden/p2/kelp_step/static.npz (MERGE_SPEC v1.28)."""
    return _npz(STEP_DIR / "static.npz", "p2 F-S fixture")


@functools.cache
def start_state(hour: int) -> dict:
    """F-P: ~/data/golden/p2/kelp_step/start_hHHH.npz."""
    return _npz(STEP_DIR / f"start_h{hour:03d}.npz", "p2 F-P fixture")


@functools.cache
def bracket_fixture() -> dict:
    """F-B: ~/data/golden/p2/kelp_bracket/bracket.npz."""
    return _npz(BRACKET_FILE, "p2 F-B fixture")


@functools.cache
def edge_cases() -> dict:
    """F-E: ~/data/golden/p2/kelp_edge/cases.npz (MERGE_SPEC v1.28). Missing file = FAIL (need())."""
    return _npz(EDGE_FILE, "p2 F-E fixture (kelp_edge/cases.npz)")


@functools.cache
def release_set() -> np.ndarray:
    """The G2.1 release set (lon, lat, z), (10000, 3) float64 in file order = particle_id (v1.14 I3)."""
    need(RELEASE_TXT, what="p0 KELP golden release set")
    return np.loadtxt(RELEASE_TXT, comments="#")


@functools.cache
def release_sets_by_id() -> list[str]:
    """The `set` column of release_set.csv (main / edge_surface / edge_bottom) in id order."""
    need(RELEASE_CSV, what="p0 KELP golden release_set.csv")
    with open(RELEASE_CSV, newline="") as f:
        rows = list(csv.DictReader(f))
    assert [int(r["id"]) for r in rows] == list(range(len(rows))), "release_set.csv ids are not 0..N-1 in order"
    return [r["set"] for r in rows]


def subset_masks() -> dict:
    s = np.array(release_sets_by_id())
    return {name: s == name for name in SUBSETS}


@functools.cache
def kelp_constants() -> dict:
    """METERS_PER_DEG_LAT and DEG2RAD as KELP defines them, from the P1 KELP-reader fixture info (MERGE_SPEC v1.4 K3)."""
    info = p1lib.static()["info"]
    return {"M": float(info["METERS_PER_DEG_LAT"]), "D2R": float(info["DEG2RAD"])}


def separation(lon_a, lat_a, z_a, lon_b, lat_b, z_b):
    """tolerances P2 header: h = hypot(dx, dy) m with dx = (lon_a - lon_b) * M * cos(lat_b * D2R), dy = (lat_a - lat_b) * M;
    v = |z_a - z_b| m (a = fork, b = reference), float64."""
    c = kelp_constants()
    dx = (np.asarray(lon_a, np.float64) - lon_b) * c["M"] * np.cos(np.asarray(lat_b, np.float64) * c["D2R"])
    dy = (np.asarray(lat_a, np.float64) - lat_b) * c["M"]
    return np.hypot(dx, dy), np.abs(np.asarray(z_a, np.float64) - z_b)


def bits(a) -> np.ndarray:
    """int64 view of float64 values (bit identity)."""
    return np.ascontiguousarray(a, dtype=np.float64).view(np.int64)


def same_float(a, b) -> bool:
    """Equal under the comparison rule: == (signed zeros equal), NaN never equal."""
    return bool(np.all(np.asarray(a, np.float64) == np.asarray(b, np.float64)))


# ------------------------------------------------------------------------------------------------- Phase 1 composition
@functools.cache
def get_mesh():
    """parcels.kelp.interfaces.convert_mesh of the derived Peru mesh (cached; a plain function, not a fixture)."""
    need(PERU_MESH, what="derived mesh")
    from parcels.kelp import interfaces as ki
    return ki.convert_mesh(PERU_MESH)


@functools.cache
def step_mesh():
    need(PERU_MESH, what="derived mesh")
    import parcels.gpu.step.interfaces as si
    return si.build_step_mesh(get_mesh())


@functools.cache
def seam_dh():
    """(d, H) = interface_depth, column_depth of the converted mesh (v1.5 W6)."""
    from parcels.gpu import interfaces as gi
    m = get_mesh()
    return gi.interface_depth(m.zw, m.nlev, m.e3b), gi.column_depth(m.zw, m.nlev, m.e3b)


def _build_record_velocity(record: int, surface: str):
    """RecordVelocity of one W10 record from the Phase 1 functions, with w_at_seam(CONTINUITY, <surface>); `surface` is the WSurface member name."""
    need(*W10.values(), what="derived W10 forcing")
    import parcels.gpu.step.interfaces as si
    from parcels.gpu import interfaces as gi
    from parcels.kelp import interfaces as ki
    m = get_mesh()
    u, v = ki.face_velocities(W10["U"], W10["V"], record, m)
    fu, fv = ki.face_fluxes(u, v, m)
    wc = gi.w_from_continuity(fu, fv, m.area, m.nlev)
    d, H = seam_dh()
    w = gi.w_at_seam(wc, None, gi.WSource.CONTINUITY, getattr(gi.WSurface, surface), d, H, m.nlev)
    return si.RecordVelocity(record, u, v, w)


@functools.lru_cache(maxsize=3)
def record_velocity(record: int):
    """The PARITY step input (WD5, PX2): RecordVelocity of one W10 record built from the Phase 1 functions in the test (tolerances P2.G2.1
    per_step note): face_velocities, face_fluxes, w_from_continuity, w_at_seam(CONTINUITY, RESIDUAL). Only the tests of PX5 call it."""
    return _build_record_velocity(record, "RESIDUAL")


@functools.lru_cache(maxsize=3)
def record_velocity_fixw(record: int):
    """The default step input (WD1, WD5): as record_velocity with w_at_seam(CONTINUITY, FIXW), for the function-level tests outside PX5."""
    return _build_record_velocity(record, "FIXW")


def blend_velocity(a, b, alpha: float):
    """KELP's step velocity between snapshots (MERGE_SPEC v1.16 "Payload indices and the step velocity", KELP _blend):
    record a itself if |alpha| < 1e-12, record b itself if |alpha - 1| < 1e-12, else beta = 1.0 - alpha and
    beta * a + alpha * b per element of u, v, w (two multiplications and one addition, no contraction); returned as a
    RecordVelocity with record = a.record (= idx_a, KELP's file_idx)."""
    import parcels.gpu.step.interfaces as si
    if abs(alpha) < 1e-12:
        return a
    if abs(alpha - 1.0) < 1e-12:
        return b
    beta = 1.0 - alpha
    return si.RecordVelocity(a.record, beta * a.u + alpha * b.u, beta * a.v + alpha * b.v, beta * a.w + alpha * b.w)


def step_args(state_lon, state_lat, state_z, status, reason, elem=None):
    """Fresh copies of the SoA arrays in the dtypes kelp_rk4_step requires (float64, int8, int8, int32)."""
    lon = np.array(state_lon, dtype=np.float64)
    lat = np.array(state_lat, dtype=np.float64)
    z = np.array(state_z, dtype=np.float64)
    st = np.array(status, dtype=np.int8)
    fr = np.array(reason, dtype=np.int8)
    el = np.full(lon.shape, -1, np.int32) if elem is None else np.array(elem, dtype=np.int32)
    return lon, lat, z, st, fr, el


# ------------------------------------------------------------------------------------------------- run path helpers
@contextlib.contextmanager
def kelp_env(config: str | os.PathLike | None = None, mesh: str | None = None):
    """Set PARCELS_KELP_CONFIG / PARCELS_KELP_MESH for the block and restore them after. Both are removed first, so
    `config=None, mesh=None` is the unset case (v1.25 C1 (i)); the value "" is set-but-empty (pass the empty string)."""
    keys = {"PARCELS_KELP_CONFIG": None if config is None else str(config), "PARCELS_KELP_MESH": mesh}
    saved = {k: os.environ.get(k) for k in keys}
    try:
        for k, v in keys.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        yield
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def write_config(path: Path, mesh_path=PERU_MESH, **keys) -> Path:
    """A run-config TOML file (v1.25 C1 (ii)): mesh_path (omit with mesh_path=None) and the given keys (strings quoted, bools as TOML booleans)."""
    lines = []
    if mesh_path is not None:
        lines.append(f'mesh_path = "{mesh_path}"')
    lines += [f"{k} = {str(v).lower()}" if isinstance(v, bool) else f'{k} = "{v}"' for k, v in keys.items()]
    Path(path).write_text("\n".join(lines) + "\n")
    return Path(path)


def parity_config(tmp_path: Path) -> Path:
    """The PARITY config (WD5): mesh_path + w_source continuity + w_surface residual + parity = true (WD2). PX5 and KX tests only."""
    return write_config(Path(tmp_path) / "kelp_parity.toml", **PARITY)


def default_config(tmp_path: Path, **keys) -> Path:
    """The default config (WD1, WD5): mesh_path + w_source continuity + w_surface fixw, written explicitly; `keys` override or add keys
    (e.g. on_exhausted = "cycle")."""
    return write_config(Path(tmp_path) / "kelp_default.toml", **{**DEFAULT, **keys})


def make_fieldset(fillna: bool = True, decode: bool = True):
    """The fieldset oracle/golden_parcels.py builds (nemo_to_sgrid of the W10 crop with glamf / gphif coords, U / V / W with
    fillna(0.0), FieldSet.from_sgrid_conventions); fresh each call (about 6 s, 1 GB). Never imports oracle/."""
    need(PERU_MESH, *W10.values(), what="derived mesh / W10 forcing")
    import parcels
    import xarray as xr

    def load(kind, var):
        da = xr.open_dataset(W10[kind], decode_cf=decode, mask_and_scale=decode)[var]
        return da.fillna(0.0) if fillna else da

    coords = xr.open_dataset(PERU_MESH)[["glamf", "gphif"]]
    ds = parcels.convert.nemo_to_sgrid(
        fields={"U": load("U", "vozocrtx"), "V": load("V", "vomecrty"), "W": load("W", "vovecrtz")}, coords=coords)
    return parcels.FieldSet.from_sgrid_conventions(ds)


@functools.cache
def shared_fieldset():
    """One fieldset for the runs that do not modify it (never mutate it; use make_fieldset for that)."""
    return make_fieldset()


def node_sources(fieldset):
    """[(variable, recorded encoding source)] of the node lon / lat of every grid of the fieldset."""
    return [(n, g._ds[n].encoding.get("source")) for g in fieldset.gridset for n in ("lon", "lat")]


@contextlib.contextmanager
def node_source(fieldset, value):
    """Set (str) or delete (None) encoding["source"] of the node lon / lat of every grid for the block, then restore."""
    saved = []
    try:
        for g in fieldset.gridset:
            for n in ("lon", "lat"):
                enc = g._ds[n].encoding
                saved.append((enc, enc.get("source", KeyError)))
                if value is None:
                    enc.pop("source", None)
                else:
                    enc["source"] = value
        yield
    finally:
        for enc, old in saved:
            if old is KeyError:
                enc.pop("source", None)
            else:
                enc["source"] = old


def make_pset(fieldset, lon, lat, z):
    """ParticleSet with the default (float32) Particle class from float64 release arrays, as the stock script does."""
    import parcels
    return parcels.ParticleSet(fieldset=fieldset, x=np.asarray(lon, np.float64), y=np.asarray(lat, np.float64),
                               z=np.asarray(z, np.float64))


def execute(pset, kernels, steps: int):
    """pset.execute on the KELP path for `steps` steps of 1200 s (continues an earlier call)."""
    pset.execute(kernels, dt=DT, runtime=float(steps) * DT, verbose_progress=False)


SOA_FIELDS = ("particle_id", "lon", "lat", "z", "t_release", "kelp_status", "failure_reason", "slot_state", "elem", "state")


def snap(soa) -> dict:
    """Copies of the SoA arrays (by name; never positional, v1.31 TR2)."""
    return {f: np.array(getattr(soa, f)) for f in SOA_FIELDS}


class _ListHandler(logging.Handler):
    def __init__(self):
        super().__init__(level=logging.DEBUG)
        self.lines: list[str] = []

    def emit(self, record):
        self.lines.append(record.getMessage())


@contextlib.contextmanager
def capture_logs():
    """Collect the messages of every logger that propagates to the root (the `parcels` logger does) -> list of str."""
    h = _ListHandler()
    root = logging.getLogger()
    root.addHandler(h)
    try:
        yield h.lines
    finally:
        root.removeHandler(h)


# ------------------------------------------------------------------------------------------------- scratch forcing writers
@pytest.fixture
def scratch_dir(tmp_path):
    """A scratch directory for planted copies; removed after the test (the copies are 30-60 MB each)."""
    yield tmp_path
    shutil.rmtree(tmp_path, ignore_errors=True)


def scratch_copy(src, dst, record: int = 0, edits: dict | None = None):
    """Scratch copy of the NetCDF file `src` at `dst` holding ONLY `record` of time_counter (every other variable whole,
    attributes copied, masking and scaling off, as p1lib.copy_forcing_records), with per-variable edits:
        edits = {var: {"dtype": np.int16 | None, "attrs": {name: value}, "drop_fill": bool,
                       "data": callable(sliced array) -> array | None}}
    `dtype` re-types the variable (the data are cast from the callable's result, or zeros if "data" is None and the dtype
    is an integer type). The golden and the derived data are never written."""
    import netCDF4
    edits = edits or {}
    with netCDF4.Dataset(str(src)) as s, netCDF4.Dataset(str(dst), "w", format="NETCDF4") as d:
        s.set_auto_maskandscale(False)
        d.set_auto_maskandscale(False)
        for a in s.ncattrs():
            d.setncattr(a, s.getncattr(a))
        for name, dim in s.dimensions.items():
            d.createDimension(name, 1 if name == "time_counter" else len(dim))
        for name, v in s.variables.items():
            e = edits.get(name, {})
            dtype = np.dtype(e.get("dtype") or v.dtype)
            fv = v.getncattr("_FillValue") if "_FillValue" in v.ncattrs() else None
            if e.get("drop_fill") or dtype != v.dtype:
                fv = None
            o = d.createVariable(name, dtype, v.dimensions, fill_value=fv)
            for a in v.ncattrs():
                if a != "_FillValue":
                    o.setncattr(a, v.getncattr(a))
            for a, val in e.get("attrs", {}).items():
                o.setncattr(a, val)
            if v.dimensions and v.dimensions[0] == "time_counter":
                data = np.asarray(v[[record]])
            else:
                data = np.asarray(v[...])
            if "data" in e and e["data"] is not None:
                data = e["data"](data)
            elif dtype != v.dtype:
                data = np.zeros(data.shape, dtype)
            o[...] = np.asarray(data).astype(dtype, copy=False)


def sgrid_from_scratch(u_path, v_path, mesh_path=PERU_MESH, decode: bool = True):
    """nemo_to_sgrid (stock Parcels) dataset of a scratch U / V file pair (record 0 only), the variables opened with the
    given decoding (decode=True: xarray default, packing attributes move to .encoding; False: mask_and_scale=False,
    attributes stay in .attrs). Coordinates as p1lib.sgrid_dataset_from_arrays (glamf, gphif, depthw = gdepw_1d)."""
    import parcels.convert as convert
    import xarray as xr
    m = xr.open_dataset(mesh_path)
    coords = xr.Dataset({"glamf": m.glamf, "gphif": m.gphif}, coords={"depthw": ("depthw", m.gdepw_1d.values)})
    uda = xr.open_dataset(u_path, decode_times=False, decode_cf=decode, mask_and_scale=decode)["vozocrtx"]
    vda = xr.open_dataset(v_path, decode_times=False, decode_cf=decode, mask_and_scale=decode)["vomecrty"]
    tc = np.asarray(["2013-10-01T12:00:00"], dtype="datetime64[ns]")
    uda = uda.assign_coords(time_counter=("time_counter", tc))
    vda = vda.assign_coords(time_counter=("time_counter", tc))
    return convert.nemo_to_sgrid(fields=dict(U=uda, V=vda), coords=coords)
