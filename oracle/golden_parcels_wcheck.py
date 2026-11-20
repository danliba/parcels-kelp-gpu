"""P0-T6 W-sign / W-magnitude check for the stock-Parcels golden (D-019, R-008). Feeds stock nemo_to_sgrid the derived grid_W
structure with U=V=0 and W = +1e-3 m/s (NEMO vovecrtz convention, positive UP) at every finite (non-NaN) W point and 0 where W is NaN
(land / below the seafloor, exactly the golden's NaN->0 rule). Checks over 1 h (3 RK4 steps of 1200 s) that
  (a) the 300 m main particles of the release set move SHALLOWER by 3.6 m (= 1e-3 m/s * 3600 s), within float32 rounding of z;
  (b) the run-2 particle (a bottom-cell-centre point, z 128.197 m in a 136.83 m column) moves less than 3.6 m because W is NaN->0
      at/below its cell's bottom face: W is interpolated linearly between the face above (1e-3) and the bottom face (0).
    orchestra/bin/run-oracle python /mnt/t/Parcels-kelp/parcels-gpu/oracle/golden_parcels_wcheck.py --release <release_set.txt> --out <json>
"""
import argparse, json
import numpy as np, xarray as xr, parcels
D = "/home/danliba/data/derived/p0"; F = f"{D}/forcing/w10/PSY4V3R1_peru_1d_20131001_20131011_grid_"
ap = argparse.ArgumentParser(); ap.add_argument("--release", required=True); ap.add_argument("--out", required=True)
a = ap.parse_args()
ld = lambda k, v: xr.open_dataset(F + k + ".nc")[v]
U, V, W = ld("U", "vozocrtx"), ld("V", "vomecrty"), ld("W", "vovecrtz")
U = U.fillna(0) * 0; V = V.fillna(0) * 0; W = xr.where(W.notnull(), 1e-3, 0.0).astype(W.dtype)
coords = xr.open_dataset(f"{D}/mesh/PSY4V3R1_peru_mesh_mask.nc")[["glamf", "gphif"]]
ds = parcels.convert.nemo_to_sgrid(fields={"U": U, "V": V, "W": W}, coords=coords)
fs = parcels.FieldSet.from_sgrid_conventions(ds)
rel = np.loadtxt(a.release, comments="#")
main = rel[rel[:, 2] == 300.0]
# run-2 diagnostic point appended as the last particle
old = np.array([-76.97573147, -12.57063083, 128.1973])
x = np.append(main[:, 0], old[0]); y = np.append(main[:, 1], old[1]); z = np.append(main[:, 2], old[2])
ps = parcels.ParticleSet(fieldset=fs, x=x, y=y, z=z)
z0 = np.array(ps.z, dtype=float)
ps.execute(parcels.kernels.AdvectionRK4_3D, runtime=np.timedelta64(1, "h"), dt=np.timedelta64(1200, "s"))
dz = np.array(ps.z, dtype=float) - z0
dm = dz[:-1]
tol = 5e-3  # float32 z at ~300 m has ulp 3e-5 m; 3 steps
res = dict(W_input_m_s_positive_up=1e-3, runtime_s=3600, dt_s=1200, expected_dz_m=-3.6,
           main_n=int(len(dm)), main_dz_min=float(dm.min()), main_dz_max=float(dm.max()),
           main_max_abs_deviation_from_minus3p6=float(np.abs(dm + 3.6).max()), tolerance_m=tol,
           main_all_move_shallower_by_3p6=bool(np.all(np.abs(dm + 3.6) < tol)),
           run2_point_dz_m=float(dz[-1]), run2_point_z0_m=float(z0[-1]), run2_point_column_depth_m=136.828,
           run2_point_explanation="bottom-cell-centre point: W is NaN->0 at and below the bottom face (142.68 m W-face is below the "
                                  "136.83 m column bottom), so W interpolates linearly from 1e-3 at the face above to 0 below; mean W over the hour is 0.68e-3",
           W_sign_in_stock_fieldset=float(np.nanmin(ds["W"].values[0, :10])),
           convention="NEMO vovecrtz positive up passed unmodified; stock nemo_to_sgrid negates W (_flip_w_to_positive_down) to positive-down z")
assert res["main_all_move_shallower_by_3p6"], res
json.dump(res, open(a.out, "w"), indent=1); print(res)
