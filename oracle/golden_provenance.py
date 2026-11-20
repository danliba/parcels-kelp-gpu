"""Write PROVENANCE.json for ~/data/golden/p0/{kelp,parcels}/ (P0-T6 run 3). Run via orchestra/bin/run-oracle python."""
import argparse, json, hashlib, sys, os, platform
import numpy as np, xarray, pandas, yaml
ap = argparse.ArgumentParser(); ap.add_argument("--kind", choices=["kelp", "parcels"], required=True); a = ap.parse_args()
G = "/home/danliba/data/golden/p0"; D = "/home/danliba/data/derived/p0"
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""): h.update(b)
    return h.hexdigest()
F = f"{D}/forcing/w10/PSY4V3R1_peru_1d_20131001_20131011_grid_"
inputs = [f"{D}/mesh/PSY4V3R1_peru_mesh_mask.nc", f"{D}/MANIFEST.sha256", f"{D}/PROVENANCE.json"] + \
         [f"{F}{k}.nc" for k in ("T", "U", "V", "W")]
inputs = [dict(path=p, sha256=sha(p)) for p in inputs]
common = dict(task="P0-T6 run 3", decisions="D-018 (dt 1200 s), D-019 (W from file), D-020/D-021 (release set, 4 h output), D-022 (delete on error)",
              window="W10: forcing records 0-10, 2013-10-01T12:00 .. 2013-10-11T12:00, real days, no looping",
              seed=20131001, dt_s=1200, output_interval_s=14400, integrator="RK4 (3-D)", inputs=inputs,
              release_set=dict(rule="oracle/golden_release_set.py; eligible cells 94944; 10k: 9000 main 300 m, 500 edge_surface 10 m, 500 edge_bottom D-10 m; "
                                    "short: 900/50/50; one rng default_rng(20131001): integers(cells), uniform(lon), uniform(lat)",
                               files={s: dict(release_set_txt=sha(f"{G}/{kind}/{s}/release_set.txt"), release_set_csv=sha(f"{G}/{kind}/{s}/release_set.csv"))
                                      for kind in [a.kind] for s in ("w10_10k", "short_1k_1d")}),
              env=dict(python=sys.version, platform=platform.platform(), numpy=np.__version__, xarray=xarray.__version__, pandas=pandas.__version__,
                       oracle_env="orchestra/bin/run-oracle (.pixi/envs/oracle)"),
              sets_of_output={"w10_10k": "10 days (240 h), 10000 particles", "short_1k_1d": "1 day (24 h), 1000 particles"},
              sanity={s: f"{G}/compare/sanity_{s}.json" for s in ("w10_10k", "short_1k_1d")})
if a.kind == "kelp":
    out = dict(common, code="KELP (CliDyn/kelp PR #6), commit e72e3b76f5463d13eb1ee9081c89236b6356ac91, kelp-tracker 1.1.0 in the oracle env",
               script="/mnt/t/Parcels-kelp/parcels-gpu/oracle/golden_kelp.py",
               commands=[f"orchestra/bin/run-oracle python /mnt/t/Parcels-kelp/parcels-gpu/oracle/golden_kelp.py --days {d} --out-dir {G}/kelp/{s} --release {G}/kelp/{s}/release_set.txt"
                         for s, d in (("w10_10k", 10), ("short_1k_1d", 1))],
               configs={s: yaml.safe_load(open(f"{G}/kelp/{s}/kelp_config.yaml")) for s in ("w10_10k", "short_1k_1d")},
               w_convention="KELP computes its own W from continuity (cgrid zps path); no W read from file",
               output_convention="kelp_traj.nc: first record = release + 4 h (no t=0 record); z positive down; status 1 alive; failure_reason tracked",
               kelp_output_freq=12)
else:
    out = dict(common, code="stock Parcels v4, commit 6befcc7005014dd9e97f438137d4ef71a8b4770a, parcels 4.0.4.dev7 in the oracle env",
               script="/mnt/t/Parcels-kelp/parcels-gpu/oracle/golden_parcels.py",
               commands=[f"orchestra/bin/run-oracle python /mnt/t/Parcels-kelp/parcels-gpu/oracle/golden_parcels.py --days {d} --out-dir {G}/parcels/{s} --release {G}/parcels/{s}/release_set.txt"
                         for s, d in (("w10_10k", 10), ("short_1k_1d", 1))] +
                        [f"orchestra/bin/run-oracle python /mnt/t/Parcels-kelp/parcels-gpu/oracle/golden_parcels_wcheck.py --release {G}/parcels/w10_10k/release_set.txt --out {G}/parcels/w_sign_check.json"],
               config=dict(setup="parcels.convert.nemo_to_sgrid(fields={U: vozocrtx, V: vomecrty, W: vovecrtz} with NaN->0, coords=glamf/gphif of the derived mesh) + FieldSet.from_sgrid_conventions; "
                                 "UV/UVW = CGrid_Velocity (auto), XLinear", kernels="AdvectionRK4_3D, DeleteOnError (recovery kernel, D-022)",
                           dt="1200 s", outputdt="14400 s", runtime="10 d / 1 d", mode="w", output_format="parquet (t seconds since release, z y x float32, particle_id)"),
               w_convention=json.load(open(f"{G}/parcels/w_sign_check.json")),
               deletion_summary={s: json.load(open(f"{G}/compare/sanity_{s}.json"))["parcels"]["deletions"] for s in ("w10_10k", "short_1k_1d")},
               output_convention="parcels_traj.parquet includes t = 0; a deleted particle has no records after its last 4 h output; parcels_deletions.csv has one row per deletion (id, time_s, status_code, type, last lon/lat/depth)")
json.dump(out, open(f"{G}/{a.kind}/PROVENANCE.json", "w"), indent=1, default=str)
print("written", f"{G}/{a.kind}/PROVENANCE.json")
