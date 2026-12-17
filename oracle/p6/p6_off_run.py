"""P6-O2 F-OFF driver (MERGE_SPEC Phase 6 BS14 / VG5a / tolerances P6.G6.10), NOT golden, NOT frozen. One process = one segment.
Run from inside the detached worktree of main at 09df13ab (the build before Phase 6), through ITS orchestra/bin/run:

  cd ~/bench-runs/p6-o2/wt
  orchestra/bin/run python /home/danli/parcels-gpu/oracle/p6/p6_off_run.py --device cpu --tag S --out DIR --from-step 0 --to-step 72 --ckpt-out DIR/S_ckpt.npz

Same mechanics as tests/contract/runloop/scripts/ck13_driver.py (case w10k) of that worktree, with (a) the F-E coastal / edge starts of
~/data/golden/p2/kelp_edge/cases.npz appended to the W10 10k release set (ids 10000..10107, release at release_step * dt like
P3.G3.2b / F-E part 5), (b) PARCELS_KELP_DEVICE set by --device, (c) the DEFAULT run config of p2lib (mesh + continuity + fixw, written
explicitly), no [biology] table, (d) extra records: INFO lines (C6, device plan), the device plan and launched kernel names (GPU), peak RSS.
Outputs: <out>/<tag>_call0.parquet (outputdt 14400 s = every 12 steps), <tag>_s<step>.npz (state dump, bit-exact arrays), <tag>_ckpt.npz
(--ckpt-out), <tag>_info.json. The script asserts nothing about values; oracle/p6/p6_off_check.py does.
"""
import argparse
import json
import logging
import os
import resource
import subprocess
import sys
import tempfile
import time
from pathlib import Path

TOP = Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip())
sys.path.insert(0, str(TOP / "tests" / "contract" / "runloop"))
sys.path.insert(0, str(TOP / "tests" / "contract"))

import numpy as np  # noqa: E402

import _rl  # noqa: E402
import p2lib  # noqa: E402
import parcels  # noqa: E402
import parcels.kelp.io.interfaces as kio  # noqa: E402
import parcels.kelp.run.interfaces as ri  # noqa: E402

DT = 1200.0
OUTPUTDT = 14400.0


class Cap:
    def __init__(self):
        from parcels._logger import logger
        self.logger, self.lines = logger, []
        outer = self

        class H(logging.Handler):
            def emit(self, record):
                outer.lines.append(record.getMessage())
        self.h = H(level=logging.INFO)

    def __enter__(self):
        self.old = self.logger.level
        self.logger.addHandler(self.h)
        self.logger.setLevel(logging.INFO)
        return self

    def __exit__(self, *a):
        self.logger.removeHandler(self.h)
        self.logger.setLevel(self.old)


def release():
    rel = p2lib.release_set()
    ec = p2lib.edge_cases()
    rs = ec["release_step"]
    t_rel = np.where(rs >= 0, rs * DT, 0.0)
    lon = np.concatenate([rel[:, 0], ec["lon"][:, 0]])
    lat = np.concatenate([rel[:, 1], ec["lat"][:, 0]])
    z = np.concatenate([rel[:, 2], ec["z"][:, 0]])
    t = np.concatenate([np.zeros(len(rel)), t_rel])
    return lon, lat, z, t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", required=True, choices=["cpu", "cuda"])
    ap.add_argument("--tag", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--from-step", type=int, required=True)
    ap.add_argument("--to-step", type=int, required=True)
    ap.add_argument("--ckpt-in")
    ap.add_argument("--ckpt-out")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    assert os.path.realpath(parcels.__file__).startswith(str(TOP.resolve()) + "/src/"), parcels.__file__
    t0 = time.time()
    info = dict(tag=a.tag, device=a.device, from_step=a.from_step, to_step=a.to_step,
                head=subprocess.run(["git", "rev-parse", "HEAD"], cwd=TOP, capture_output=True, text=True).stdout.strip(),
                parcels_file=os.path.realpath(parcels.__file__))
    os.environ.pop("PARCELS_KELP_CAPACITY", None)
    os.environ["PARCELS_KELP_DEVICE"] = a.device
    fs = p2lib.make_fieldset()
    with tempfile.TemporaryDirectory() as tmp, Cap() as cap:
        cfg = p2lib.default_config(Path(tmp))
        info["config_text"] = Path(cfg).read_text()
        with p2lib.kelp_env(config=cfg):
            if a.ckpt_in:
                pset = kio.resume_from_checkpoint(fs, parcels.Particle, a.ckpt_in)
            else:
                lon, lat, z, t = release()
                info["n_particles"] = int(len(lon))
                pset = parcels.ParticleSet(fieldset=fs, x=lon, y=lat, z=z, t=np.asarray(t, np.float64).astype("timedelta64[s]"))
            pf = parcels.ParticleFile(out / f"{a.tag}_call0.parquet", outputdt=OUTPUTDT, mode="w")
            _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP], a.to_step - a.from_step, output_file=pf)
            _rl.save_dump(pset, out / f"{a.tag}_s{a.to_step}.npz")
            if a.ckpt_out:
                kio.write_checkpoint(pset, a.ckpt_out, overwrite=True)
            if a.device == "cuda":
                import parcels.gpu.device.interfaces as di
                plan = di.kelp_device_plan(pset)
                info["plan"] = dict(capacity=plan.capacity, capacity_source=plan.capacity_source, ring_depth=plan.ring_depth,
                                    bytes_per_slot=dict(plan.bytes_per_slot), bytes_per_slot_sum=int(sum(plan.bytes_per_slot.values())),
                                    reserved_per_slot=dict(plan.reserved_per_slot),
                                    reserved_sum=int(sum(plan.reserved_per_slot.values())), tracers=list(plan.tracers),
                                    soa_bytes=plan.soa_bytes, index_bytes=plan.index_bytes, staging_bytes=plan.staging_bytes,
                                    record_bytes=plan.record_bytes, ring_bytes=plan.ring_bytes, static_bytes=dict(plan.static_bytes),
                                    total_bytes=plan.total_bytes, budget_bytes=plan.budget_bytes, device_name=plan.device_name,
                                    device_total_bytes=plan.device_total_bytes)
                ls = di.kelp_launch_stats(pset)
                names = {}
                for row in ls.launches:
                    names[row[0]] = names.get(row[0], 0) + 1
                info["launch_counts_by_kernel"] = names
                info["launch_kernel_names_in_order_of_first_launch"] = list(names)
                info["jit_kernel_signatures"] = sorted(ls.jit_s)
                gpu = vars(pset)["_kelp"].gpu
                info["kernel_names_table"] = dict(gpu._names)
    info["log_lines"] = cap.lines
    info["wall_s"] = round(time.time() - t0, 1)
    info["peak_rss_mb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0, 1)
    (out / f"{a.tag}_info.json").write_text(json.dumps(info, indent=1, default=str))
    print(json.dumps({k: info[k] for k in ("tag", "device", "wall_s", "peak_rss_mb")}))


if __name__ == "__main__":
    main()
