"""Exp B G1 / G2 report (D-308, D-309). Values and figures only, no judgement.

    report_g1g2.py --g1 <run folder> --g2 <run folder> --hatch <run folder> --out <report folder>

A "run folder" is the folder `run_expb.py run` wrote (<prepared>/run_cpu or run_cuda). --hatch is the run of
run_hatch.toml (output every step, 4 days). Deaths are counted by bio_stage = 0, never by bio_cause alone (BS9).
Hatched = bio_length_mm > 0 (eggs have length 0, dead eggs included, GR9).
"""
import argparse
import datetime
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import expb_lib as lib  # noqa: E402
import report_expb  # noqa: E402

COLUMNS = report_expb.COLUMNS + ("bio_death_t", "bio_temperature")
DEATH_CAUSES = {1: "lethal_temperature", 2: "beached", 3: "left_domain"}
STAGES = {1: "egg", 2: "yolk_sac", 3: "feeding"}
CASES = ("coast", "surface", "sea_floor")
SETTING_KEYS = ("egg_duration_a", "egg_duration_b_per_degc", "egg_duration_c", "egg_duration_d", "egg_duration_i",
                "length_hatch_mm", "length_feeding_mm", "growth_c1_mm_per_day", "growth_c2_mm_per_day_per_degc",
                "growth_t_thres_degc", "lethal_cold_degc", "lethal_warm_degc", "lethal_exposure_hours", "beaching",
                "vmax_m_per_s", "kz_constant_m2_per_s")


def load_grid(mesh_path) -> dict:
    """What TS2's indices need: T axes X, Y, Z, the element faces and nlev of the fork's converted mesh."""
    import xarray as xr
    from parcels.kelp import interfaces as ki
    nlev = np.asarray(ki.convert_mesh(mesh_path).nlev)
    with xr.open_dataset(mesh_path) as m:
        return {"X": np.asarray(m["glamt"].values, np.float64)[0, :], "Y": np.asarray(m["gphit"].values, np.float64)[:, 0],
                "Z": np.asarray(m["gdept_1d"].values, np.float64).ravel(),
                "faces_x": np.asarray(m["glamu"].values, np.float64)[0, :],
                "faces_y": np.asarray(m["gphiv"].values, np.float64)[:, 0], "nlev": nlev}


def boundary_cases(grid, x, y, z, temperature) -> dict:
    """TS4's definition, per row: coast = T NaN and at least one of the four T columns has nlev = 0; sea_floor = T NaN
    and all four have nlev >= 1; surface = z < Z[0]."""
    x, y, z = (np.asarray(v, np.float64) for v in (x, y, z))
    nan = np.isnan(temperature)
    ny, nx = grid["nlev"].shape
    ie = np.clip(np.searchsorted(grid["faces_x"], x, side="right"), 1, nx - 1)
    je = np.clip(np.searchsorted(grid["faces_y"], y, side="right"), 1, ny - 1)
    i0 = np.clip(ie - (x < grid["X"][ie]), 0, nx - 2)
    j0 = np.clip(je - (y < grid["Y"][je]), 0, ny - 2)
    dry = grid["nlev"] == 0
    any_dry = dry[j0, i0] | dry[j0, i0 + 1] | dry[j0 + 1, i0] | dry[j0 + 1, i0 + 1]
    return {"coast": nan & any_dry, "surface": z < grid["Z"][0], "sea_floor": nan & ~any_dry}


def load(folder) -> dict:
    return report_expb.load_run(folder, columns=COLUMNS)


def quantities(run, grid) -> dict:
    rows, rel = run["rows"], run["release"]
    n = rel["lon"].size
    pid, stage, length = rows["particle_id"], rows["bio_stage"].astype(int), rows["bio_length_mm"]
    t_rel = rel["t_release_s"]
    last = report_expb.last_rows(rows)
    ids, st = pid[last], stage[last]
    mark = rows["bio_cause"][last].astype(int)
    code = lib.death_code(st, mark)
    dead, alive = st == 0, st > 0

    # hatching: the first row with a length (rows are sorted by (particle_id, t))
    hatched_rows = np.flatnonzero(length > 0)
    hatched_ids, first = np.unique(pid[hatched_rows], return_index=True)
    hatched = np.zeros(n, bool)
    hatched[hatched_ids] = True
    never = ~hatched[ids]
    unhatched = {"still_egg_alive": int((never & alive).sum())}
    for c, name in DEATH_CAUSES.items():
        unhatched[f"died_as_egg_{name}"] = int((never & (code == c)).sum())
    unhatched["no_output_record"] = int(n - last.size)

    living_row = (rows["t"] > t_rel[pid]) & (stage > 0)
    temp = rows["bio_temperature"]
    cases = boundary_cases(grid, rows["x"][living_row], rows["y"][living_row], rows["z"][living_row], temp[living_row])
    living_pid = pid[living_row]
    finite = temp[living_row][np.isfinite(temp[living_row])]
    beached_ever = np.unique(pid[(stage > 0) & (rows["bio_cause"] == 2)]).size

    return {
        "n": n, "n_recorded": int(last.size),
        "egg_hours": rows["bio_age_s"][hatched_rows[first]] / 3600.0,
        "unhatched": unhatched,
        "dead": int(dead.sum()), "alive": int(alive.sum()),
        "cause": {name: int((code == c).sum()) for c, name in DEATH_CAUSES.items()},
        "death_age_days": rows["bio_age_s"][last][dead] / lib.DAY_S,
        "death_t_s": rows["bio_death_t"][last][dead],
        "death_cause": code[dead],
        "final_length_mm": length[last][alive],
        "final_stage": {name: int((st == c).sum()) for c, name in STAGES.items()},
        "final_day": float((rows["t"].max() - t_rel.min()) / lib.DAY_S) if rows["t"].size else float("nan"),
        "alive_beached": int((alive & (mark == 2)).sum()), "beached_alive_ever": int(beached_ever),
        "cases": {k: int(np.unique(living_pid[v]).size) for k, v in cases.items()},
        "t_range": [float(finite.min()), float(finite.max())] if finite.size else None,
    }


def _spread(x, percentiles) -> list:
    """min, the given percentiles, max as text; "-" for an empty sample."""
    if not len(x):
        return ["-"] * (len(percentiles) + 2)
    return [f"{v:.3f}" for v in [np.min(x), *np.percentile(x, percentiles), np.max(x)]]


def _count(k, n) -> str:
    return f"{k} ({100.0 * k / n:.3f} %)"


def _table(head, rows) -> list:
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(map(str, r)) + " |" for r in rows]


def _date(run, t_s) -> str:
    o = datetime.datetime.fromisoformat(run["scenario"]["date_utc"])
    return (o + datetime.timedelta(seconds=float(t_s))).strftime("%Y-%m-%d %H:%M")


def figures(runs, qs, hatch_q, dt_s, out: Path) -> list:
    """runs, qs: {"G1": ..., "G2": ...}."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    names = []

    def save(fig, name):
        fig.tight_layout()
        fig.savefig(out / name, dpi=120)
        plt.close(fig)
        names.append(name)

    hours = hatch_q["egg_hours"]
    if hours.size:
        step = dt_s / 3600.0
        fig, ax = plt.subplots(figsize=(8, 4))
        ax.hist(hours, bins=np.arange(hours.min() - step / 2.0, hours.max() + step, step))
        ax.set_xlabel("egg duration (h; one bar per time step)")
        ax.set_ylabel("larvae")
        ax.set_title("PROVISIONAL, hatch run")
        save(fig, "egg_duration.png")

    top = np.ceil(max(q["final_day"] for q in qs.values()))
    fig, axes = plt.subplots(len(qs), 2, figsize=(12, 3.5 * len(qs)), squeeze=False)
    for (name, q), row in zip(qs.items(), axes):
        ages = [q["death_age_days"][q["death_cause"] == c] for c in DEATH_CAUSES]
        dates = [np.array([np.datetime64(runs[name]["scenario"]["date_utc"], "s")
                           + np.timedelta64(int(t), "s") for t in q["death_t_s"][q["death_cause"] == c]],
                          dtype="datetime64[s]") for c in DEATH_CAUSES]
        row[0].hist(ages, bins=np.arange(0.0, top + 1.0), stacked=True, label=list(DEATH_CAUSES.values()))
        row[0].set_xlabel("age at death (days)")
        row[0].set_ylabel("larvae")
        row[0].set_title(f"PROVISIONAL, {name}")
        row[0].legend(fontsize=7)
        import matplotlib.dates as mdates
        start = mdates.date2num(np.datetime64(runs[name]["scenario"]["date_utc"], "s"))
        row[1].hist([mdates.date2num(d) for d in dates], bins=start + np.arange(0.0, top + 1.0), stacked=True)
        row[1].xaxis.set_major_formatter(mdates.DateFormatter("%m-%d"))
        row[1].set_xlabel("date of death (UTC, 2013)")
        row[1].set_title(f"PROVISIONAL, {name}")
    save(fig, "deaths.png")

    fig, ax = plt.subplots(figsize=(8, 4))
    samples = [q["final_length_mm"] for q in qs.values() if q["final_length_mm"].size]
    if samples:
        edges = np.histogram_bin_edges(np.concatenate(samples), bins=60)
        for name, q in qs.items():
            ax.hist(q["final_length_mm"], bins=edges, histtype="step", label=name)
        ax.legend()
    ax.set_xlabel("length of living larvae at the last output record (mm)")
    ax.set_ylabel("larvae")
    ax.set_title("PROVISIONAL")
    save(fig, "length_day30.png")
    return names


def report(g1, g2, hatch, out_dir, grid=None) -> Path:
    runs = {"G1": load(g1), "G2": load(g2), "hatch": load(hatch)}
    folders = {"G1": g1, "G2": g2, "hatch": hatch}
    if grid is None:
        grid = load_grid(runs["G1"]["scenario"]["mesh_path"])
    every = {k: quantities(r, grid) for k, r in runs.items()}
    pair, qs = {k: runs[k] for k in ("G1", "G2")}, {k: every[k] for k in ("G1", "G2")}
    hq = every["hatch"]
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    three = ["quantity", "G1", "G2", "hatch"]

    md = ["# PROVISIONAL: Exp B G1 / G2 report, passive larvae", "", "Values only.", ""]
    md += [f"- {k}: {Path(f).resolve()}" for k, f in folders.items()]
    md += ["", "## Runs", ""]
    info = [[key] + [r["run"].get(key, "-") for r in runs.values()]
            for key in ("device", "days", "n_larvae", "commit", "dt_s", "execute_wall_s", "bio_nan_t_steps")]
    info.append(["output_interval_s"] + [r["scenario"].get("output_interval_s", "-") for r in runs.values()])
    md += _table(three, info)
    md += ["", "## Settings", ""]
    md += _table(three, [[k] + [r["scenario"].get("biology", {}).get(k, "-") for r in runs.values()] for k in SETTING_KEYS])

    dt_s = runs["hatch"]["scenario"].get("dt", runs["hatch"]["run"].get("dt_s"))
    interval = runs["hatch"]["scenario"].get("output_interval_s")
    md += ["", "## Egg duration (hatch run)", "",
           f"Age at the first output record with a length: the end of the hatching step, so within one step ({dt_s} s) of the",
           "time at which the development fraction reached 1."]
    if interval != dt_s:
        md.append(f"WARNING: this run wrote every {interval} s, not every step: the resolution is the output interval.")
    md += [""]
    lo_med_hi = _spread(hq["egg_hours"], [50])
    md += _table(["quantity", "value"], [["hatched larvae", _count(hq["egg_hours"].size, hq["n"])],
                                         ["min (h)", lo_med_hi[0]], ["median (h)", lo_med_hi[1]], ["max (h)", lo_med_hi[2]]])
    md += ["", "### Eggs that never hatched (within each run's length)", ""]
    md += _table(three, [["never hatched, total"] + [_count(sum(q["unhatched"].values()), q["n"]) for q in every.values()]]
                 + [[k] + [q["unhatched"][k] for q in every.values()] for k in hq["unhatched"]])

    md += ["", "## Dead larvae (percent of larvae released)", ""]
    rows = [["released"] + [q["n"] for q in qs.values()],
            ["dead"] + [_count(q["dead"], q["n"]) for q in qs.values()],
            ["alive"] + [_count(q["alive"], q["n"]) for q in qs.values()],
            ["no output record"] + [q["n"] - q["n_recorded"] for q in qs.values()]]
    rows += [[f"dead: {c}"] + [_count(q["cause"][c], q["n"]) for q in qs.values()] for c in DEATH_CAUSES.values()]
    md += _table(["quantity", "G1", "G2"], rows)
    md += ["", "## When the dead larvae died", ""]
    rows = []
    ages = {k: _spread(q["death_age_days"], [50]) for k, q in qs.items()}
    for i, label in enumerate(("first", "median", "last")):
        rows.append([f"age at death, {label} (days)"] + [ages[k][i] for k in qs])
        pick = (np.min, np.median, np.max)[i]
        rows.append([f"date of death, {label} (UTC)"]
                    + [_date(pair[k], pick(q["death_t_s"])) if q["death_t_s"].size else "-" for k, q in qs.items()])
    md += _table(["quantity", "G1", "G2"], rows)
    md += ["", "Deaths by age (day d = age in [d, d + 1) days; days with no death are left out):", ""]
    days = sorted({int(a) for q in qs.values() for a in q["death_age_days"]})
    rows = [[d] + [int(((np.floor(q["death_age_days"]) == d) & (q["death_cause"] == c)).sum())
                   for q in qs.values() for c in DEATH_CAUSES] for d in days]
    md += _table(["age day"] + [f"{k} {c}" for k in qs for c in DEATH_CAUSES.values()], rows)

    md += ["", "## Living larvae at the end of the run (day 30)", ""]
    spreads = {k: _spread(q["final_length_mm"], [5, 50, 95]) for k, q in qs.items()}
    rows = [["last output record (days after release)"] + [f"{q['final_day']:.3f}" for q in qs.values()],
            ["living larvae"] + [q["alive"] for q in qs.values()]]
    rows += [[f"length {label} (mm)"] + [spreads[k][i] for k in qs]
             for i, label in enumerate(("min", "5 %", "median", "95 %", "max"))]
    rows += [[f"stage {s}"] + [q["final_stage"][s] for q in qs.values()] for s in STAGES.values()]
    rows.append(["alive and beached (bio_cause 2)"] + [_count(q["alive_beached"], q["n"]) for q in qs.values()])
    md += _table(["quantity", "G1", "G2"], rows)

    md += ["", "## Larvae at boundaries (MERGE_SPEC TS4)", "",
           "Distinct larvae with at least one living output row in the case: coast = temperature NaN and a land column in the",
           "stencil; sea_floor = temperature NaN and no land column; surface = above the first T level (temperature is finite",
           "there). Indices are recomputed from the float32 output positions. With 6-hourly rows these counts are a LOWER",
           "BOUND; the hatch run writes every step (exact for its own length only). bio_nan_t_steps is the exact count of",
           "larva-steps without a temperature.", ""]
    rows = [[c] + [_count(q["cases"][c], q["n"]) for q in every.values()] for c in CASES]
    rows.append(["beached while alive, any row"] + [_count(q["beached_alive_ever"], q["n"]) for q in every.values()])
    rows.append(["bio_nan_t_steps (larva-steps)"] + [r["run"].get("bio_nan_t_steps", "-") for r in runs.values()])
    md += _table(three, rows)

    md += ["", "## Temperature met (degC, living output rows; a lower bound of the range with 6-hourly rows)", ""]
    md += _table(three, [["min"] + [f"{q['t_range'][0]:.3f}" if q["t_range"] else "-" for q in every.values()],
                         ["max"] + [f"{q['t_range'][1]:.3f}" if q["t_range"] else "-" for q in every.values()]])

    names = figures(pair, qs, hq, dt_s, out)
    md += ["", "## Figures", ""] + [f"![{n}]({n})" for n in names]
    path = out / "report.md"
    path.write_text("\n".join(md) + "\n")
    return path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("g1", "g2", "hatch", "out"):
        ap.add_argument(f"--{k}", required=True)
    a = ap.parse_args(argv)
    print(report(a.g1, a.g2, a.hatch, a.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
