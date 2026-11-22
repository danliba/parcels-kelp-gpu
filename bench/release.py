"""Benchmark case 1 release files (D-067): 30 points drawn by the D-021 rule (logic copied from oracle/golden_release_set.py,
not imported), 300 m depth, seed 20131001; N particles assigned round-robin to the 30 points.

Output: <out_dir>/release_<N>.txt (lon lat depth_m; the input of every contender) and release_points_30.json (the 30 points).
Needs numpy and xarray (any env). Command line:  python release.py --n 1000 --out-dir <dir>
"""
import argparse, json
from pathlib import Path
import numpy as np
import xarray as xr

MESH = "/home/danliba/data/derived/p0/mesh/PSY4V3R1_peru_mesh_mask.nc"
SEED = 20131001
N_POINTS = 30
DEPTH_M = 300.0


def draw_points(mesh=MESH, seed=SEED, n_points=N_POINTS):
    m = xr.open_dataset(mesh)
    tmask = m.tmask.values.astype(int); e3 = m.e3t_0.values
    la = m.gphit.values; lo = m.glamt.values
    lou = m.glamu.values; lav = m.gphiv.values
    ny, nx = la.shape
    D = (e3 * tmask).sum(axis=0)
    wet = tmask[0] > 0
    j_north = int(np.max(np.where(la.max(axis=1) <= 0.0)[0]))      # = j0 crop-local
    i_first = int(np.argmax(lo.min(axis=0) >= -100.0))             # = i0 crop-local
    elem = np.zeros((ny, nx), bool); elem[1:j_north + 1, i_first:nx - 1] = True
    jj, ii = np.meshgrid(np.arange(ny), np.arange(nx), indexing="ij")
    edge = (jj >= 24) & (jj <= ny - 25) & (ii >= 24) & (ii <= nx - 25)
    elig = elem & wet & (D > 350.0) & edge & (la <= 0.0) & (la >= -30.0) & (lo >= -100.0)
    ej, ei = np.nonzero(elig)
    rng = np.random.default_rng(seed)
    k = rng.integers(0, len(ej), n_points)
    uu = rng.uniform(0, 1, n_points); vv = rng.uniform(0, 1, n_points)
    j = ej[k]; i = ei[k]
    lon = lou[j, i - 1] + uu * (lou[j, i] - lou[j, i - 1])
    lat = lav[j - 1, i] + vv * (lav[j, i] - lav[j - 1, i])
    assert np.all(D[j, i] > DEPTH_M)
    return lon, lat, len(ej)


def write_release(n, out_dir):
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    lon, lat, n_elig = draw_points()
    idx = np.arange(n) % N_POINTS
    path = out / f"release_{n}.txt"
    with open(path, "w") as f:
        f.write(f"# bench case 1 release: {n} particles round-robin on {N_POINTS} points (D-021 rule, seed {SEED}, "
                f"{n_elig} eligible cells), depth {DEPTH_M} m\n# columns: lon_deg lat_deg depth_m (positive down)\n")
        np.savetxt(f, np.column_stack([lon[idx], lat[idx], np.full(n, DEPTH_M)]), fmt="%.9f %.9f %.4f")
    json.dump({"seed": SEED, "n_points": N_POINTS, "depth_m": DEPTH_M, "mesh": MESH, "n_eligible_cells": n_elig,
               "lon": lon.tolist(), "lat": lat.tolist()}, open(out / "release_points_30.json", "w"), indent=1)
    return str(path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, required=True); ap.add_argument("--out-dir", required=True)
    a = ap.parse_args()
    print(write_release(a.n, a.out_dir))
