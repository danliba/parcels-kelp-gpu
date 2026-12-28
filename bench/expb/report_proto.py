"""Exp B prototype report, G1 / G2 (D-316). Values and figures only, no judgement.

    report_proto.py --g1 <run folder> --g2 <run folder> --out <report folder>

A "run folder" is the folder `run_expb.py run` wrote (<prepared>/run_cpu or run_cuda). Every number uses rows with
0 <= age <= 20 days (age = t - t_release) only. Deaths are counted by bio_stage = 0, never by bio_cause alone (BS9).

Memory: each run is held as dense (output time, larva) arrays of one column each, read from the parquet file in
batches; there is no sort and no copy of the whole table. About 23 bytes per larva and output time and per run.
"""
import argparse
import datetime
import resource
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import expb_lib as lib  # noqa: E402
import report_g1g2  # noqa: E402

DAYS = 20
MAP_DAYS = (5, 10, 20)
FIELDS = ("x", "y", "z", "bio_stage", "bio_cause", "bio_length_mm", "bio_temperature")
BATCH = 500_000
STAGES = {0: "dead", 1: "egg", 2: "yolk_sac", 3: "feeding"}
CASES = ("coast", "sea_floor", "surface")


def load(folder) -> dict:
    """data[name][k, particle_id] = the row at age k output intervals; present[k, particle_id] = there is such a row."""
    import json

    import pyarrow.parquet as pq
    folder = Path(folder)
    with np.load(folder / "release.npz") as r:
        rel = {k: np.array(r[k], np.float64) for k in ("lon", "lat", "z", "t_release_s")}
    scen = json.loads((folder / "scenario.json").read_text())
    meta = json.loads((folder / "run.json").read_text()) if (folder / "run.json").is_file() else {}
    interval = float(scen["output_interval_s"])
    k_last = round(DAYS * lib.DAY_S / interval)
    if k_last * interval != DAYS * lib.DAY_S or any(d * lib.DAY_S % interval for d in MAP_DAYS):
        raise ValueError(f"output interval {interval} s: days {MAP_DAYS} are not output ages")
    n = rel["lon"].size
    pf = pq.ParquetFile(folder / "traj.parquet")
    schema = pf.schema_arrow
    if not str(schema.field("t").type).startswith(("double", "float", "int")):
        raise ValueError("t column: expected seconds since record 0")
    data = {c: np.zeros((k_last + 1, n), schema.field(c).type.to_pandas_dtype()) for c in FIELDS}
    present = np.zeros((k_last + 1, n), bool)
    n_rows = 0
    for batch in pf.iter_batches(batch_size=BATCH, columns=["particle_id", "t", *FIELDS]):
        col = {name: batch.column(name).to_numpy(zero_copy_only=False) for name in ("particle_id", "t")}
        pid = col["particle_id"]
        age = col["t"] - rel["t_release_s"][pid]
        keep = (age >= 0) & (age <= DAYS * lib.DAY_S)
        k = age[keep] / interval
        if np.any(k != np.rint(k)):
            raise ValueError("a row's age is not a multiple of the output interval")
        k, pid = k.astype(np.int64), pid[keep]
        present[k, pid] = True
        n_rows += k.size
        for c in FIELDS:
            data[c][k, pid] = batch.column(c).to_numpy(zero_copy_only=False)[keep]
    if n_rows != int(present.sum()):
        raise ValueError("two rows with the same particle_id and t")
    settings = next((p for p in (folder / "settings.toml", folder.parent / "settings.toml") if p.is_file()), None)
    return {"folder": folder.resolve(), "release": rel, "scenario": scen, "run": meta, "data": data, "present": present,
            "interval": interval, "n": n, "n_rows": n_rows, "settings": settings, "gpu_mib": gpu_peak_mib(folder)}


def gpu_peak_mib(folder):
    p = Path(folder) / "gpu_memory.csv"
    if not p.is_file():
        return None
    values = [int(line) for line in p.read_text().split() if line.strip()]
    return max(values) if values else None


def _bits(a):
    return a.view(f"u{a.dtype.itemsize}")


def identity(a, b) -> dict:
    """Rows matched by (particle_id, t); x, y, z compared bit for bit, no tolerance."""
    out = {"release_equal": all(a["release"][k].shape == b["release"][k].shape
                                and np.array_equal(_bits(a["release"][k]), _bits(b["release"][k]))
                                for k in ("lon", "lat", "z", "t_release_s")),
           "n_g1": a["n"], "n_g2": b["n"], "rows_g1": a["n_rows"], "rows_g2": b["n_rows"]}
    if a["n"] != b["n"] or a["interval"] != b["interval"] or not np.array_equal(a["release"]["t_release_s"],
                                                                                b["release"]["t_release_s"]):
        out.update(comparable=False, identical=False)
        return out
    differs = np.zeros(a["n"], bool)
    only_a = only_b = rows = 0
    first_age = first_t = None
    max_h = max_v = 0.0
    for k in range(a["present"].shape[0]):
        pa, pb = a["present"][k], b["present"][k]
        only_a += int((pa & ~pb).sum())
        only_b += int((pb & ~pa).sum())
        diff = np.zeros(a["n"], bool)
        for c in ("x", "y", "z"):
            u, v = a["data"][c][k], b["data"][c][k]
            diff |= u.view(f"u{u.dtype.itemsize}") != v.view(f"u{v.dtype.itemsize}")
        diff &= pa & pb
        ids = np.flatnonzero(diff)
        if not ids.size:
            continue
        differs[ids] = True
        rows += ids.size
        age = k * a["interval"]
        t = float(a["release"]["t_release_s"][ids].min()) + age
        first_age = age if first_age is None else first_age
        first_t = t if first_t is None else min(first_t, t)
        h = lib.great_circle_m(*(r["data"][c][k][ids].astype(np.float64) for r in (a, b) for c in ("x", "y")))
        dz = np.abs(a["data"]["z"][k][ids].astype(np.float64) - b["data"]["z"][k][ids])
        max_h, max_v = max(max_h, float(np.max(h))), max(max_v, float(dz.max()))
    out.update(comparable=True, only_g1=only_a, only_g2=only_b, rows_differ=int(rows), larvae_differ=int(differs.sum()),
               first_t_s=first_t, first_age_s=first_age, max_horizontal_m=max_h, max_vertical_m=max_v,
               identical=out["release_equal"] and only_a == 0 and only_b == 0 and rows == 0)
    return out


def quantities(run, grid, mesh) -> dict:
    """Per-larva arrays (length n)."""
    d, present, rel, n = run["data"], run["present"], run["release"], run["n"]
    k_last = present.shape[0] - 1
    stage, cause = np.full(n, -1, np.int64), np.zeros(n, np.int64)     # at the last row up to day 20; -1 = no row
    beached = np.zeros(n, bool)
    flags = {c: np.zeros(n, bool) for c in CASES}
    prev_lon, prev_lat = rel["lon"].copy(), rel["lat"].copy()
    travel_m = np.zeros(n)
    for k in range(k_last + 1):
        m = present[k]
        stage[m], cause[m] = d["bio_stage"][k][m], d["bio_cause"][k][m]
        beached |= m & (d["bio_cause"][k] == 2)
        if k == 0:
            continue
        ids = np.flatnonzero(m)
        x, y = d["x"][k][ids].astype(np.float64), d["y"][k][ids].astype(np.float64)
        travel_m[ids] += lib.great_circle_m(prev_lon[ids], prev_lat[ids], x, y)
        prev_lon[ids], prev_lat[ids] = x, y
        living = np.flatnonzero(m & (d["bio_stage"][k] > 0))
        found = report_g1g2.boundary_cases(grid, d["x"][k][living], d["y"][k][living], d["z"][k][living],
                                           d["bio_temperature"][k][living])
        for c in CASES:
            flags[c][living[found[c]]] = True

    at20 = present[k_last].copy()
    stage20 = np.where(at20, d["bio_stage"][k_last], -1).astype(np.int64)
    x20, y20 = d["x"][k_last].astype(np.float64), d["y"][k_last].astype(np.float64)
    living20 = stage20 > 0
    straight, coast = np.full(n, np.nan), np.full(n, np.nan)
    straight[living20] = lib.great_circle_m(rel["lon"][living20], rel["lat"][living20], x20[living20], y20[living20])
    coast[living20] = lib.offshore_distance_m(mesh, x20[living20], y20[living20], "nearest_land")
    return {
        "stage": stage, "cause": lib.death_code(stage, cause), "dead": stage == 0, "beached": beached, "flags": flags,
        "at20": at20, "stage20": stage20, "living20": living20,
        "length20": np.where(living20, d["bio_length_mm"][k_last], np.nan).astype(np.float64),
        "travel_km": np.where(living20, travel_m / 1000.0, np.nan), "straight_km": straight / 1000.0,
        "coast_km": coast / 1000.0,
    }


def cohorts(run) -> list:
    """[(release date text, larva mask)] and the last entry ("all", every larva)."""
    origin = datetime.datetime.fromisoformat(run["scenario"]["date_utc"])
    t = run["release"]["t_release_s"]
    out = {}
    for v in np.unique(t):
        day = (origin + datetime.timedelta(seconds=float(v))).date().isoformat()
        out[day] = out.get(day, np.zeros(t.size, bool)) | (t == v)
    return [*out.items(), ("all", np.ones(t.size, bool))]


def _table(head, rows) -> list:
    return report_g1g2._table(head, rows) + [""]


def _count(k, n) -> str:
    return f"{int(k)} ({100.0 * k / n:.3f} %)" if n else "-"


def _stats(x, percentiles, low=True) -> list:
    """(min), percentiles, max of the finite values as text."""
    x = x[np.isfinite(x)]
    width = len(percentiles) + 1 + int(low)
    if not x.size:
        return ["-"] * width
    return [f"{v:.3f}" for v in [*([x.min()] if low else []), *np.percentile(x, percentiles), x.max()]]


def release_outline(run, mesh):
    """Mask of the T points inside the release area of the run's settings; None without settings."""
    if run["settings"] is None:
        return None
    a = lib.release_area(lib.load_settings(run["settings"]))
    return lib.in_area(mesh, a, mesh.glamt.ravel(), mesh.gphit.ravel()).reshape(mesh.glamt.shape)


def _draw(ax, mesh, run, q, k, mask, outline, norm):
    """Larvae per grid cell (living, with a row at age index k) over land and the release area."""
    fx, fy = mesh.glamu[0, :], mesh.gphiv[:, 0]
    xe = np.concatenate([[fx[0] - (fx[1] - fx[0])], fx])
    ye = np.concatenate([[fy[0] - (fy[1] - fy[0])], fy])
    m = mask & run["present"][k] & (run["data"]["bio_stage"][k] > 0)
    h = np.histogram2d(run["data"]["y"][k][m], run["data"]["x"][k][m], bins=(ye, xe))[0]
    ax.pcolormesh(xe, ye, np.where(mesh.land, 1.0, np.nan), cmap="Greys", vmin=0.0, vmax=2.0)
    image = ax.pcolormesh(xe, ye, np.ma.masked_equal(h, 0.0), norm=norm)
    if outline is not None:
        ax.contour(mesh.glamt, mesh.gphit, outline.astype(float), levels=[0.5], colors="red", linewidths=0.8)
    else:
        step = max(1, run["n"] // 5000)
        ax.plot(run["release"]["lon"][::step], run["release"]["lat"][::step], ".", color="red", ms=0.5)
    ax.set_aspect(1.0 / np.cos(np.radians(float(np.mean(fy)))))
    return image, int(h.sum()), float(h.max())


def map_limits(run, margin=1.0) -> tuple:
    """(west, east, south, north): every release point and every living position at the map ages, plus a margin."""
    lon, lat = [run["release"]["lon"]], [run["release"]["lat"]]
    for day in MAP_DAYS:
        k = round(day * lib.DAY_S / run["interval"])
        m = run["present"][k] & (run["data"]["bio_stage"][k] > 0)
        lon.append(run["data"]["x"][k][m])
        lat.append(run["data"]["y"][k][m])
    return (min(v.min() for v in lon if v.size) - margin, max(v.max() for v in lon if v.size) + margin,
            min(v.min() for v in lat if v.size) - margin, max(v.max() for v in lat if v.size) + margin)


def maps(runs, qs, mesh, out: Path) -> list:
    """runs: {tag: run}; one set of maps per entry."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LogNorm
    names = []
    boxes = [map_limits(r) for r in runs.values()]                     # one view for every panel
    west, east, south, north = (f(b[i] for b in boxes) for i, f in enumerate((min, max, min, max)))
    for tag, run in runs.items():
        outline = release_outline(run, mesh)
        everyone = np.ones(run["n"], bool)
        index = {day: round(day * lib.DAY_S / run["interval"]) for day in MAP_DAYS}

        def save(fig, name):
            for ax in fig.axes:
                if ax.get_label() != "<colorbar>":
                    ax.set_xlim(west, east)
                    ax.set_ylim(south, north)
            fig.savefig(out / name, dpi=130, bbox_inches="tight")
            plt.close(fig)
            names.append(name)

        fig, axes = plt.subplots(1, len(MAP_DAYS), figsize=(16, 5), layout="constrained")
        top = max(2.0, *(_draw(a, mesh, run, qs[tag], index[d], everyone, outline, LogNorm(1, 10))[2]
                         for a, d in zip(axes, MAP_DAYS)))
        for ax, day in zip(axes, MAP_DAYS):
            ax.clear()
            image, shown, _ = _draw(ax, mesh, run, qs[tag], index[day], everyone, outline, LogNorm(1, top))
            ax.set_title(f"{tag}: age {day} d, {shown} living larvae")
        fig.colorbar(image, ax=list(axes), label="larvae per grid cell", shrink=0.8)
        save(fig, f"map_ages_{tag}.png")

        days = cohorts(run)[:-1]
        cols = 4
        rows = -(-len(days) // cols)
        fig, axes = plt.subplots(rows, cols, figsize=(4 * cols, 3.8 * rows), layout="constrained", squeeze=False)
        top = max(2.0, *(_draw(a, mesh, run, qs[tag], index[DAYS], m, outline, LogNorm(1, 10))[2]
                         for a, (_, m) in zip(axes.ravel(), days)))
        for ax in axes.ravel():
            ax.clear()
        for ax, (label, mask) in zip(axes.ravel(), days):
            image, shown, _ = _draw(ax, mesh, run, qs[tag], index[DAYS], mask, outline, LogNorm(1, top))
            ax.set_title(f"{tag}: released {label[5:]}, day {DAYS}, n = {shown}", fontsize=10)
        for ax in axes.ravel()[len(days):]:
            ax.axis("off")
        fig.colorbar(image, ax=list(axes.ravel()), label="larvae per grid cell", shrink=0.6)
        save(fig, f"map_day{DAYS}_by_release_{tag}.png")
    return names


def identity_section(ident, run) -> list:
    md = ["## Identity check: G1 and G2 trajectories", "",
          "Rows matched by (particle_id, t), ages 0 to 20 days; x, y, z compared bit for bit. No tolerance.", ""]
    if ident["identical"]:
        md += ["**G1 and G2 trajectories are IDENTICAL.**", ""]
    else:
        md += ["**G1 and G2 trajectories DIFFER.**", ""]
    keys = ["release_equal", "n_g1", "n_g2", "rows_g1", "rows_g2"]
    if ident["comparable"]:
        keys += ["only_g1", "only_g2", "rows_differ", "larvae_differ"]
    else:
        md += ["The two runs do not have the same larvae, release times or output interval: rows were not compared.", ""]
    label = {"release_equal": "release sets equal bit for bit", "n_g1": "larvae G1", "n_g2": "larvae G2",
             "rows_g1": "rows G1", "rows_g2": "rows G2", "only_g1": "rows in G1 only", "only_g2": "rows in G2 only",
             "rows_differ": "rows in both whose x, y or z differ", "larvae_differ": "larvae with such a row"}
    rows = [[label[k], ident[k]] for k in keys]
    if ident.get("rows_differ"):
        origin = datetime.datetime.fromisoformat(run["scenario"]["date_utc"])
        first = origin + datetime.timedelta(seconds=ident["first_t_s"])
        rows += [["first differing row (UTC)", first.strftime("%Y-%m-%d %H:%M")],
                 ["youngest age with a difference (days)", f"{ident['first_age_s'] / lib.DAY_S:.3f}"],
                 ["largest horizontal distance (m)", f"{ident['max_horizontal_m']:.6g}"],
                 ["largest depth difference (m)", f"{ident['max_vertical_m']:.6g}"]]
    return md + _table(["quantity", "value"], rows)


def report(g1, g2, out_dir, grid=None, mesh=None, out=print) -> Path:
    runs = {"G1": load(g1), "G2": load(g2)}
    mesh_path = runs["G1"]["scenario"].get("mesh_path")
    grid = report_g1g2.load_grid(mesh_path) if grid is None else grid
    mesh = lib.Mesh(mesh_path) if mesh is None else mesh
    dest = Path(out_dir)
    dest.mkdir(parents=True, exist_ok=True)
    ident = identity(runs["G1"], runs["G2"])
    qs = {k: quantities(r, grid, mesh) for k, r in runs.items()}
    missing = {k: int((~q["at20"]).sum()) for k, q in qs.items()}

    md = ["# Exp B prototype report: G1 and G2, passive larvae", "", "Values only.", ""]
    md += [f"- {k}: {r['folder']}" for k, r in runs.items()] + [""]
    md += identity_section(ident, runs["G1"])
    md += ["## Larvae without a row at exactly day 20", "",
           f"Living or dead, t = t_release + {DAYS} days; expected 0. No row older than {DAYS} days is used anywhere.", ""]
    md += _table(["G1", "G2"], [[missing["G1"], missing["G2"]]])

    def per_release(title, note, head, row):
        lines = [f"## {title}", ""] + ([note, ""] if note else [])
        for tag, run in runs.items():
            q = qs[tag]
            lines += [f"### {tag}", ""]
            lines += _table(["release day", *head], [[day, *row(q, m)] for day, m in cohorts(run)])
        return lines

    md += per_release(
        "Dead by day 20, by cause",
        "Dead = bio_stage 0 at the larva's last row up to day 20. A larva that left the domain is one with bio_stage 0 and\n"
        "bio_cause 3 (the fork marks a larva that leaves the crop as dead with that cause); it is counted here separately\n"
        "from lethal temperature and is included in the dead total. Percent of the larvae released that day.",
        ["released", "dead", "lethal temperature", "left the domain", "other cause"],
        lambda q, m: [int(m.sum()), _count(q["dead"][m].sum(), m.sum()),
                      *(_count((q["cause"][m] == c).sum(), m.sum()) for c in (1, 3)),
                      _count((q["dead"][m] & ~np.isin(q["cause"][m], (1, 3))).sum(), m.sum())])
    md += per_release(
        "Beached",
        "bio_cause 2 in any row up to day 20 (recorded, not a death in these runs). A later death overwrites the mark, so a\n"
        "larva beached and dead between two output rows is not seen.",
        ["released", "beached", "of which dead at day 20"],
        lambda q, m: [int(m.sum()), _count(q["beached"][m].sum(), m.sum()), int((q["beached"] & q["dead"])[m].sum())])
    md += per_release(
        "Length at day 20 (mm), living larvae", "Eggs have length 0.",
        ["n", "min", "5 %", "median", "95 %", "max"],
        lambda q, m: [int(q["living20"][m].sum()), *_stats(q["length20"][m], [5, 50, 95])])
    md += per_release(
        "Stage at day 20 (larvae)", None, [*STAGES.values(), "no row at day 20"],
        lambda q, m: [*(int((q["stage20"][m] == c).sum()) for c in STAGES), int((~q["at20"])[m].sum())])
    for key, title in (("travel_km", "Distance travelled to day 20 (km), living larvae"),
                       ("straight_km", "Straight-line distance, release to day 20 (km), living larvae")):
        note = ("Sum of the great-circle distances between successive 6-hourly rows, release to day 20. This is a LOWER\n"
                "BOUND of the true path. Horizontal only." if key == "travel_km" else "Great circle, horizontal only.")
        md += per_release(title, note, ["n", "5 %", "median", "95 %", "max"],
                          lambda q, m, key=key: [int(q["living20"][m].sum()), *_stats(q[key][m], [5, 50, 95], low=False)])
    for factor, unit in ((1.0, "km"), (lib.NM_M / 1000.0, "nautical miles")):
        md += per_release(
            f"Distance from the coast at day 20 ({unit}), living larvae",
            'Shortest great-circle distance to a land T point ("nearest_land").', ["n", "min", "5 %", "median", "95 %", "max"],
            lambda q, m, f=factor: [int(q["living20"][m].sum()), *_stats(q["coast_km"][m] / f, [5, 50, 95])])
    md += per_release(
        "Larvae at boundaries up to day 20 (MERGE_SPEC TS4)",
        "Distinct larvae with at least one living 6-hourly row in the case: coast = no temperature and a land column in the\n"
        "stencil (next to land); sea_floor = no temperature and no land column; surface = above the first T level\n"
        "(temperature is finite there). LOWER BOUNDS: rows are 6-hourly. bio_nan_t_steps (run table) is the exact count of\n"
        "larva-steps without a temperature over the whole run.",
        ["released", "coast", "sea floor", "surface"],
        lambda q, m: [int(m.sum()), *(_count(q["flags"][c][m].sum(), m.sum()) for c in CASES)])

    md += ["## Run time and memory (run.json; gpu_memory.csv = peak of nvidia-smi)", ""]
    get = {
        "device": lambda r: r["run"].get("device", "-"), "commit": lambda r: r["run"].get("commit", "-"),
        "days": lambda r: r["run"].get("days", "-"), "larvae": lambda r: r["n"],
        "setup (s)": lambda r: r["run"].get("setup_s", "-"), "computing (s)": lambda r: r["run"].get("execute_wall_s", "-"),
        "larva-steps": lambda r: r["run"].get("particle_steps", "-"),
        "larva-steps per second": lambda r: r["run"].get("particle_steps_per_s", "-"),
        "bio_nan_t_steps": lambda r: r["run"].get("bio_nan_t_steps", "-"),
        "device plan (bytes)": lambda r: r["run"].get("plan", {}).get("total_bytes", "-"),
        "device ledger peak (bytes)": lambda r: r["run"].get("ledger", {}).get("peak_bytes", "-"),
        "host peak RSS (MiB)": lambda r: r["run"].get("host_peak_rss_mb", "-"),
        "GPU memory peak, nvidia-smi (MiB)": lambda r: "-" if r["gpu_mib"] is None else r["gpu_mib"],
    }
    md += _table(["quantity", "G1", "G2"], [[k, *(f(r) for r in runs.values())] for k, f in get.items()])

    shown = {"both": runs["G1"]} if ident["identical"] else runs
    names = maps(shown, {"both": qs["G1"]} if ident["identical"] else qs, mesh, dest)
    md += ["## Maps", "", "Living larvae per grid cell (log colour); grey = land of the fork's mesh; red = release area.", ""]
    if ident["identical"]:
        md += ['G1 and G2 trajectories are identical: one set of maps ("both") stands for G1 and G2.', ""]
    md += [f"![{n}]({n})" for n in names]
    path = dest / "report.md"
    path.write_text("\n".join(md) + "\n")
    out(f"identity of G1 and G2: {'IDENTICAL' if ident['identical'] else 'DIFFER'}")
    out(f"larvae without a row at exactly day {DAYS}: G1 {missing['G1']}, G2 {missing['G2']}")
    out(f"report peak RSS: {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0:.0f} MiB")
    out(str(path))
    return path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("g1", "g2", "out"):
        ap.add_argument(f"--{k}", required=True)
    a = ap.parse_args(argv)
    report(a.g1, a.g2, a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
