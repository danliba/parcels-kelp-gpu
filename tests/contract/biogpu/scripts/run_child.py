"""Child driver of the biogpu suite (G6.10 biology off, G6.7 restart / permuted rerun). DRAFT (P6-T2c), not frozen.

One process = one segment, as oracle/p6/p6_off_run.py (the script that made F-OFF; same mechanics: p2lib.make_fieldset,
p2lib.default_config written explicitly, `_rl.run_steps`, `_rl.save_dump`, `kio.write_checkpoint`, ParticleFile with
outputdt 14400 s, INFO capture, device plan and launch counts on the GPU). The differences are the release table, which
is READ from the fixture (`--release release.npz`: lon, lat, z, t_release_s float64 arrays in id order), so that the
F-OFF starting set (VG5a (c): W10 10k + F-E starts + coastal arrivals) is defined once, by the fixture, and the optional
`--biology-json` file (G6.7: the [biology] table, written into the config; absent = biology off, G6.10).
`--scenario scenario.json` (G6.7, P6-T2x): the prototype's forcing (forcing_stem + U / V / W .nc and mesh_path, built as
p2lib.make_fieldset builds W10's, land filled with 0.0), continuity + fixw, on_exhausted "stop", lifetime_s, dt and output
interval are the fixture's; without it (G6.10, the run-path suites) nothing changes: the W10 fieldset, the default config.
Called through orchestra/bin/run by tests/contract/biogpu/_bglib.py; never started by check.py (MP3).

Outputs in --out: <tag>_call0.parquet, <tag>_s<to_step>.npz (bit-exact state dump), <tag>_ckpt.npz (--ckpt-out),
<tag>_info.json. With --release-permutation SEED the release rows are shuffled (slot-permuted rerun, G6.7); ids stay.
Asserts nothing about values.
"""
import argparse
import json
import logging
import os
import resource
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOP = HERE.parents[3]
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


def write_biology_config(path: Path, table: dict) -> None:
    """The default config of p2lib plus a [biology] table (TOML written by hand: strings quoted, lists as arrays)."""
    def val(v):
        if isinstance(v, bool):
            return str(v).lower()
        if isinstance(v, str):
            return json.dumps(v)
        if isinstance(v, (list, tuple)):
            return "[" + ", ".join(val(x) for x in v) + "]"
        if isinstance(v, float) and v in (float("inf"), float("-inf")):
            return "inf" if v > 0 else "-inf"
        return repr(v)
    with open(path, "a") as f:
        f.write("\n[biology]\n")
        for k, v in table.items():
            if v is not None:
                f.write(f"{k} = {val(v)}\n")


def prototype_fieldset(stem: str, mesh_path: str):
    """The fieldset of F-PROTO's forcing files, built as p2lib.make_fieldset builds W10's; the encoding source is kept
    so that the checkpoint records the identity of U, V, W."""
    import xarray as xr

    def load(kind, var):
        da = xr.open_dataset(stem + kind + ".nc")[var]
        filled = da.fillna(0.0)
        filled.encoding["source"] = da.encoding["source"]
        return filled

    coords = xr.open_dataset(mesh_path)[["glamf", "gphif"]]
    ds = parcels.convert.nemo_to_sgrid(
        fields={"U": load("U", "vozocrtx"), "V": load("V", "vomecrty"), "W": load("W", "vovecrtz")}, coords=coords)
    return parcels.FieldSet.from_sgrid_conventions(ds)


def prototype_config(path: Path, sc: dict) -> Path:
    """mesh_path, continuity + fixw, on_exhausted and the prototype's built-in lifetime (BL1)."""
    cfg = p2lib.write_config(path, mesh_path=sc["mesh_path"], w_source="continuity", w_surface="fixw", on_exhausted="stop")
    with open(cfg, "a") as f:
        f.write(f"lifetime_s = {float(sc['lifetime_s'])!r}\n")
    return cfg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", required=True, choices=["cpu", "cuda"])
    ap.add_argument("--tag", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--from-step", type=int, required=True)
    ap.add_argument("--to-step", type=int, required=True)
    ap.add_argument("--release")
    ap.add_argument("--release-permutation", type=int)
    ap.add_argument("--biology-json")
    ap.add_argument("--scenario")
    ap.add_argument("--ckpt-in")
    ap.add_argument("--ckpt-out")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    assert os.path.realpath(parcels.__file__).startswith(str(TOP.resolve()) + "/src/"), parcels.__file__
    t0 = time.time()
    info = dict(tag=a.tag, device=a.device, from_step=a.from_step, to_step=a.to_step, parcels_file=os.path.realpath(parcels.__file__))
    os.environ.pop("PARCELS_KELP_CAPACITY", None)
    os.environ["PARCELS_KELP_DEVICE"] = a.device
    sc = json.loads(Path(a.scenario).read_text()) if a.scenario else None
    fs = p2lib.make_fieldset() if sc is None else prototype_fieldset(sc["forcing_stem"], sc["mesh_path"])
    dt, outputdt = (DT, OUTPUTDT) if sc is None else (float(sc["dt"]), float(sc["output_interval_s"]))
    with tempfile.TemporaryDirectory() as tmp, Cap() as cap:
        cfg = p2lib.default_config(Path(tmp)) if sc is None else prototype_config(Path(tmp) / "prototype.toml", sc)
        if a.biology_json:
            write_biology_config(Path(cfg), json.loads(Path(a.biology_json).read_text()))
        info["config_text"] = Path(cfg).read_text()
        with p2lib.kelp_env(config=cfg):
            if a.ckpt_in:
                pset = kio.resume_from_checkpoint(fs, parcels.Particle, a.ckpt_in)
            else:
                with np.load(a.release) as r:
                    lon, lat, z, t = (np.array(r[k], np.float64) for k in ("lon", "lat", "z", "t_release_s"))
                ids = np.arange(len(lon), dtype=np.int64)
                if a.release_permutation is not None:
                    perm = np.random.default_rng(a.release_permutation).permutation(len(lon))
                    lon, lat, z, t, ids = lon[perm], lat[perm], z[perm], t[perm], ids[perm]
                    info["release_perm"] = perm.tolist()        # new particle_id k is release row perm[k]
                info["n_particles"] = int(len(lon))
                pset = parcels.ParticleSet(fieldset=fs, x=lon, y=lat, z=z, t=t.astype("timedelta64[s]"))
            pf = parcels.ParticleFile(out / f"{a.tag}_call0.parquet", outputdt=outputdt, mode="w")
            _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP], a.to_step - a.from_step, dt=dt, output_file=pf)
            dump = _rl.state_dump(pset)
            import parcels.gpu.bio.interfaces as bi
            state = bi.kelp_biology_state(pset)                       # None without biology (BS14 (3)); a stub before BUILD
            info["biology_state_is_none"] = state is None
            info["biology_settings_is_none"] = bi.kelp_biology_settings(pset) is None
            if state is not None:
                for f in ("bio_stage", "bio_cause", "bio_age_steps", "bio_stage_steps", "bio_length", "bio_out_steps", "bio_temperature"):
                    dump[f"bio__{f}"] = np.array(getattr(state, f))
                c = bi.kelp_biology_counts(pset)
                info["biology_counts"] = dict(n_nan_t_steps=c.n_nan_t_steps)
            np.savez(str(out / f"{a.tag}_s{a.to_step}.npz"), **dump)
            if a.ckpt_out:
                kio.write_checkpoint(pset, a.ckpt_out, overwrite=True)
            if a.device == "cuda":
                import parcels.gpu.device.interfaces as di
                plan = di.kelp_device_plan(pset)
                info["plan"] = dict(capacity=plan.capacity, bytes_per_slot=dict(plan.bytes_per_slot),
                                    bytes_per_slot_sum=int(sum(plan.bytes_per_slot.values())),
                                    reserved_per_slot=dict(plan.reserved_per_slot),
                                    reserved_sum=int(sum(plan.reserved_per_slot.values())), tracers=list(plan.tracers),
                                    soa_bytes=plan.soa_bytes, index_bytes=plan.index_bytes, staging_bytes=plan.staging_bytes,
                                    record_bytes=plan.record_bytes, ring_bytes=plan.ring_bytes, total_bytes=plan.total_bytes)
                ls = di.kelp_launch_stats(pset)
                names = {}
                for row in ls.launches:
                    names[row[0]] = names.get(row[0], 0) + 1
                info["launch_counts_by_kernel"] = names
                info["launch_kernel_names_in_order_of_first_launch"] = list(names)
                mem = di.kelp_device_memory(pset)
                info["ledger"] = dict(peak_bytes=int(mem.peak_bytes), current_bytes=int(mem.current_bytes),
                                      by_tag={k: int(v) for k, v in dict(mem.by_tag).items()})
    info["log_lines"] = cap.lines
    info["wall_s"] = round(time.time() - t0, 1)
    info["peak_rss_mb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0, 1)
    (out / f"{a.tag}_info.json").write_text(json.dumps(info, indent=1, default=str))
    print(json.dumps({k: info[k] for k in ("tag", "device", "wall_s", "peak_rss_mb")}))


if __name__ == "__main__":
    main()
