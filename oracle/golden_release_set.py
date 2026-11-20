"""P0-T6 golden release set, run 3 (D-020, D-021). Shared by the KELP and stock-Parcels golden runs.
Reads only the derived Peru mesh. Eligible T cells: wet (tmask level 1), inside the element region of the Peru crop and the
target box (crop-local 1 <= j <= j0_local, i0_local <= i <= nx-2; lat <= 0, lon >= -100), not in R (R is landed in the derived
mesh, hence not wet; also excluded by the edge rule), column depth D = sum(e3t_0*tmask) > 350 m, and 24 <= jc <= ny-25,
24 <= ic <= nx-25 (D-021). One cell per particle, uniform with replacement, uniform position inside the cell (bounds: U faces in
lon, V faces in lat), seed. Particles: n_main at 300 m, n_surf at 10 m, n_bot at D-10 m.
Outputs in --out-dir: release_set.txt (lon lat depth_m, depth positive down: the KELP/Parcels input), release_set.csv
(id,lon,lat,depth_m,set,jc,ic,column_depth_m), release_points.json (summary).

    orchestra/bin/run-oracle python /mnt/t/Parcels-kelp/parcels-gpu/oracle/golden_release_set.py \
        --mesh <mesh.nc> --n-main 9000 --n-surf 500 --n-bot 500 --seed 20131001 --out-dir <dir>
"""
import argparse, json, hashlib
import numpy as np
import xarray as xr


def sha(p):
    h = hashlib.sha256(); h.update(open(p, "rb").read()); return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mesh", required=True); ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--n-main", type=int, required=True); ap.add_argument("--n-surf", type=int, required=True)
    ap.add_argument("--n-bot", type=int, required=True); ap.add_argument("--out-dir", required=True)
    a = ap.parse_args()
    m = xr.open_dataset(a.mesh)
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
    # R cells (derived mesh: landed) are excluded by wet; check explicitly with the recorded list
    ej, ei = np.nonzero(elig)
    print("eligible cells", len(ej), "lat", la[elig].min(), la[elig].max(), "lon", lo[elig].min(), lo[elig].max())
    rng = np.random.default_rng(a.seed)
    n = a.n_main + a.n_surf + a.n_bot
    k = rng.integers(0, len(ej), n)
    uu = rng.uniform(0, 1, n); vv = rng.uniform(0, 1, n)
    j = ej[k]; i = ei[k]
    lon = lou[j, i - 1] + uu * (lou[j, i] - lou[j, i - 1])
    lat = lav[j - 1, i] + vv * (lav[j, i] - lav[j - 1, i])
    col = D[j, i]
    sets = np.array(["main"] * a.n_main + ["edge_surface"] * a.n_surf + ["edge_bottom"] * a.n_bot)
    dep = np.where(sets == "main", 300.0, np.where(sets == "edge_surface", 10.0, col - 10.0))
    assert np.all(dep < col) and np.all(dep > 0)
    path = f"{a.out_dir}/release_set.txt"
    with open(path, "w") as f:
        f.write(f"# P0-T6 golden release set run 3: {n} particles ({a.n_main} main 300 m, {a.n_surf} edge_surface 10 m, "
                f"{a.n_bot} edge_bottom D-10 m), seed {a.seed}\n# columns: lon_deg lat_deg depth_m (positive down); row order = "
                f"particle id; see release_set.csv for the set column\n")
        np.savetxt(f, np.column_stack([lon, lat, dep]), fmt="%.9f %.9f %.4f")
    with open(f"{a.out_dir}/release_set.csv", "w") as f:
        f.write("id,lon,lat,depth_m,set,jc,ic,column_depth_m\n")
        for q in range(n):
            f.write(f"{q},{lon[q]:.9f},{lat[q]:.9f},{dep[q]:.4f},{sets[q]},{j[q]},{i[q]},{col[q]:.4f}\n")
    json.dump(dict(seed=a.seed, n=n, n_main=a.n_main, n_edge_surface=a.n_surf, n_edge_bottom=a.n_bot, mesh=a.mesh,
                   mesh_sha256=sha(a.mesh), n_eligible_cells=int(len(ej)),
                   eligible_lat_range=[float(la[elig].min()), float(la[elig].max())],
                   eligible_lon_range=[float(lo[elig].min()), float(lo[elig].max())],
                   rule=dict(element_rows_crop_local=[1, j_north], element_cols_crop_local=[i_first, nx - 2],
                             edge_cells=24, min_column_depth_m=350.0, box="lat -30..0, lon >= -100",
                             draw="cells uniform with replacement; uniform position in cell (U faces lon, V faces lat); "
                                  "one rng default_rng(seed): integers(cells), uniform(lon frac), uniform(lat frac)"),
                   release_set_txt_sha256=sha(path), release_set_csv_sha256=sha(f"{a.out_dir}/release_set.csv")),
              open(f"{a.out_dir}/release_points.json", "w"), indent=1)
    print(path, n, "sha256", sha(path))


main()
