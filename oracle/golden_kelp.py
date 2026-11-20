"""P0-T6 pure-KELP golden run (oracle env, KELP PR #6 commit e72e3b76). Config = the YAML written next to the output.

    orchestra/bin/run-oracle python /mnt/t/Parcels-kelp/parcels-gpu/oracle/golden_kelp.py --days 10 --out-dir <dir> --release <release_set.txt>
"""
import argparse, time, json, yaml
from pathlib import Path
import kelp
from kelp.core.config import load_config
from kelp.tracking import run_tracking

D = "/home/danliba/data/derived/p0"
ap = argparse.ArgumentParser()
ap.add_argument("--days", type=int, required=True); ap.add_argument("--out-dir", required=True)
ap.add_argument("--release", required=True); ap.add_argument("--seed", type=int, default=20131001)
a = ap.parse_args()
DT = 1200.0
cfg = {
    "mode": {"Fdrift2D": False, "Fdrift3D": True, "time_dir": 1.0, "track_failure_reason": True},
    "numerics": {"dt": DT, "integrator": "rk4", "uv_interp": "nemo_cgrid", "temporal_interp": True,
                 "output_freq": 12,  # 12 x 1200 s = 4 h (D-021)
                 },
    "mesh": {"type": "nemo", "nemo_grid": "cgrid", "meshpath": f"{D}/mesh/PSY4V3R1_peru_mesh_mask.nc"},
    "data": {"ncinput": f"{D}/forcing/w10/PSY4V3R1_peru_1d_20131001_20131011_grid_T.nc",
             "inicloud": a.release, "output_path": f"{a.out_dir}/kelp_traj.nc", "time_averaging": "instant"},
    "time": {"start_time_idx": 0, "n_steps": int(a.days * 86400 / DT), "on_exhausted": "stop"},
}
cfgp = Path(a.out_dir) / "kelp_config.yaml"
cfgp.write_text(yaml.safe_dump(cfg, sort_keys=False))
c = load_config(str(cfgp))
t0 = time.time()
run_tracking(c, verbose=True)
wall = time.time() - t0
json.dump({"wall_s": wall, "n_steps": cfg["time"]["n_steps"], "kelp_version": getattr(kelp, "__version__", None)},
          open(f"{a.out_dir}/kelp_runtime.json", "w"))
print("WALL_S", wall)
