"""Benchmark case 2 start sampler (MERGE_SPEC v1.68 BC2-BC5; P5-I1). Needs numpy and xarray; layouts "b" and "c" also need the
fork's `parcels.kelp.interfaces.convert_mesh` (default env, orchestra/bin/run) for the converted mesh (nlev, zw, e3t, e3b).

    draw_case2_starts(layout, n, seed=20131001, mesh=<the Peru mesh>) -> dict

Layouts (all cell-uniform, never area-weighted; one numpy.random.default_rng(seed) per call):
  "a"  BC2 Peru release area: bench/release.py `draw_points`' eligible set (D-021 rule), z uniform in [5, 300) m.
  "b"  BC3 whole wet domain in 3-D: every wet T cell (k, j, i) of an element column equally likely, z in [zw[k], zw[k] + e3t_0[k, j, i]).
  "c"  BC4 coast band and open-boundary band: wet-at-surface element columns within 3 cells (Chebyshev) of a land T column or of the
       S, N or W open raster edge; z uniform in [0, H[j, i]), H the column depth.
Draw order per call (the contract fixes the generator, not the call order; this file is the definition): cell (or column) index
`rng.integers(0, n_eligible, n)`, then U, V `rng.uniform(0, 1, n)` for lon / lat, then the depth variate `rng.uniform(0, 1, n)`; lon = glamu[j, i-1] + U *
(glamu[j, i] - glamu[j, i-1]), lat = gphiv[j-1, i] + V * (gphiv[j, i] - gphiv[j-1, i]). Duplicates of the float64 triple (BC5) are
redrawn with the next draws of the same generator (same order), expected none.

Returns {"lon", "lat", "z" (float64), "j", "i", "k" (int64; crop-local T cell of the draw; k from zw for layouts a and c), "release_day"
(int64, 0 .. 29, in draw order: N/30 per day, the remainder on the first days), "release_t" (float64 s), "n_eligible" (int: cells for a
and b, columns for c), "layout", "seed", "mesh_sha256"}. Deterministic for (layout, n, seed, mesh sha256).

`write_release_file(starts, path)` writes the BC5 release .npz (lon, lat, z, release_t; id order) and returns its sha256.
Command line:  python release_case2.py --layout a --n 1000000 --out-dir <dir>   (prints the file path and sha256)
"""
import argparse
import functools
import hashlib
import json
from pathlib import Path

import numpy as np

MESH = "/home/danliba/data/derived/p0/mesh/PSY4V3R1_peru_mesh_mask.nc"
SEED = 20131001
N_DAYS = 30
DAY_S = 86400.0
DEPTH_A = (5.0, 300.0)                  # BC2: z uniform in [5.0, 300.0) m
BAND = 3                                # BC4: w_c = w_o = 3 cells
LAYOUTS = ("a", "b", "c")


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 22), b""):
            h.update(block)
    return h.hexdigest()


@functools.lru_cache(maxsize=2)
def _mesh_fields(mesh):
    """The mesh file's arrays the sampler reads (xarray only): glamu, gphiv, glamt, gphit, tmask, e3t_0 (as release.draw_points)."""
    import xarray as xr
    with xr.open_dataset(mesh) as m:
        return {k: np.asarray(m[k].values) for k in ("tmask", "e3t_0", "gphit", "glamt", "glamu", "gphiv")}


@functools.lru_cache(maxsize=2)
def _converted(mesh):
    """parcels.kelp.interfaces.convert_mesh of the mesh file (layouts a, b and c: layout a needs it too, for k)."""
    from parcels.kelp import interfaces as ki
    return ki.convert_mesh(mesh)


def _eligible_a(mesh):
    """BC2: exactly bench/release.py draw_points' set (copied, as release.py copied oracle/golden_release_set.py): (j, i) arrays."""
    m = _mesh_fields(mesh)
    tmask = m["tmask"].astype(int)
    e3 = m["e3t_0"]
    la, lo = m["gphit"], m["glamt"]
    ny, nx = la.shape
    D = (e3 * tmask).sum(axis=0)
    wet = tmask[0] > 0
    j_north = int(np.max(np.where(la.max(axis=1) <= 0.0)[0]))
    i_first = int(np.argmax(lo.min(axis=0) >= -100.0))
    elem = np.zeros((ny, nx), bool)
    elem[1:j_north + 1, i_first:nx - 1] = True
    jj, ii = np.meshgrid(np.arange(ny), np.arange(nx), indexing="ij")
    edge = (jj >= 24) & (jj <= ny - 25) & (ii >= 24) & (ii <= nx - 25)
    elig = elem & wet & (D > 350.0) & edge & (la <= 0.0) & (la >= -30.0) & (lo >= -100.0)
    return np.nonzero(elig)


def _band_columns_c(mesh):
    """BC4: (j, i) of the eligible columns: element columns (1 <= j <= ny-1, 1 <= i <= nx-1) wet at the surface (nlev >= 1) that are
    (i) within BAND cells (Chebyshev distance) of a land T column (nlev == 0 of an element column: land, the rule-4 east wall included;
    the frame row / column j = 0, i = 0 is not land), or (ii) within BAND cells of an open raster edge: element rows 1-3 (south), rows
    ny-3 .. ny-1 (north), columns 1-3 (west)."""
    nlev = np.asarray(_converted(mesh).nlev)
    ny, nx = nlev.shape
    element = np.zeros((ny, nx), bool)
    element[1:, 1:] = True
    land = element & (nlev == 0)
    near_land = np.zeros((ny, nx), bool)
    lj, li = np.nonzero(land)
    for dj in range(-BAND, BAND + 1):                       # Chebyshev dilation of the land mask by BAND cells
        for di in range(-BAND, BAND + 1):
            jj, ii = lj + dj, li + di
            ok = (jj >= 0) & (jj < ny) & (ii >= 0) & (ii < nx)
            near_land[jj[ok], ii[ok]] = True
    j_idx, i_idx = np.meshgrid(np.arange(ny), np.arange(nx), indexing="ij")
    edge = ((j_idx >= 1) & (j_idx <= BAND)) | (j_idx >= ny - BAND) | ((i_idx >= 1) & (i_idx <= BAND))
    elig = element & (nlev >= 1) & (near_land | edge)
    return np.nonzero(elig)


def _eligible_b(mesh):
    """BC3: (k, j, i) of every wet T cell of an element column (k < nlev, 1 <= j, 1 <= i)."""
    nlev = np.asarray(_converted(mesh).nlev)
    ny, nx = nlev.shape
    K = int(np.asarray(_converted(mesh).e3t).shape[0])
    wet = np.arange(K)[:, None, None] < nlev[None]
    wet[:, 0, :] = False
    wet[:, :, 0] = False
    return np.nonzero(wet)


def _release_day(n: int) -> np.ndarray:
    """BC5: particles to days in draw order, N / 30 per day with the remainder on the first days."""
    counts = np.full(N_DAYS, n // N_DAYS, dtype=np.int64)
    counts[: n % N_DAYS] += 1
    return np.repeat(np.arange(N_DAYS, dtype=np.int64), counts)


def _triple_keys(lon, lat, z):
    return np.ascontiguousarray(np.column_stack([lon, lat, z])).view(np.dtype((np.void, 24))).ravel()


def draw_case2_starts(layout: str, n: int, seed: int = SEED, mesh: str = MESH) -> dict:
    """The case 2 start positions of one layout (BC2-BC5); see the module docstring."""
    if layout not in LAYOUTS:
        raise ValueError(f"layout must be one of {LAYOUTS}, got {layout!r}")
    n = int(n)
    if n < 1:
        raise ValueError(f"n must be at least 1, got {n}")
    mesh = str(mesh)
    m = _mesh_fields(mesh)
    glamu, gphiv = m["glamu"], m["gphiv"]
    if layout == "a":
        cj, ci = _eligible_a(mesh)
        ck = None
        n_elig = len(cj)
    elif layout == "b":
        ck, cj, ci = _eligible_b(mesh)
        n_elig = len(cj)
    else:
        cj, ci = _band_columns_c(mesh)
        ck = None
        n_elig = len(cj)
    if n_elig == 0:
        raise ValueError(f"layout {layout}: no eligible cell in {mesh}")
    zw = e3t = e3b = nlev = None
    if layout in ("b", "c"):
        cm = _converted(mesh)
        zw, e3t, e3b, nlev = np.asarray(cm.zw, np.float64), np.asarray(cm.e3t, np.float64), np.asarray(cm.e3b, np.float64), np.asarray(cm.nlev)
    rng = np.random.default_rng(seed)
    lon = np.empty(n)
    lat = np.empty(n)
    z = np.empty(n)
    j = np.empty(n, np.int64)
    i = np.empty(n, np.int64)
    k = np.empty(n, np.int64)

    def draw(idx):
        """Fill the positions idx (array of particle indices) with the next draws of the generator."""
        m_ = len(idx)
        c = rng.integers(0, n_elig, m_)
        uu = rng.uniform(0.0, 1.0, m_)
        vv = rng.uniform(0.0, 1.0, m_)
        w = rng.uniform(0.0, 1.0, m_)
        jj, ii = cj[c], ci[c]
        lon[idx] = glamu[jj, ii - 1] + uu * (glamu[jj, ii] - glamu[jj, ii - 1])
        lat[idx] = gphiv[jj - 1, ii] + vv * (gphiv[jj, ii] - gphiv[jj - 1, ii])
        j[idx], i[idx] = jj, ii
        if layout == "a":
            z[idx] = DEPTH_A[0] + w * (DEPTH_A[1] - DEPTH_A[0])
        elif layout == "b":
            kk = ck[c]
            z[idx] = zw[kk] + w * e3t[kk, jj, ii]
            k[idx] = kk
        else:
            H = zw[nlev[jj, ii] - 1] + e3b[jj, ii]
            z[idx] = w * H
        if layout != "b":
            zz = zw if zw is not None else np.asarray(_converted(mesh).zw, np.float64)
            top = (nlev[jj, ii] - 1) if nlev is not None else np.full(m_, len(zz) - 2)
            k[idx] = np.minimum(top, np.maximum(0, np.searchsorted(zz, z[idx], side="right") - 1))

    draw(np.arange(n))
    for _ in range(100):                                    # BC5: distinct float64 triples, redrawn deterministically
        keys = _triple_keys(lon, lat, z)
        _, first = np.unique(keys, return_index=True)
        if len(first) == n:
            break
        dup = np.setdiff1d(np.arange(n), first)
        draw(dup)
    else:
        raise RuntimeError("the sampler could not make the starts distinct in 100 redraws")
    day = _release_day(n)
    return {"lon": lon, "lat": lat, "z": z, "j": j, "i": i, "k": k, "release_day": day, "release_t": day * DAY_S,
            "n_eligible": int(n_elig), "layout": layout, "seed": int(seed), "mesh_sha256": sha256_file(mesh)}


def write_release_file(starts: dict, path) -> str:
    """BC5: the release .npz (lon, lat, z float64, release_t float64; particle order = id order) -> its sha256."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez(path, lon=starts["lon"], lat=starts["lat"], z=starts["z"], release_t=starts["release_t"])
    return sha256_file(path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--layout", required=True, choices=LAYOUTS)
    ap.add_argument("--n", type=int, required=True)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--mesh", default=MESH)
    ap.add_argument("--out-dir", required=True)
    a = ap.parse_args()
    s = draw_case2_starts(a.layout, a.n, a.seed, a.mesh)
    p = Path(a.out_dir) / f"release_layout_{a.layout}_{a.n}.npz"
    sha = write_release_file(s, p)
    print(json.dumps({"file": str(p), "sha256": sha, "n_eligible": s["n_eligible"], "mesh_sha256": s["mesh_sha256"]}))
