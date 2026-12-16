"""Helpers of the G5.7 file (test_g57_boundary_parity.py; MERGE_SPEC v1.68 BC4, BC9, BC11, v1.75 GB8, v1.78 "F-B layout"; tolerances.yaml P5.G5.7). Owner: test-engineer
(P5-T4b; narrowed to the fixed layout and to GB8 in P5-T4d, D-176).

RULES (as _streamlib.py): no assert / pytest.fail here; helpers return data or lists of problems. The module imports nothing from bench/ (bench/release_case2.py is a
P5-I1 deliverable that does not exist yet) and computes no CPU reference (v1.58 CR7): the reference is the frozen fixture F-B2, ~/data/golden/p5x/cpu_boundary_fixw/.

F-B'S LAYOUT IS FIXED (v1.78 "F-B layout", D-176 (2)): one flat directory holding exactly release_layout_c_100000.npz (lon, lat, z, release_t float64, id order),
traj.parquet (61 output times), final_state.npz (particle_id, lon, lat, z, kelp_status, failure_reason, state) and PROVENANCE.json (+ optional PROVENANCE.md); the
PROVENANCE keys are code, sampler, release_file, run_config, inputs, files and bc9_counts. A fixture that does not match is a failure of reference_content with a
message naming what was wrong (never a skip once F-B exists, never a silent pass). Particle ids are the draw order of the release file (BC5), 0 .. n - 1.

EVERY BC9 COUNT is computed with the public accessor `kelp_element_lookup` (v1.75 GB8), inside the cached GPU run (`run_gpu`), on the run's own set, before the set is
deleted; the accessor needs a set that has run on the KELP path. GB8's own checks (`run_gb8`) use a small W10 run and no F-B file.
"""
from __future__ import annotations

import gc
import hashlib
import json
import re
import subprocess
from pathlib import Path

import numpy as np

import _gpulib as G
import _streamlib as S
import p2lib
from p0lib import GOLDEN_ROOT, REPO

FB_DIR = GOLDEN_ROOT / "p5x" / "cpu_boundary_fixw"                    # F-B2 (TF13, TF44): continuity + fixw
REL_NAME = "release_layout_c_100000.npz"
ROWS_NAME = "traj.parquet"
STATE_NAME = "final_state.npz"
PROV_NAME = "PROVENANCE.json"
ALLOWED = {REL_NAME, ROWS_NAME, STATE_NAME, PROV_NAME, "PROVENANCE.md"}
N_STARTS = 100_000
DAY = 86400.0
T_END = 10 * DAY                                  # 864,000 s
OUTPUT_DT = 14400.0
TIMES = np.arange(int(T_END / OUTPUT_DT) + 1) * OUTPUT_DT        # 61 output times
SEED = 20131001
W_COAST = 3                                       # BC4 w_c = w_o = 3 cells
GATE_TAG = "gate-P4"
ALIVE, OUTSIDE = 1, 3                             # v1.12 CV5 status codes
HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
STATE_KEYS = ("particle_id", "lon", "lat", "z", "kelp_status", "failure_reason", "state")
RUN_CONFIG = {"dt_s": 1200.0, "output_interval_s": 14400.0, "w_source": "continuity", "w_surface": "fixw", "on_exhausted": "stop", "t_start_s": 0.0,
              "runtime_s": 864000.0}

ABSENT = (f"fixture F-B (CPU build at tag gate-P4, 100,000 layout-(c) starts, 10 days on M31) is absent: {FB_DIR} "
          "(built by P5-O1b after P5-I1 ships bench/release_case2.py; D-163, MERGE_SPEC v1.78 F-B)")


def fb_present() -> bool:
    return (FB_DIR / PROV_NAME).exists()


def fb_files() -> list[Path]:
    return sorted(p for p in FB_DIR.rglob("*") if p.is_file()) if FB_DIR.exists() else []


def sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def tag_commit(tag: str) -> str | None:
    p = subprocess.run(["git", "rev-parse", f"{tag}^{{commit}}"], cwd=str(REPO), capture_output=True, text=True)
    return p.stdout.strip() if p.returncode == 0 else None


def manifest() -> dict:
    p = Path(p2lib.MAIN_MANIFEST)
    out = {}
    if p.exists():
        for ln in p.read_text().splitlines():
            if ln.strip():
                h, rel = ln.split(None, 1)
                out[rel.strip()] = h
    return out


def find_files(directory=None) -> dict:
    """{"release": Path | None, "rows": Path | None, "state": Path | None, "problems": [...]}: the three data files by their fixed names; a missing file, a file
    that is not one of the allowed names (PROVENANCE.md is optional) and a subdirectory are problems."""
    d = Path(directory) if directory is not None else FB_DIR
    files = sorted(p for p in d.rglob("*") if p.is_file()) if d.exists() else []
    out, problems = {}, []
    for kind, name in (("release", REL_NAME), ("rows", ROWS_NAME), ("state", STATE_NAME)):
        p = d / name
        out[kind] = p if p.is_file() else None
        if out[kind] is None:
            problems.append(f"F-B lacks the file {name}")
    if not (d / PROV_NAME).is_file():
        problems.append(f"F-B lacks the file {PROV_NAME}")
    extra = [str(p.relative_to(d)) for p in files if str(p.relative_to(d)) not in ALLOWED]
    if extra:
        problems.append(f"F-B holds files other than {sorted(ALLOWED)}: {extra[:5]}")
    out["problems"] = problems
    return out


def load_release(path) -> dict:
    """lon, lat, z (float64 arrays) of the release file (.npz; keys lon, lat, z, release_t)."""
    d = np.load(Path(path))
    return {"lon": np.asarray(d["lon"], np.float64), "lat": np.asarray(d["lat"], np.float64), "z": np.asarray(d["z"], np.float64)}


def npz_problems(files: dict) -> list[str]:
    """The keys, dtypes and contents of the release file and the state dump as "F-B layout" fixes them."""
    out = []
    if files.get("release") is not None:
        with np.load(files["release"]) as d:
            keys = set(d.files)
            if not {"lon", "lat", "z", "release_t"} <= keys:
                out.append(f"{REL_NAME} holds keys {sorted(keys)}, expected lon, lat, z, release_t")
            else:
                if any(d[k].dtype != np.float64 for k in ("lon", "lat", "z", "release_t")):
                    out.append(f"{REL_NAME}: lon, lat, z, release_t are not all float64")
                if not (len(d["lon"]) == len(d["lat"]) == len(d["z"]) == len(d["release_t"]) == N_STARTS):
                    out.append(f"{REL_NAME}: lengths are not {N_STARTS}")
                if np.any(d["release_t"] != 0.0):
                    out.append(f"{REL_NAME}: release_t is not all 0.0")
    if files.get("state") is not None:
        with np.load(files["state"]) as d:
            if tuple(d.files) != STATE_KEYS and set(d.files) != set(STATE_KEYS):
                out.append(f"{STATE_NAME} holds keys {sorted(d.files)}, expected {sorted(STATE_KEYS)}")
            elif not np.array_equal(d["particle_id"], np.arange(N_STARTS)):
                out.append(f"{STATE_NAME}: particle_id is not 0 .. {N_STARTS - 1} in ascending order")
    return out


# ------------------------------------------------------------------------------------------------------------- reference_content
def _walk(node, path=""):
    if isinstance(node, dict):
        for k, v in node.items():
            yield from _walk(v, f"{path}/{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from _walk(v, f"{path}[{i}]")
    else:
        yield path, node


def bc9_count_entries(prov: dict) -> dict:
    """{path: int} of the integer leaves under PROVENANCE's `bc9_counts` key ("F-B layout": every integer there is a count)."""
    return {p: v for p, v in _walk(prov.get("bc9_counts", {}) if isinstance(prov.get("bc9_counts"), dict) else {})
            if isinstance(v, int) and not isinstance(v, bool)}


def bc9_problems(bc: dict) -> list[str]:
    """The form of PROVENANCE's bc9_counts and its two self-checks (v1.78 "F-B layout"): code_pairs sum to 100,000; the OUTSIDE pairs sum to
    sum(open_edge_exit) + outside_other."""
    out = []
    if not isinstance(bc, dict):
        return ["PROVENANCE holds no BC9 counts (bc9_counts is not an object)"]
    for k in ("method", "t_s", "code_pairs", "land", "open_edge_exit", "outside_other", "partial_bottom_at_t", "partial_bottom_entries"):
        if k not in bc:
            out.append(f"bc9_counts lacks the key {k}")
    if out:
        return out
    if bc["t_s"] != T_END:
        out.append(f"bc9_counts.t_s {bc['t_s']} != {T_END}")
    if not all(w in str(bc["method"]) for w in ("BC9", "GB8")):
        out.append("bc9_counts.method does not name BC9 and GB8")
    pairs, edge = bc["code_pairs"], bc["open_edge_exit"]
    if not isinstance(pairs, dict) or not isinstance(edge, dict) or set(edge) != {"south", "north", "west"}:
        return out + ["bc9_counts: code_pairs / open_edge_exit have the wrong form"]
    ints = [v for _, v in _walk({k: bc[k] for k in bc if k not in ("method", "t_s")})]
    if not all(isinstance(v, int) and not isinstance(v, bool) for v in ints):
        out.append("bc9_counts holds a non-integer count")
        return out
    if sum(pairs.values()) != N_STARTS:
        out.append(f"bc9_counts self-check: code_pairs sum to {sum(pairs.values())}, not {N_STARTS}")
    outside = sum(v for k, v in pairs.items() if k.split("/")[0] == str(OUTSIDE))
    if outside != sum(edge.values()) + bc["outside_other"]:
        out.append(f"bc9_counts self-check: OUTSIDE pairs sum to {outside}, open_edge_exit + outside_other to {sum(edge.values()) + bc['outside_other']}")
    return out


def reference_problems(prov: dict, files: dict) -> list[str]:
    """P5.G5.7 reference_content: F-B's layout (file names, npz keys) and PROVENANCE keys as v1.78 "F-B layout" fixes them: code.{tag, commit} of tag gate-P4, sampler
    (bench/release_case2.py draw_case2_starts, layout c, n 100,000, seed 20131001, a 40-hex commit other than gate-P4's, sha256s), release_file {name, sha256 of the
    file}, run_config, files {name: {bytes, sha256}}, bc9_counts (form and self-checks); every F-B file verifies against the golden manifest. Returns the problems
    (empty = holds)."""
    out = list(files["problems"]) + npz_problems(files)
    want = tag_commit(GATE_TAG)
    code = prov.get("code") if isinstance(prov.get("code"), dict) else {}
    if not want:
        out.append(f"tag {GATE_TAG} does not resolve in this repository")
    elif code.get("commit") != want or code.get("tag") != GATE_TAG:
        out.append(f"PROVENANCE code.tag / code.commit {code.get('tag')} / {code.get('commit')} != tag {GATE_TAG} = {want}")
    sp = prov.get("sampler") if isinstance(prov.get("sampler"), dict) else None
    if sp is None:
        out.append("PROVENANCE has no sampler object (bench/release_case2.py draw_case2_starts)")
    else:
        if sp.get("path") != "bench/release_case2.py" or sp.get("function") != "draw_case2_starts":
            out.append(f"PROVENANCE sampler path / function {sp.get('path')} / {sp.get('function')}")
        if not (isinstance(sp.get("commit"), str) and HEX40.match(sp["commit"])) or sp.get("commit") == want:
            out.append(f"PROVENANCE sampler.commit {sp.get('commit')!r} is not a 40-hex commit of bench/release_case2.py other than gate-P4's")
        if (sp.get("layout"), sp.get("n"), sp.get("seed")) != ("c", N_STARTS, SEED):
            out.append(f"PROVENANCE sampler layout / n / seed {sp.get('layout')} / {sp.get('n')} / {sp.get('seed')} != c / {N_STARTS} / {SEED}")
        for k in ("sha256", "mesh_sha256"):
            if not (isinstance(sp.get(k), str) and HEX64.match(sp[k])):
                out.append(f"PROVENANCE sampler.{k} is not a sha256 hex digest")
    rf = prov.get("release_file") if isinstance(prov.get("release_file"), dict) else {}
    if rf.get("name") != REL_NAME:
        out.append(f"PROVENANCE release_file.name {rf.get('name')!r} != {REL_NAME}")
    if files["release"] is None or rf.get("sha256") != sha256(files["release"]):
        out.append("PROVENANCE release_file.sha256 is not the sha256 of the release file")
    rc = prov.get("run_config") if isinstance(prov.get("run_config"), dict) else {}
    bad = {k: rc.get(k) for k, v in RUN_CONFIG.items() if rc.get(k) != v}
    if bad:
        out.append(f"PROVENANCE run_config differs from {RUN_CONFIG} at {bad}")
    fl = prov.get("files") if isinstance(prov.get("files"), dict) else {}
    for name, p in (("traj.parquet", files["rows"]), ("final_state.npz", files["state"]), (REL_NAME, files["release"])):
        e = fl.get(name)
        if p is None or not isinstance(e, dict) or e.get("sha256") != sha256(p) or e.get("bytes") != p.stat().st_size:
            out.append(f"PROVENANCE files[{name}] does not give the file's bytes and sha256")
    if not isinstance(prov.get("inputs"), list) or not prov.get("inputs"):
        out.append("PROVENANCE has no inputs list")
    out.extend(bc9_problems(prov.get("bc9_counts")))
    man = manifest()
    if not man:
        out.append(f"the golden manifest {p2lib.MAIN_MANIFEST} is missing or empty")
    for p in fb_files():
        rel = str(p.relative_to(GOLDEN_ROOT))
        if man.get(rel) != sha256(p):
            out.append(f"{rel}: manifest {man.get(rel)} != file {sha256(p)}")
    return out


def cpu_reference_scan(sources: dict) -> list[str]:
    """v1.58 CR7 for this suite file pair: no call of the CPU kelp_rk4_step and no mention of the device environment variable by its literal name (the GPU run sets it
    through gpu_run_env). `sources` maps a name to source text."""
    import ast
    out = []
    key = "PARCELS_KELP_" + "DEVICE"
    for name, src in sources.items():
        tree = ast.parse(src)
        for n in ast.walk(tree):
            if isinstance(n, ast.Attribute) and n.attr == "kelp_rk4_step" or isinstance(n, ast.Name) and n.id == "kelp_rk4_step":
                out.append(f"{name}: line {n.lineno}: a reference to the CPU kelp_rk4_step")
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value == key:
                out.append(f"{name}: line {n.lineno}: the literal {key}")
    return out


# ------------------------------------------------------------------------------------------------------------- BC4: the layout (c) band
def dilate(mask: np.ndarray, w: int) -> np.ndarray:
    """Chebyshev dilation of a boolean raster by w cells."""
    ny, nx = mask.shape
    pad = np.pad(mask, w)
    out = np.zeros_like(mask)
    for dj in range(2 * w + 1):
        for di in range(2 * w + 1):
            out |= pad[dj:dj + ny, di:di + nx]
    return out


def band_mask(nlev: np.ndarray, w: int = W_COAST) -> np.ndarray:
    """BC4's eligible columns: wet at the surface and (i) within w cells (Chebyshev) of a land T column (nlev == 0, which includes the rule-4 east wall and the frame)
    or (ii) within w cells of an open raster edge: rows 1 .. w, ny - w .. ny - 1, columns 1 .. w."""
    ny, nx = nlev.shape
    wet = nlev >= 1
    edge = np.zeros((ny, nx), bool)
    edge[1:w + 1, :] = True
    edge[ny - w:ny, :] = True
    edge[:, 1:w + 1] = True
    return wet & (dilate(nlev == 0, w) | edge)


def locate_cells(lon, lat, glamu, gphiv):
    """(j, i) of the T cell of each start by CV1: glamu[j, i-1] <= lon < glamu[j, i], gphiv[j-1, i] <= lat < gphiv[j, i]; -1 where no cell of the 3 x 3 neighbourhood of
    the first guess satisfies it."""
    ny, nx = glamu.shape
    i0 = np.searchsorted(glamu[ny // 2], lon, side="right")
    j0 = np.searchsorted(gphiv[:, nx // 2], lat, side="right")
    jj = np.full(len(lon), -1, np.int64)
    ii = np.full(len(lon), -1, np.int64)
    for dj in (0, -1, 1):
        for di in (0, -1, 1):
            j, i = j0 + dj, i0 + di
            ok = (j >= 1) & (j < ny) & (i >= 1) & (i < nx) & (jj < 0)
            jc, ic = np.clip(j, 1, ny - 1), np.clip(i, 1, nx - 1)
            ok &= (glamu[jc, ic - 1] <= lon) & (lon < glamu[jc, ic]) & (gphiv[jc - 1, ic] <= lat) & (lat < gphiv[jc, ic])
            jj[ok], ii[ok] = j[ok], i[ok]
    return jj, ii


def cv4_partial(nlev, zw, e3b, j, i):
    """CV4's partial-bottom rule (v1.67; GB8): the T column (j, i) has its bottom wet level k = nlev - 1 >= 0 and e3b < (zw[k + 1] - zw[k]) * (1 - 1e-4), float64."""
    nl = np.asarray(nlev)[j, i].astype(np.int64)
    k = np.maximum(nl - 1, 0)
    dzw = np.diff(np.asarray(zw, np.float64))
    return (nl >= 1) & (np.asarray(e3b, np.float64)[j, i] < dzw[k] * (1.0 - 1e-4))


def band_problems(rel: dict, nlev, zw, e3b, glamu, gphiv) -> dict:
    """BC4 on a release set: every start lies in a T cell, in a band column, with 0 <= z < H (the column depth zw[nlev - 1] + e3b). Partial-bottom starts are those in
    the bottom wet level (z >= zw[nlev - 1]) of a column that is partial by CV4's rule (not `e3b != dzw`). -> {"problems", "n", "n_partial", "fraction_partial"}."""
    lon, lat, z = rel["lon"], rel["lat"], rel["z"]
    j, i = locate_cells(lon, lat, glamu, gphiv)
    problems = []
    lost = j < 0
    if lost.any():
        problems.append(f"{int(lost.sum())} starts lie in no T cell (CV1), e.g. ids {np.nonzero(lost)[0][:5].tolist()}")
    jj, ii = np.where(lost, 1, j), np.where(lost, 1, i)
    band = band_mask(nlev)
    off = ~band[jj, ii] & ~lost
    if off.any():
        problems.append(f"{int(off.sum())} starts lie outside the BC4 band, e.g. ids {np.nonzero(off)[0][:5].tolist()}")
    nl = nlev[jj, ii].astype(np.int64)
    H = zw[np.maximum(nl - 1, 0)] + e3b[jj, ii]
    badz = ~lost & ((z < 0.0) | (z >= H))
    if badz.any():
        problems.append(f"{int(badz.sum())} starts have z outside [0, column depth), e.g. ids {np.nonzero(badz)[0][:5].tolist()}")
    partial = ~lost & (nl >= 1) & (z >= zw[np.maximum(nl - 1, 0)]) & cv4_partial(nlev, zw, e3b, jj, ii)
    return {"problems": problems, "n": int(len(lon)), "n_partial": int(partial.sum()), "fraction_partial": float(partial.mean())}


# ------------------------------------------------------------------------------------------------------------- BC9 with the accessor
def lookup_dict(look) -> dict:
    """An ElementLookup as a dict of host arrays (cacheable, picklable)."""
    return {k: np.asarray(getattr(look, k)) for k in ("elem", "dry_ring", "j", "i", "k", "partial_bottom")}


def bc9_counts(look: dict, status, reason, ny: int) -> dict:
    """BC9 (i)-(iii) and the partial count at one dump time from E = the accessor's result (as a dict) for the particles and their codes: code_pairs; land = ALIVE and
    E.dry_ring; open-edge exits = OUTSIDE with E.j == 1 (south), E.j == ny - 1 (north), E.i == 1 (west), each counted once in that order; outside_other = the
    rest of OUTSIDE (E.elem == -1 included); partial_bottom_at_t = E.partial_bottom (any code)."""
    st, fr = np.asarray(status).astype(int), np.asarray(reason).astype(int)
    uniq, cnt = np.unique(np.stack([st, fr], 1), axis=0, return_counts=True)
    out_ = st == OUTSIDE
    south = out_ & (look["j"] == 1)
    north = out_ & ~south & (look["j"] == ny - 1)
    west = out_ & ~south & ~north & (look["i"] == 1)
    return {"code_pairs": {f"{int(s)}/{int(r)}": int(c) for (s, r), c in zip(uniq, cnt)},
            "land": int(((st == ALIVE) & look["dry_ring"]).sum()),
            "open_edge_exit": {"south": int(south.sum()), "north": int(north.sum()), "west": int(west.sum())},
            "outside_other": int((out_ & ~south & ~north & ~west).sum()),
            "partial_bottom_at_t": int(look["partial_bottom"].sum()),
            "outside": int(out_.sum())}


def partial_entries(look: dict, particle_id, t) -> dict:
    """BC9 (iv) from output rows: the particles with E.partial_bottom in one or more rows, and the partial rows per output time (index t / OUTPUT_DT)."""
    pb = np.asarray(look["partial_bottom"])
    pid = np.asarray(particle_id)
    tix = np.rint(np.asarray(t, np.float64) / OUTPUT_DT).astype(np.int64)
    return {"partial_bottom_entries": int(len(np.unique(pid[pb]))),
            "partial_by_time": np.bincount(tix[pb], minlength=len(TIMES)).astype(np.int64)}


def _counts_of(pset, state: dict, ny: int) -> dict:
    import parcels.gpu.backend.interfaces as bi
    lon, lat, z = (np.asarray(state[k], np.float64) for k in ("lon", "lat", "z"))
    return bc9_counts(lookup_dict(bi.kelp_element_lookup(pset, lon, lat, z)), state["kelp_status"], state["failure_reason"], ny)


def _entries_of(pset, rows: dict) -> dict:
    import parcels.gpu.backend.interfaces as bi
    x, y, z = (np.asarray(rows[k], np.float64) for k in ("x", "y", "z"))       # float32 widened exactly (O3)
    return partial_entries(lookup_dict(bi.kelp_element_lookup(pset, x, y, z)), rows["particle_id"], rows["t"])


# ------------------------------------------------------------------------------------------------------------- the GPU run and the comparison
@S.cached
def run_gpu(key: str, lon_bytes: bytes, lat_bytes: bytes, z_bytes: bytes, ref_state_path: str, ref_rows_path: str) -> dict:
    """The GPU build on M31 (stop mode, records 0-10): the release set at t = 0, 10 days, dt 1200 s, continuity + fixw, outputs every 4 h to Parquet. Host data
    only: {"rows" (Parquet columns), "state" (kelp_state by particle_id), "device", "bc9": {"gpu", "fb"} (bc9_counts of the GPU state and of F-B's state), "entries":
    {"gpu", "fb"} (partial_entries of the GPU rows and of F-B's rows), "release_partial" (E.partial_bottom of the release positions)}. EVERY BC9 count is computed here
    with `kelp_element_lookup` (GB8) on the run's own set, before the set is deleted. (The arguments only make the cache key; F-B's state and rows are read here
    from the paths.)"""
    import parcels
    import parcels.gpu.backend.interfaces as bi
    import parcels.kelp.run.interfaces as ri
    lon, lat, z = (np.frombuffer(b, np.float64).copy() for b in (lon_bytes, lat_bytes, z_bytes))
    ny = int(p2lib.get_mesh().nlev.shape[0])
    tmp = S.scratch("g57_gpu_")
    pq_path = tmp / "gpu.parquet"
    pset = parcels.ParticleSet(fieldset=S.m31_fieldset(), x=lon, y=lat, z=z)
    out: dict = {}
    try:
        with G.gpu_run_env(tmp):
            out["device"] = G.device_name_of_run()
            pf = parcels.ParticleFile(pq_path, outputdt=OUTPUT_DT, mode="w")
            pset.execute([ri.AdvectionRK4_3D_KELP], dt=G.DT, runtime=T_END, output_file=pf, verbose_progress=False)
            out["state"] = G.state_by_id(pset)
        out["rows"] = G.read_rows(pq_path)
        ref_state = state_npz(ref_state_path)
        out["bc9"] = {"gpu": _counts_of(pset, out["state"], ny), "fb": _counts_of(pset, ref_state, ny)}
        out["release_partial"] = np.asarray(bi.kelp_element_lookup(pset, lon, lat, z).partial_bottom)
        out["entries"] = {"gpu": _entries_of(pset, out["rows"])}
        ref_rows = G.read_rows(ref_rows_path)
        out["entries"]["fb"] = _entries_of(pset, ref_rows)
        del ref_rows
    finally:
        del pset
        gc.collect()
        S.release_parent_context()
    return out


def state_npz(path) -> dict:
    d = np.load(path)
    order = np.argsort(d["particle_id"], kind="stable")
    return {k: np.asarray(d[k])[order] for k in d.files}


# ------------------------------------------------------------------------------------------------------------- GB8's own checks (no F-B)
def _try(fn) -> dict:
    try:
        return {"raised": False, "value": fn()}
    except BaseException as e:                         # noqa: BLE001  (the exception is the observation; a stub's NotImplementedError is kept)
        return {"raised": True, "type": type(e).__name__, "message": str(e)}


@S.cached
def run_gb8() -> dict:
    """GB8 on the set of a small W10 GPU run (100 particles, 2 steps, no output file; no F-B file is read). Everything GB8 is asked here is asked inside the run,
    before the set is deleted. Host data: {"device", "probes": {name: {"lon", "lat", "z", "look" (lookup_dict) | "error"}}, "want_elem" (find_elements of the Peru
    mesh's step mesh, outside CUDA), "errors": {case: {"raised", "type", "message"}}, "mesh": {...small arrays}}."""
    import parcels
    import parcels.gpu.backend.interfaces as bi
    import parcels.gpu.step.interfaces as si
    import parcels.kelp.run.interfaces as ri
    mesh, sm = p2lib.get_mesh(), p2lib.step_mesh()
    nlev, zw, e3b = np.asarray(mesh.nlev), np.asarray(mesh.zw, np.float64), np.asarray(mesh.e3b, np.float64)
    ji = np.asarray(sm.elem_ji)
    n_wet = int(sm.n_wet)
    cen_lon, cen_lat = np.asarray(sm.corner_lon, np.float64).mean(axis=1), np.asarray(sm.corner_lat, np.float64).mean(axis=1)
    wet_e = np.arange(n_wet)
    nl_e = nlev[ji[:n_wet, 0], ji[:n_wet, 1]].astype(np.int64)
    part_e = cv4_partial(nlev, zw, e3b, ji[:n_wet, 0], ji[:n_wet, 1])
    dzw = np.diff(zw)
    full_e = (nl_e >= 3) & ~part_e & (e3b[ji[:n_wet, 0], ji[:n_wet, 1]] == dzw[np.maximum(nl_e - 1, 0)])
    part_pick = wet_e[part_e][::max(1, int(part_e.sum()) // 20)][:20]
    full_pick = wet_e[full_e][::max(1, int(full_e.sum()) // 20)][:20]
    ring_pick = np.arange(n_wet, len(ji))[::max(1, (len(ji) - n_wet) // 20)][:20]
    rel = p2lib.release_set()
    bottom = lambda e: zw[nl_e[e] - 1] + e3b[ji[e, 0], ji[e, 1]] / 2.0                # noqa: E731  (half-way down the bottom cell)
    probes = {
        "release": (rel[:, 0], rel[:, 1], rel[:, 2]),
        "partial_bottom": (cen_lon[part_pick], cen_lat[part_pick], bottom(part_pick)),
        "full_bottom": (cen_lon[full_pick], cen_lat[full_pick], bottom(full_pick)),
        "dry_ring": (cen_lon[ring_pick], cen_lat[ring_pick], np.full(len(ring_pick), 5.0)),
        "nonfinite_lon": (np.array([np.nan, np.inf, -np.inf]), np.full(3, float(cen_lat[0])), np.full(3, 5.0)),
        "nonfinite_lat": (np.full(3, float(cen_lon[0])), np.array([np.nan, np.inf, -np.inf]), np.full(3, 5.0)),
        "nonfinite_z": (np.full(2, float(cen_lon[full_pick[0]])), np.full(2, float(cen_lat[full_pick[0]])), np.array([np.nan, np.inf])),
        "no_element": (np.array([0.0, -170.0]), np.array([0.0, 60.0]), np.array([1.0, 1.0])),
        "interfaces": (np.full(4, float(cen_lon[full_pick[0]])), np.full(4, float(cen_lat[full_pick[0]])), zw[[0, 1, 2, 3]].copy()),
        "above_and_below": (np.full(3, float(cen_lon[full_pick[0]])), np.full(3, float(cen_lat[full_pick[0]])),
                            np.array([-5.0, zw[nl_e[full_pick[0]] - 1] + e3b[ji[full_pick[0], 0], ji[full_pick[0], 1]] * 3.0, zw[nl_e[full_pick[0]] - 1]])),
    }
    want_elem = {k: np.asarray(si.find_elements(sm, np.asarray(v[0], np.float64), np.asarray(v[1], np.float64))) for k, v in probes.items()}
    tmp = S.scratch("g57_gb8_")
    out: dict = {"probes": {}, "errors": {}}
    r100 = rel[:100]
    pset = p2lib.make_pset(p2lib.shared_fieldset(), r100[:, 0], r100[:, 1], r100[:, 2])
    fresh = p2lib.make_pset(p2lib.shared_fieldset(), r100[:, 0], r100[:, 1], r100[:, 2])
    try:
        with G.gpu_run_env(tmp, capacity=1000):
            out["device"] = G.device_name_of_run()
            pset.execute([ri.AdvectionRK4_3D_KELP], dt=G.DT, runtime=2 * G.DT, verbose_progress=False)
            for name, (lo, la, zz) in probes.items():
                lo, la, zz = (np.asarray(a, np.float64) for a in (lo, la, zz))
                before = (lo.copy(), la.copy(), zz.copy())
                r = _try(lambda: lookup_dict(bi.kelp_element_lookup(pset, lo, la, zz)))
                again = _try(lambda: lookup_dict(bi.kelp_element_lookup(pset, lo, la, zz)))
                entry = {"lon": lo, "lat": la, "z": zz, "unmodified": all(np.array_equal(a, b, equal_nan=True) for a, b in zip(before, (lo, la, zz)))}
                if r["raised"]:
                    entry["error"] = r
                else:
                    entry["look"] = r["value"]
                    entry["deterministic"] = (not again["raised"]) and all(np.array_equal(r["value"][k], again["value"][k]) for k in r["value"])
                out["probes"][name] = entry
            f64 = np.zeros(3)
            cases = {
                "float32_lon": (pset, f64.astype(np.float32), f64, f64, "lon"),
                "float32_lat": (pset, f64, f64.astype(np.float32), f64, "lat"),
                "float32_z": (pset, f64, f64, f64.astype(np.float32), "z"),
                "two_dimensional_lon": (pset, f64.reshape(3, 1), f64, f64, "lon"),
                "unequal_lengths": (pset, f64, f64[:2], f64, None),
                "set_has_not_run": (fresh, f64, f64, f64, None),
            }
            for name, (ps, lo, la, zz, arg) in cases.items():
                e = _try(lambda: bi.kelp_element_lookup(ps, lo, la, zz))
                e["argument"] = arg
                out["errors"][name] = e
    finally:
        del pset, fresh
        gc.collect()
        S.release_parent_context()
    out["want_elem"] = want_elem
    out["mesh"] = {"n_wet": n_wet, "ny": int(nlev.shape[0]), "elem_ji": ji, "nlev": nlev, "zw": zw, "e3b": e3b,
                   "picks": {"partial_bottom": part_pick, "full_bottom": full_pick, "dry_ring": ring_pick}}
    return out


def gb8_problems(g: dict) -> dict:
    """GB8's rules checked on run_gb8's data: {check name: [problems]} (each list empty = holds). Pure: the data is host arrays."""
    m, pr = g["mesh"], g["probes"]
    nlev, zw, e3b, ji, n_wet = m["nlev"], m["zw"], m["e3b"], m["elem_ji"], m["n_wet"]
    res: dict = {}

    def get(name):
        p = pr[name]
        return p.get("look"), p

    prob = []
    for name in pr:
        look, p = get(name)
        if look is None:
            prob.append(f"the accessor raised on probe {name}: {p.get('error')}")
            continue
        n = len(p["lon"])
        prob += [f"{name}: {k} has length {len(v)}, not {n}" for k, v in look.items() if len(v) != n]
        prob += [f"{name}: {k} has dtype {v.dtype}" for k, v in look.items() if v.dtype != (np.bool_ if k in ("dry_ring", "partial_bottom") else np.int64)]
    res["shapes_and_dtypes"] = prob
    res["contract_properties"] = [f"probe {n}: {w}" for n, p in pr.items() for w, ok in (("inputs modified", p["unmodified"]),
                                  ("not deterministic", p.get("deterministic", True))) if not ok]
    # elem equals find_elements of the step mesh built from the converted mesh
    prob = []
    for name in pr:
        look, _ = get(name)
        if look is not None and not np.array_equal(look["elem"], g["want_elem"][name]):
            bad = np.nonzero(look["elem"] != g["want_elem"][name])[0]
            prob.append(f"probe {name}: elem differs from find_elements at {bad[:5].tolist()}")
    res["elem_is_find_elements"] = prob
    # derived fields follow elem
    prob = []
    for name in pr:
        look, _ = get(name)
        if look is None:
            continue
        e = look["elem"]
        if not np.array_equal(look["dry_ring"], e >= n_wet):
            prob.append(f"probe {name}: dry_ring is not elem >= n_wet")
        inside = e >= 0
        if not (np.array_equal(look["j"][inside], ji[e[inside], 0]) and np.array_equal(look["i"][inside], ji[e[inside], 1])):
            prob.append(f"probe {name}: j, i are not elem_ji[elem]")
        if np.any(look["j"][~inside] != -1) or np.any(look["i"][~inside] != -1) or np.any(look["k"][~inside] != -1):
            prob.append(f"probe {name}: j, i, k are not -1 where elem == -1")
    res["j_i_follow_elem"] = prob
    # release set: both k rules and partial_bottom against the mesh arrays
    look, p = get("release")
    prob = []
    if look is not None:
        e, z = look["elem"], p["z"]
        wet = (e >= 0) & (e < n_wet)
        jj, ii = look["j"], look["i"]
        nl = np.where(wet, nlev[np.where(wet, jj, 0), np.where(wet, ii, 0)], 0).astype(np.int64)
        kk = np.minimum(nl - 1, np.maximum(0, np.searchsorted(zw, np.where(np.isfinite(z), z, 0.0), side="right") - 1))
        kk = np.where(wet & (nl >= 1) & np.isfinite(z), kk, -1)
        if not np.array_equal(look["k"], kk):
            prob.append(f"release: k differs from the rule at {np.nonzero(look['k'] != kk)[0][:5].tolist()}")
        pb = (kk >= 0) & (kk == nl - 1) & (e3b[np.where(wet, jj, 0), np.where(wet, ii, 0)] < np.diff(zw)[np.maximum(kk, 0)] * (1.0 - 1e-4))
        if not np.array_equal(look["partial_bottom"], pb):
            prob.append(f"release: partial_bottom differs from CV4's rule at {np.nonzero(look['partial_bottom'] != pb)[0][:5].tolist()}")
        if not (look["elem"] >= 0).all():
            prob.append("release: a release position lies in no element")
    elif "release" in pr:
        prob.append(f"release probe failed: {p.get('error')}")
    res["release_k_and_partial_follow_the_rules"] = prob
    # dry ring
    look, p = get("dry_ring")
    prob = []
    if look is not None:
        if not (look["dry_ring"].all() and (look["elem"] >= n_wet).all()):
            prob.append("a dry-ring element centre is not found in a dry-ring element")
        if not ((look["k"] == -1).all() and not look["partial_bottom"].any()):
            prob.append("a dry-ring point has k != -1 or partial_bottom")
    res["dry_ring_points"] = prob
    # non-finite
    prob = []
    for name in ("nonfinite_lon", "nonfinite_lat"):
        look, p = get(name)
        if look is None:
            prob.append(f"probe {name} failed: {p.get('error')}")
        else:
            for k in ("elem", "j", "i", "k"):
                if np.any(look[k] != -1):
                    prob.append(f"{name}: {k} != -1 for a non-finite position")
            if look["dry_ring"].any() or look["partial_bottom"].any():
                prob.append(f"{name}: dry_ring or partial_bottom True for a non-finite position")
    look, p = get("nonfinite_z")
    if look is None:
        prob.append(f"probe nonfinite_z failed: {p.get('error')}")
    elif np.any(look["k"] != -1) or np.any(look["elem"] < 0) or look["partial_bottom"].any():
        prob.append("nonfinite_z: expected an element with k == -1 and partial_bottom False")
    look, p = get("no_element")
    if look is None:
        prob.append(f"probe no_element failed: {p.get('error')}")
    elif np.any(look["elem"] != -1) or np.any(look["k"] != -1):
        prob.append("no_element: expected elem == k == -1")
    res["non_finite_and_outside_points"] = prob
    # partial / full bottom at half the bottom cell
    for name, want in (("partial_bottom", True), ("full_bottom", False)):
        look, p = get(name)
        if look is None:
            res[f"{name}_cell"] = [f"probe {name} failed: {p.get('error')}"]
            continue
        picks = m["picks"][name]
        prob = []
        if len(picks) == 0:
            prob.append(f"the mesh has no {name} column to probe")
        if not np.array_equal(look["elem"], picks):
            prob.append(f"{name}: the element centres are not found in their own elements")
        if not np.array_equal(look["partial_bottom"], np.full(len(picks), want)):
            prob.append(f"{name}: partial_bottom != {want} for z half-way down the bottom cell")
        nl = nlev[ji[picks, 0], ji[picks, 1]].astype(np.int64)
        if not np.array_equal(look["k"], nl - 1):
            prob.append(f"{name}: k is not the bottom wet level nlev - 1")
        res[f"{name}_cell"] = prob
    # z == zw[k]
    look, p = get("interfaces")
    prob = []
    if look is None:
        prob.append(f"probe interfaces failed: {p.get('error')}")
    elif not np.array_equal(look["k"], np.minimum(m["nlev"][look["j"], look["i"]].astype(np.int64) - 1, np.arange(4))):
        prob.append(f"z == zw[k] gives k {look['k'].tolist()}, expected levels 0 .. 3 (limited by the bottom level)")
    look, p = get("above_and_below")
    if look is None:
        prob.append(f"probe above_and_below failed: {p.get('error')}")
    else:
        nl0 = int(nlev[look["j"][0], look["i"][0]])
        if look["k"][0] != 0 or look["k"][1] != nl0 - 1 or look["k"][2] != nl0 - 1:
            prob.append(f"a negative z, a point below the floor and z == zw[nlev - 1] give k {look['k'].tolist()}, expected 0, {nl0 - 1}, {nl0 - 1}")
    res["levels_at_interfaces_above_and_below"] = prob
    # ValueError cases
    prob = []
    for name, e in g["errors"].items():
        if not e["raised"]:
            prob.append(f"{name}: no exception")
        elif e["type"] != "ValueError":
            prob.append(f"{name}: raised {e['type']} ({e['message'][:80]}), expected ValueError")
        elif e["argument"] and e["argument"] not in e["message"]:
            prob.append(f"{name}: the message does not name the argument {e['argument']}: {e['message']!r}")
    res["value_errors"] = prob
    failed = {n: p["error"] for n, p in pr.items() if "look" not in p}
    if failed:                                          # a check that could not look at its probes has not held (never a vacuous pass)
        first = next(iter(failed.items()))
        for k in res:
            if k != "value_errors" and not res[k]:
                res[k] = [f"the accessor raised on {len(failed)} probe(s), first {first[0]}: {first[1].get('type')} {first[1].get('message')!r}"]
    return res
