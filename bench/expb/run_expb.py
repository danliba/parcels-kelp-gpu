"""Exp B prototype run script (P6-B6p). Every command through orchestra/bin/run.

    run_expb.py check   <settings.toml>
    run_expb.py prepare <settings.toml> <new folder> [--days N]
    run_expb.py run     <prepared folder> --device cpu|cuda --days N [--out <new run folder>]

`run` takes the machine lock shared (and the gpu lock for cuda): do not wrap it in lock.py.
"""
import argparse
import contextlib
import datetime
import hashlib
import json
import logging
import os
import resource
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "orchestra" / "bin"))

import expb_lib as lib  # noqa: E402

CAUSES = {0: "alive", 1: "lethal_temperature", 2: "beached", 3: "left_domain"}
GOLDEN = (Path.home() / "data" / "golden", Path("/home/danliba/data/golden"))


def sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 22), b""):
            h.update(block)
    return h.hexdigest()


def new_folder(path) -> Path:
    """Create a folder that does not exist yet and is not under the golden data."""
    p = Path(path).resolve()
    for g in GOLDEN:
        if p == g.resolve() or g.resolve() in p.parents:
            raise lib.SettingsError(f"{p} is under the golden data: refused")
    if p.exists():
        raise lib.SettingsError(f"{p} exists already: give a new folder")
    p.mkdir(parents=True)
    return p


def git_commit() -> str:
    try:
        return subprocess.run(["git", "-C", str(HERE), "rev-parse", "HEAD"], capture_output=True, text=True,
                              timeout=60).stdout.strip()
    except OSError:
        return ""


def check(settings_path, out=print) -> int:
    s = lib.load_settings(settings_path)
    missing = lib.set_me_keys(s)
    if missing:
        out(f"REFUSED: {len(missing)} value(s) still SET_ME:")
        for k in missing:
            out(f"  {k}")
        out("(lines of a mode you do not use must be deleted, see the comments in expb.example.toml)")
    # the release area is reported even while other values are missing
    methods = []
    if s["release"].get("area") == "band" and s["release"].get("offshore_from") == lib.SET_ME:
        methods = [dict(s["release"], offshore_from=m) for m in lib.OFFSHORE_FROM]
    else:
        methods = [s["release"]]
    mesh = None
    inside = True
    for r in methods:
        try:
            area = lib.release_area({**s, "release": r})
        except lib.SettingsError as exc:
            out(f"release area not evaluated: {exc}")
            inside = False
            continue
        mesh = mesh or lib.Mesh(s["paths"]["mesh_path"])
        rep = lib.area_report(mesh, area)
        label = f" (offshore_from = {r.get('offshore_from')})" if area["area"] == "band" else ""
        out(f"release area{label}: {rep['wet_cells']} wet cells; inside the crop: {'yes' if rep['inside_crop'] else 'NO'}"
            f"{'' if rep['inside_crop'] else ' (' + '; '.join(rep['reasons']) + ')'}; "
            f"T points lon {rep['lon_range']}, lat {rep['lat_range']}")
        inside = inside and rep["inside_crop"] and rep["wet_cells"] > 0
    if missing:
        return 1
    try:
        v = lib.validate(s)
    except ValueError as exc:
        out(f"REFUSED: {exc}")
        return 1
    if not inside:
        out("REFUSED: the release area has no wet cell or does not lie inside the crop")
        return 1
    t = v["t_release_s"]
    days = lib.run_length_limit_days(t, v["file_times"])
    n_ps = lib.particle_steps(t, t.min() + days * lib.DAY_S, v["dt"], float(s["run"]["lifetime_days"]) * lib.DAY_S)
    out(f"OK: {t.size} larvae; clock origin {v['origin']} UTC; w_source = {lib.W_SOURCE}, w_surface = {lib.W_SURFACE}")
    out(f"longest run the forcing covers: --days {days} ({n_ps:.3e} particle-steps)")
    if lib.on_exhausted(s) == "cycle":
        out('on_exhausted = "cycle": the forcing is looped (FW3) and --days may be longer')
    for note in v["notes"]:
        out(f"NOTE: {note}")
    return 0


def prepare(settings_path, folder, days=None, out=print) -> int:
    lines = []
    if check(settings_path, out=lambda m: (lines.append(m), out(m))):
        return 1
    s = lib.load_settings(settings_path)
    v = lib.validate(s)
    t = v["t_release_s"]
    limit = lib.run_length_limit_days(t, v["file_times"])
    days = limit if days is None else int(days)
    cycle = lib.on_exhausted(s) == "cycle"
    if days < 1 or (days > limit and not cycle):
        raise lib.SettingsError(f"--days {days}: the forcing covers 1 .. {limit} days from the first release")
    lon, lat, z = lib.draw_positions(lib.Mesh(s["paths"]["mesh_path"]), v["area"], t.size, s["run"]["seed"])
    p = new_folder(folder)
    np.savez(p / "release.npz", lon=lon, lat=lat, z=z, t_release_s=t)
    (p / "run_config.toml").write_text(lib.config_text(s))
    shutil.copyfile(settings_path, p / "settings.toml")
    scenario = {"steps": int(days * lib.DAY_S) // v["dt"], "dt": float(v["dt"]), "biology": lib.biology_table(s),
                "file_times_s": v["file_times"].tolist(), "date_utc": v["origin"].isoformat(),
                "output_interval_s": float(s["run"]["output_interval_h"]) * 3600.0,
                "lifetime_s": float(s["run"]["lifetime_days"]) * lib.DAY_S, "forcing_stem": s["paths"]["forcing_stem"],
                "mesh_path": s["paths"]["mesh_path"]}
    if cycle:                                                        # "stop" (default): the file is as before
        scenario["on_exhausted"] = "cycle"
    (p / "scenario.json").write_text(json.dumps(scenario, indent=1))
    prov = {"made_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(), "script": "bench/expb/run_expb.py",
            "commit": git_commit(), "seed": s["run"]["seed"], "n_larvae": int(t.size),
            "settings_sha256": sha256(settings_path), "release_sha256": sha256(p / "release.npz"),
            "mesh_sha256": sha256(s["paths"]["mesh_path"]),
            "forcing": {k: s["paths"]["forcing_stem"] + k + ".nc" for k in "UVWT"}}
    (p / "PROVENANCE.json").write_text(json.dumps(prov, indent=1))
    out(f"prepared {p}: {t.size} larvae, {scenario['steps']} steps")
    return 0


def load_fieldset(stem, mesh_path):
    import parcels
    import xarray as xr

    def load(kind, var):
        da = xr.open_dataset(stem + kind + ".nc")[var]
        filled = da.fillna(0.0)
        filled.encoding["source"] = da.encoding["source"]          # the checkpoint's forcing identity of U, V, W
        return filled

    coords = xr.open_dataset(mesh_path)[["glamf", "gphif"]]
    ds = parcels.convert.nemo_to_sgrid(fields={"U": load("U", "vozocrtx"), "V": load("V", "vomecrty"),
                                               "W": load("W", "vovecrtz")}, coords=coords)
    return parcels.FieldSet.from_sgrid_conventions(ds)


def deaths_from_output(parquet, n: int) -> dict:
    """Larvae at their last output record: dead (bio_stage 0) per cause, "alive" (bio_stage > 0), of which
    "alive_of_which_beached" (bio_cause 2, BS9); "no_record" = never written."""
    import pyarrow.parquet as pq
    tab = pq.read_table(parquet, columns=["particle_id", "t", "bio_stage", "bio_cause"])
    pid = tab["particle_id"].to_numpy()
    order = np.lexsort((np.asarray(tab["t"].to_numpy(), np.float64), pid))
    pid = pid[order]
    stage, cause = tab["bio_stage"].to_numpy()[order], tab["bio_cause"].to_numpy()[order]
    last = np.append(pid[1:] != pid[:-1], True) if pid.size else np.zeros(0, bool)
    code = lib.death_code(stage[last], cause[last])
    out = {name: int((code == c).sum()) for c, name in CAUSES.items()}
    out["alive_of_which_beached"] = int(((stage[last] > 0) & (cause[last] == 2)).sum())
    out["no_record"] = int(n - last.sum())
    return out


@contextlib.contextmanager
def locks(device):
    from lock import held
    with held("machine", exclusive=False):
        if device == "cuda":
            with held("gpu"):
                yield
        else:
            yield


def run(folder, device, days, out_dir=None, out=print) -> int:
    prepared = Path(folder).resolve()
    sc = json.loads((prepared / "scenario.json").read_text())
    with np.load(prepared / "release.npz") as r:
        lon, lat, z, t = (np.array(r[k], np.float64) for k in ("lon", "lat", "z", "t_release_s"))
    t_end = t.min() + days * lib.DAY_S
    if days < 1 or (t_end > sc["file_times_s"][-1] and sc.get("on_exhausted", "stop") != "cycle"):
        raise lib.SettingsError(f"--days {days}: the forcing covers 1 .. {lib.run_length_limit_days(t, sc['file_times_s'])}")
    dest = new_folder(out_dir or prepared / f"run_{device}")
    shutil.copyfile(prepared / "release.npz", dest / "release.npz")
    shutil.copyfile(prepared / "scenario.json", dest / "scenario.json")
    shutil.copyfile(prepared / "run_config.toml", dest / "run_config.toml")
    if (prepared / "settings.toml").is_file():                        # report_proto.py draws the release area from it
        shutil.copyfile(prepared / "settings.toml", dest / "settings.toml")
    os.environ["PARCELS_KELP_CONFIG"] = str(dest / "run_config.toml")
    os.environ["PARCELS_KELP_DEVICE"] = device
    os.environ.pop("PARCELS_KELP_CAPACITY", None)

    with locks(device):
        t0 = time.perf_counter()
        import parcels
        import parcels.gpu.bio.interfaces as bi
        import parcels.kelp.io.interfaces as kio
        import parcels.kelp.run.interfaces as ri
        from parcels._logger import logger
        handler = logging.FileHandler(dest / "parcels.log")
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        try:
            fieldset = load_fieldset(sc["forcing_stem"], sc["mesh_path"])
            pset = parcels.ParticleSet(fieldset=fieldset, x=lon, y=lat, z=z,
                                       t=np.rint(t).astype(np.int64).astype("timedelta64[s]"))
            pfile = parcels.ParticleFile(dest / "traj.parquet", mode="w",
                                         outputdt=np.timedelta64(int(sc["output_interval_s"]), "s"))
            setup_s = time.perf_counter() - t0
            t1 = time.perf_counter()
            pset.execute([ri.AdvectionRK4_3D_KELP], runtime=np.timedelta64(int(days), "D"),
                         dt=np.timedelta64(int(sc["dt"]), "s"), output_file=pfile)
            wall = time.perf_counter() - t1
            kio.write_checkpoint(pset, dest / "checkpoint.npz", overwrite=True)
            counts = bi.kelp_biology_counts(pset)
            n_ps = lib.particle_steps(t, t_end, sc["dt"], sc["lifetime_s"])
            res = {"device": device, "days": int(days), "n_larvae": int(t.size), "commit": git_commit(),
                   "dt_s": sc["dt"], "t_run_start_s": float(t.min()), "t_run_end_s": float(t_end),
                   "setup_s": setup_s, "execute_wall_s": wall, "particle_steps": n_ps,
                   "particle_steps_per_s": n_ps / wall, "bio_nan_t_steps": int(counts.n_nan_t_steps)}
            if device == "cuda":
                import parcels.gpu.device.interfaces as di
                plan = di.kelp_device_plan(pset)
                mem = di.kelp_device_memory(pset)
                res["plan"] = {"capacity": plan.capacity, "bytes_per_slot": dict(plan.bytes_per_slot),
                               "total_bytes": plan.total_bytes, "ring_depth": plan.ring_depth}
                res["ledger"] = {"current_bytes": mem.current_bytes, "peak_bytes": mem.peak_bytes,
                                 "by_tag": dict(mem.by_tag)}
        finally:
            logger.removeHandler(handler)
            handler.close()
    res["deaths_by_cause"] = deaths_from_output(dest / "traj.parquet", t.size)
    res["host_peak_rss_mb"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
    (dest / "run.json").write_text(json.dumps(res, indent=1, default=int))
    out(json.dumps(res, indent=1, default=int))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="step", required=True)
    c = sub.add_parser("check")
    c.add_argument("settings")
    p = sub.add_parser("prepare")
    p.add_argument("settings")
    p.add_argument("folder")
    p.add_argument("--days", type=int)
    r = sub.add_parser("run")
    r.add_argument("folder")
    r.add_argument("--device", required=True, choices=["cpu", "cuda"])
    r.add_argument("--days", required=True, type=int)
    r.add_argument("--out")
    a = ap.parse_args(argv)
    try:
        if a.step == "check":
            return check(a.settings)
        if a.step == "prepare":
            return prepare(a.settings, a.folder, a.days)
        return run(a.folder, a.device, a.days, a.out)
    except lib.SettingsError as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
