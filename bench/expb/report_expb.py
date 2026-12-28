"""Exp B prototype report (P6-B6p; quantities of G6.8 / MERGE_SPEC v1.93 VG8). Values only, no judgement.

    report_expb.py <run folder> [<second run folder>] --out <report folder>
"""
import argparse
import datetime
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import expb_lib as lib  # noqa: E402

CAUSES = {0: "alive", 1: "lethal_temperature", 2: "beached", 3: "left_domain"}
STAGES = {0: "dead", 1: "egg", 2: "yolk_sac", 3: "feeding"}
BINS = 50
COLUMNS = ("particle_id", "t", "x", "y", "z", "bio_stage", "bio_cause", "bio_age_s", "bio_length_mm")


def load_run(folder, columns=COLUMNS) -> dict:
    """The output rows from each larva's release on, sorted by (particle_id, t), plus the release set."""
    import pyarrow.parquet as pq
    folder = Path(folder)
    tab = pq.read_table(folder / "traj.parquet", columns=list(columns))
    rows = {k: np.asarray(tab[k].to_numpy(zero_copy_only=False)) for k in columns}
    if rows["t"].dtype.kind in "mM":
        raise ValueError("t column: expected seconds since record 0")
    with np.load(folder / "release.npz") as r:
        rel = {k: np.array(r[k]) for k in ("lon", "lat", "z", "t_release_s")}
    keep = rows["t"] >= rel["t_release_s"][rows["particle_id"]]
    order = np.lexsort((rows["t"][keep], rows["particle_id"][keep]))
    rows = {k: v[keep][order] for k, v in rows.items()}
    meta = json.loads((folder / "run.json").read_text()) if (folder / "run.json").is_file() else {}
    scen = json.loads((folder / "scenario.json").read_text()) if (folder / "scenario.json").is_file() else {}
    return {"name": folder.name, "rows": rows, "release": rel, "run": meta, "scenario": scen}


def last_rows(rows) -> np.ndarray:
    pid = rows["particle_id"]
    return np.flatnonzero(np.append(pid[1:] != pid[:-1], True)) if pid.size else np.zeros(0, np.int64)


def is_day(run) -> np.ndarray | None:
    """Day flag of every row (SN3 / SN5), None if the settings or the sun function are not available."""
    bio, origin = run["scenario"].get("biology"), run["scenario"].get("date_utc")
    if not bio or not origin:
        return None
    o = datetime.datetime.fromisoformat(origin)
    midnight = datetime.datetime.combine(o.date(), datetime.time())
    off = (o - midnight).total_seconds()
    rows = run["rows"]
    tt = rows["t"] + off                                              # s since the origin's UTC midnight
    if bio.get("daynight_mode") == "clock":
        hour = (tt % lib.DAY_S) / 3600.0
        sr, ss = bio["sunrise_utc_h"], bio["sunset_utc_h"]
        return (sr <= hour) & (hour < ss) if sr < ss else ~((ss <= hour) & (hour < sr))
    from parcels.gpu.bio import interfaces as bi
    date = np.floor(tt / lib.DAY_S).astype(np.int64)
    day = np.zeros(tt.size, bool)
    try:
        for d in np.unique(date):
            m = date == d
            for k in (-1, 0, 1):
                sr, ss = bi.solar_event_times(rows["y"][m], rows["x"][m],
                                              o.date() + datetime.timedelta(days=int(d) + k), float(bio["sun_zenith_deg"]))
                shift = (int(d) + k) * lib.DAY_S
                day[m] |= (sr + shift <= tt[m]) & (tt[m] < ss + shift)
    except NotImplementedError:
        return None
    return day


def quantities(run) -> dict:
    """The per-run quantities: arrays ("samples", "categories") and tables."""
    rows, rel = run["rows"], run["release"]
    n = rel["lon"].size
    last = last_rows(rows)
    ids = rows["particle_id"][last]
    stage, mark = rows["bio_stage"][last].astype(int), rows["bio_cause"][last].astype(int)
    cause = lib.death_code(stage, mark)
    dist = lib.great_circle_m(rel["lon"][ids], rel["lat"][ids], rows["x"][last], rows["y"][last]) / 1000.0
    day = is_day(run)
    alive = (rows["bio_stage"] > 0) & (rows["t"] > rel["t_release_s"][rows["particle_id"]])
    depth = {}
    periods = {"all": np.ones(alive.size, bool)} if day is None else {"day": day, "night": ~day}
    for p, m in periods.items():
        for code in (1, 2, 3):
            depth[(p, STAGES[code])] = rows["z"][alive & m & (rows["bio_stage"] == code)]
    return {
        "n": n, "n_recorded": int(last.size),
        "cause": {name: int((cause == c).sum()) for c, name in CAUSES.items()},
        "alive_beached": int(((stage > 0) & (mark == 2)).sum()),
        "stage": {name: int((stage == c).sum()) for c, name in STAGES.items()},
        "length_mm": rows["bio_length_mm"][last], "age_days": rows["bio_age_s"][last] / lib.DAY_S,
        "distance_km": dist, "final_lon": rows["x"][last], "final_lat": rows["y"][last], "depth": depth,
        "day_known": day is not None,
    }


def ks_distance(a, b) -> float:
    """Two-sample Kolmogorov-Smirnov statistic."""
    a, b = np.sort(a), np.sort(b)
    if not a.size or not b.size:
        return float("nan")
    x = np.concatenate([a, b])
    return float(np.max(np.abs(np.searchsorted(a, x, side="right") / a.size - np.searchsorted(b, x, side="right") / b.size)))


def hellinger_counts(p, q) -> float:
    p, q = np.asarray(p, np.float64), np.asarray(q, np.float64)
    if not p.sum() or not q.sum():
        return float("nan")
    return float(np.sqrt(0.5 * np.sum((np.sqrt(p / p.sum()) - np.sqrt(q / q.sum())) ** 2)))


def hellinger(a, b) -> float:
    """Hellinger distance of two samples, BINS equal bins over the pooled range."""
    if not len(a) or not len(b):
        return float("nan")
    lo, hi = min(np.min(a), np.min(b)), max(np.max(a), np.max(b))
    edges = np.linspace(lo, hi if hi > lo else lo + 1.0, BINS + 1)
    return hellinger_counts(np.histogram(a, edges)[0], np.histogram(b, edges)[0])


def position_differences(a, b, days=10.0) -> dict:
    """Per-id differences at run start + days (or the latest common output time before it)."""
    ra, rb = a["rows"], b["rows"]
    common = np.intersect1d(ra["t"], rb["t"])
    target = a["release"]["t_release_s"].min() + days * lib.DAY_S
    common = common[common <= target]
    if not common.size:
        return {"t_s": None}
    t = common[-1]
    ma, mb = np.flatnonzero(ra["t"] == t), np.flatnonzero(rb["t"] == t)
    ids, ia, ib = np.intersect1d(ra["particle_id"][ma], rb["particle_id"][mb], return_indices=True)
    ma, mb = ma[ia], mb[ib]
    out = {"t_s": float(t), "days_after_start": float((t - a["release"]["t_release_s"].min()) / lib.DAY_S), "n": int(ids.size)}
    if ids.size:
        for name, d in (("horizontal_m", lib.great_circle_m(ra["x"][ma], ra["y"][ma], rb["x"][mb], rb["y"][mb])),
                        ("vertical_m", np.abs(ra["z"][ma].astype(np.float64) - rb["z"][mb]))):
            out[name] = {"median": float(np.median(d)), "p95": float(np.percentile(d, 95)), "max": float(d.max())}
        out["stage_differs"] = int((ra["bio_stage"][ma] != rb["bio_stage"][mb]).sum())
        out["cause_differs"] = int((ra["bio_cause"][ma] != rb["bio_cause"][mb]).sum())
    return out


def _stats(x) -> str:
    if not len(x):
        return "- | - | - | - | 0"
    return (f"{np.mean(x):.3f} | {np.median(x):.3f} | {np.percentile(x, 5):.3f} | {np.percentile(x, 95):.3f} | {len(x)}")


def figures(runs, qs, out: Path) -> list:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    names = []

    def save(fig, name):
        fig.tight_layout()
        fig.savefig(out / name, dpi=120)
        plt.close(fig)
        names.append(name)

    fig, ax = plt.subplots(figsize=(8, 4))
    for r in runs:
        rows = r["rows"]
        age = np.floor(rows["bio_age_s"] / lib.DAY_S).astype(np.int64)
        dead_code = lib.death_code(rows["bio_stage"], rows["bio_cause"])
        if age.size:
            total = np.bincount(age)
            for code, name in CAUSES.items():
                frac = np.bincount(age[dead_code == code], minlength=total.size) / np.maximum(total, 1)
                ax.plot(np.arange(total.size)[total > 0], frac[total > 0], label=f"{r['name']} {name}")
    ax.set_xlabel("age (days; a dead larva's age stops at death)")
    ax.set_ylabel("fraction of output records")
    ax.legend(fontsize=7)
    save(fig, "survival_by_cause.png")
    for key, label, fname in (("length_mm", "length at last record (mm)", "length.png"),
                              ("distance_km", "distance from release at last record (km)", "distance.png")):
        fig, ax = plt.subplots(figsize=(8, 4))
        for r, q in zip(runs, qs):
            ax.hist(q[key], bins=BINS, histtype="step", label=r["name"])
        ax.set_xlabel(label)
        ax.set_ylabel("larvae")
        ax.legend()
        save(fig, fname)
    keys = list(qs[0]["depth"])
    periods = list(dict.fromkeys(k[0] for k in keys))
    fig, axes = plt.subplots(len(periods), 3, figsize=(10, 3.5 * len(periods)), squeeze=False)
    for k, ax in zip(keys, axes.ravel()):
        for r, q in zip(runs, qs):
            ax.hist(q["depth"].get(k, []), bins=BINS, histtype="step", orientation="horizontal", label=r["name"])
        ax.set_title(f"{k[0]}, {k[1]}")
        ax.set_ylabel("depth (m)")
        ax.invert_yaxis()
    axes.ravel()[0].legend()
    save(fig, "depth.png")
    fig, axes = plt.subplots(1, len(runs), figsize=(6 * len(runs), 5), squeeze=False)
    for r, q, ax in zip(runs, qs, axes.ravel()):
        step = max(1, r["release"]["lon"].size // 20000)
        ax.plot(r["release"]["lon"][::step], r["release"]["lat"][::step], ".", ms=1, label="release")
        step = max(1, q["final_lon"].size // 20000)
        ax.plot(q["final_lon"][::step], q["final_lat"][::step], ".", ms=1, label="last record")
        ax.set_title(r["name"])
        ax.set_xlabel("longitude")
        ax.set_ylabel("latitude")
        ax.legend()
    save(fig, "dispersal.png")
    return names


def report(folders, out_dir) -> Path:
    runs = [load_run(f) for f in folders]
    if len(runs) == 2 and runs[0]["name"] == runs[1]["name"]:
        runs[0]["name"], runs[1]["name"] = "first_" + runs[0]["name"], "second_" + runs[1]["name"]
    qs = [quantities(r) for r in runs]
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    md = ["# Exp B prototype report", "", "Values only. Runs: " + ", ".join(f"{r['name']} = {Path(f).resolve()}"
                                                                          for r, f in zip(runs, folders)), ""]
    head = "| quantity | " + " | ".join(r["name"] for r in runs) + " |"
    sep = "|---|" + "---|" * len(runs)
    md += ["## Run", "", head, sep]
    for key in ("device", "days", "n_larvae", "execute_wall_s", "particle_steps", "particle_steps_per_s",
                "bio_nan_t_steps", "host_peak_rss_mb", "plan", "ledger"):
        md.append(f"| {key} | " + " | ".join(str(r["run"].get(key, "-")) for r in runs) + " |")
    md += ["", "## Survival by cause (larvae, at their last output record)", "", head, sep]
    md += [f"| {c} | " + " | ".join(str(q["cause"][c]) for q in qs) + " |" for c in CAUSES.values()]
    md.append("| alive and beached (counted in alive) | " + " | ".join(str(q["alive_beached"]) for q in qs) + " |")
    md.append("| no output record | " + " | ".join(str(q["n"] - q["n_recorded"]) for q in qs) + " |")
    md += ["", "## Stage at the last output record (larvae)", "", head, sep]
    md += [f"| {c} | " + " | ".join(str(q["stage"][c]) for q in qs) + " |" for c in STAGES.values()]
    md += ["", "## Length, age and dispersal at the last output record", "",
           "| quantity | run | mean | median | p5 | p95 | n |", "|---|---|---|---|---|---|---|"]
    for key in ("length_mm", "age_days", "distance_km", "final_lon", "final_lat"):
        md += [f"| {key} | {r['name']} | {_stats(q[key])} |" for r, q in zip(runs, qs)]
    md += ["", "## Depth (m) of living larvae over all output records, by day / night and stage", ""]
    if not all(q["day_known"] for q in qs):
        md += ["Day / night not available for at least one run (no settings, or the sun function is not built).", ""]
    md += ["| period, stage | run | mean | median | p5 | p95 | n |", "|---|---|---|---|---|---|---|"]
    keys = list(dict.fromkeys(k for q in qs for k in q["depth"]))
    for k in keys:
        md += [f"| {k[0]}, {k[1]} | {r['name']} | {_stats(q['depth'].get(k, []))} |" for r, q in zip(runs, qs)]
    if len(runs) == 2:
        a, b = qs
        md += ["", f"## Distances between the two runs (Hellinger: {BINS} bins over the pooled range)", "",
               "| quantity | Kolmogorov-Smirnov | Hellinger |", "|---|---|---|"]
        for key in ("length_mm", "age_days", "distance_km", "final_lon", "final_lat"):
            md.append(f"| {key} | {ks_distance(a[key], b[key]):.6g} | {hellinger(a[key], b[key]):.6g} |")
        for k in keys:
            x, y = a["depth"].get(k, []), b["depth"].get(k, [])
            md.append(f"| depth {k[0]}, {k[1]} | {ks_distance(x, y):.6g} | {hellinger(x, y):.6g} |")
        for key in ("cause", "stage"):
            md.append(f"| {key} (counts) | - | {hellinger_counts(list(a[key].values()), list(b[key].values())):.6g} |")
        d = position_differences(*runs)
        md += ["", "## Per particle_id at day 10 after the first release (or the latest common output time before it)", "",
               "```", json.dumps(d, indent=1), "```"]
    names = figures(runs, qs, out)
    md += ["", "## Figures", ""] + [f"![{n}]({n})" for n in names]
    path = out / "report.md"
    path.write_text("\n".join(md) + "\n")
    return path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if len(a.runs) > 2:
        ap.error("one or two run folders")
    print(report(a.runs, a.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
