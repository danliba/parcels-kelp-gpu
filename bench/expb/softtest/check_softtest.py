"""SOFTWARE TEST, arbitrary values (D-317): swimming, mixing and 60 days on looped October work together. Not science.

    check_softtest.py swim1  <prepared swim folder> --days N --out <new folder> --reference <normal swim run folder>
    check_softtest.py report --passive <run> --swim <run> --mix <run> --both <run> --swim1 <folder> --out <new folder>

`swim1` repeats the swim run on the GPU with the per-step test capture (MERGE_SPEC VG7; D-309 T1: tests only) and
evaluates every larva-step as it goes; nothing per step is stored. It takes the machine and gpu locks itself.
`report` reads the four run folders `run_expb.py run` wrote and the `swim1` folder; CPU only.
The pass rules are those of the brief P6-B8s, fixed before any result (D-317). Do not adjust them here.
"""
import argparse
import contextlib
import csv
import datetime
import io
import json
import math
import sys
import tomllib
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
EXPB = HERE.parent
REPO = EXPB.parents[1]
for p in (str(EXPB), str(REPO / "tools")):
    if p not in sys.path:
        sys.path.insert(0, p)
import expb_lib as lib  # noqa: E402

TITLE = "SOFTWARE TEST, arbitrary values"
RUNS = ("passive", "swim", "mix", "both")
DAY_S = lib.DAY_S
M_PER_DEG = math.pi * lib.EARTH_R_M / 180.0
SAMPLE = 1000                                   # larva-steps of the independent sun recomputation
NBINS, BIN_M = 10, 5.0                          # MIX: release-depth bins
MIX_DAYS, MIX_PASS_DAYS = (1, 5, 20, 60), (1, 5)
LOOP_BEFORE, LOOP_AT = (1.0, 30.0), (30.0, 31.5)   # elapsed days since the run start
NURSERY = {"lat_south": -20.0, "lat_north": -15.0, "distance_nm": 5.0}
MIN_AGE_DAYS = 40.0
FIELDS = ("x", "y", "z", "bio_stage", "bio_cause", "bio_length_mm", "bio_age_s")
CAUSES = {1: "lethal temperature", 2: "beached (died)", 3: "left the domain"}


# ================================================================================================= SWIM-1 (per step)
COUNTS = ("larva_steps", "feeding_larva_steps", "feeding_moved", "floor_above_target",
          "nonfeeding_moved", "moved_floor_above_target", "wrong_direction", "past_target", "not_moving", "too_fast",
          "too_fast_rounding_only", "not_living_moved")
VIOLATIONS = ("nonfeeding_moved", "moved_floor_above_target", "wrong_direction", "past_target", "not_moving", "too_fast")


def evaluate_step(stage, z0, z1, day, H, day_depth, night_depth, dz_max) -> dict:
    """Counts of one step. stage: bio_stage after the step (0 = not living); z0 / z1: depth after the currents / after
    the biology (m); day: is it day for each larva; H: floor of its end element (m). dz_bio = z1 - z0."""
    stage, day = np.asarray(stage), np.asarray(day, bool)
    z0, z1, H = (np.asarray(a, np.float64) for a in (z0, z1, H))
    zt = np.where(day, day_depth, night_depth).astype(np.float64)
    moved = z0.view(np.uint64) != z1.view(np.uint64)
    dz = z1 - z0
    living, feeding = stage > 0, stage == 3
    can = feeding & (zt <= H)
    fast = can & (np.abs(dz) > dz_max)
    # DV4 computes z' = rn(z +- dz_max); the rounded difference z' - z can exceed dz_max by a few 1e-15 m.
    exact = (z1 == z0 + dz_max) | (z1 == z0 - dz_max)
    out = {
        "larva_steps": living, "feeding_larva_steps": feeding, "feeding_moved": feeding & moved,
        "floor_above_target": feeding & (zt > H),
        "nonfeeding_moved": living & ~feeding & moved,
        "moved_floor_above_target": feeding & (zt > H) & moved,
        "wrong_direction": can & (dz * (zt - z0) < 0),
        "past_target": can & (((z0 <= zt) & (z1 > zt)) | ((z0 >= zt) & (z1 < zt))),
        "not_moving": can & (zt != z0) & ~moved,
        "too_fast": fast, "too_fast_rounding_only": fast & exact,
        "not_living_moved": ~living & moved,
    }
    res = {k: int(np.count_nonzero(v)) for k, v in out.items()}
    res["max_abs_dz_m"] = float(np.abs(dz[feeding]).max()) if feeding.any() else 0.0
    return res


class Swim1:
    """Accumulates the per-step counts and a uniform sample of feeding larva-steps for the independent sun check."""

    def __init__(self, mesh, date0: datetime.date, origin_s: float, zenith, day_depth, night_depth, dz_max, seed=0):
        """mesh: the fork's converted mesh (glamt, gphit, nlev, zw, e3b); date0: UTC date of the clock origin and
        origin_s: seconds of the origin after that date's midnight."""
        self.mesh, self.date0, self.origin_s, self.zenith = mesh, date0, float(origin_s), float(zenith)
        self.day_depth, self.night_depth, self.dz_max = float(day_depth), float(night_depth), float(dz_max)
        nlev = np.asarray(mesh.nlev)
        zw, e3b = np.asarray(mesh.zw, np.float64), np.asarray(mesh.e3b, np.float64)
        self.H = np.where(nlev > 0, zw[np.maximum(nlev - 1, 0)] + e3b, 0.0)        # (ny, nx), W6
        self.counts = dict.fromkeys(COUNTS, 0)
        self.max_abs_dz = 0.0
        self.steps = 0
        self.table = (None, None)
        self.rng = np.random.default_rng(seed)
        self.sample = np.empty((0, 7))          # key, t_end, j, i, z0, z1, day used

    def _sun(self, t_end):
        from parcels.gpu.bio import interfaces as bi
        n = math.floor((t_end + self.origin_s) / DAY_S)
        if self.table[0] != n:
            day = self.date0 + datetime.timedelta(days=n)
            self.table = (n, bi.sun_table(self.mesh, day, self.zenith, n * DAY_S - self.origin_s))
        return self.table[1]

    def add(self, t_end, j, i, stage, z0, z1):
        """One step's evaluated larvae. j, i: end element's cell, -1 = no element (floor 0, night)."""
        j, i = np.asarray(j, np.int64), np.asarray(i, np.int64)
        stage, z0, z1 = np.asarray(stage), np.asarray(z0, np.float64), np.asarray(z1, np.float64)
        sun = self._sun(float(t_end))
        has = j >= 0
        jj, ii = np.where(has, j, 0), np.where(has, i, 0)
        with np.errstate(invalid="ignore"):
            up = (sun.sunrise[:, jj, ii] <= t_end) & (t_end < sun.sunset[:, jj, ii])
        day = up.any(axis=0) & has
        H = np.where(has, self.H[jj, ii], 0.0)
        r = evaluate_step(stage, z0, z1, day, H, self.day_depth, self.night_depth, self.dz_max)
        self.max_abs_dz = max(self.max_abs_dz, r.pop("max_abs_dz_m"))
        for k, v in r.items():
            self.counts[k] += v
        self.steps += 1
        feed = np.flatnonzero((stage == 3) & has)
        keys = self.rng.random(feed.size)
        if len(self.sample) == SAMPLE:
            take = keys < self.sample[:, 0].max()
            feed, keys = feed[take], keys[take]
        if feed.size:
            new = np.column_stack([keys, np.full(feed.size, t_end), j[feed], i[feed], z0[feed], z1[feed], day[feed]])
            both = np.concatenate([self.sample, new])
            self.sample = both[np.argsort(both[:, 0], kind="stable")[:SAMPLE]]

    def independent(self) -> dict:
        """The sample again, day / night from solar_event_times at the T cell for the solar days d - 1, d, d + 1."""
        from parcels.gpu.bio import interfaces as bi
        s = self.sample
        t, j, i, z0, z1, used = s[:, 1], s[:, 2].astype(int), s[:, 3].astype(int), s[:, 4], s[:, 5], s[:, 6] != 0
        day = np.zeros(len(s), bool)
        n = np.floor((t + self.origin_s) / DAY_S).astype(int)
        lat = np.asarray(self.mesh.gphit)[j, i]
        lon = np.asarray(self.mesh.glamt)[j, i]
        for d in np.unique(n):
            m = n == d
            for k in (-1, 0, 1):
                sr, ss = bi.solar_event_times(lat[m], lon[m], self.date0 + datetime.timedelta(days=int(d) + k), self.zenith)
                t0 = (d + k) * DAY_S - self.origin_s
                day[m] |= (sr + t0 <= t[m]) & (t[m] < ss + t0)
        zt = np.where(day, self.day_depth, self.night_depth)
        can = zt <= self.H[j, i]
        dz = z1 - z0
        bad = (day != used) | (can & (zt != z0) & (dz * (zt - z0) <= 0))
        return {"n": int(len(s)), "n_day": int(day.sum()), "disagreements": int(bad.sum())}

    def result(self) -> dict:
        ind = self.independent()
        violations = sum(self.counts[k] for k in VIOLATIONS) + ind["disagreements"]
        return {**self.counts, "steps": self.steps, "max_abs_dz_feeding_m": self.max_abs_dz, "dz_max_m": self.dz_max,
                "independent": ind, "violations": violations,
                "violations_other_than_rounding": violations - self.counts["too_fast_rounding_only"]}


@contextlib.contextmanager
def capturing(make_acc, holder: dict):
    """Wrap device_step (as tests/contract/biogpu captured_steps does): attach a BioCapture to every biology step and
    hand the evaluated slots to the accumulator."""
    import parcels.gpu.cuda.bio.interfaces as gbi
    import parcels.gpu.cuda.interfaces as ci
    from numba import cuda

    real = ci.device_step
    cache = {}
    host = lambda a: a.copy_to_host()  # noqa: E731

    def wrapped(dsoa, mesh, *args, **kwargs):
        launch = kwargs.get("bio_hook")
        if not isinstance(launch, gbi.BiologyLaunch):
            return real(dsoa, mesh, *args, **kwargs)
        capacity = int(dsoa.z.shape[0])
        if "cap" not in cache:
            cache["cap"] = gbi.allocate_bio_capture(capacity, np.float32)
            holder["acc"] = make_acc(mesh.converted)
        cap = cache["cap"]
        cap.status_before.copy_to_device(np.zeros(capacity, np.int8))
        previous, launch.capture = launch.capture, cap
        try:
            out = real(dsoa, mesh, *args, **kwargs)
        finally:
            launch.capture = previous
        cuda.synchronize()
        rows = np.flatnonzero(host(cap.status_before) == 1)                  # ALIVE: B's slots and the exits
        if rows.size:
            e = host(cap.elem_end)[rows].astype(np.int64)
            ji = np.asarray(mesh.elem_ji)[np.maximum(e, 0)]
            j, i = np.where(e >= 0, ji[:, 0], -1), np.where(e >= 0, ji[:, 1], -1)
            holder["acc"].add(launch.scalars.t_end, j, i, host(launch.biology.bio_stage)[rows],
                              host(cap.z)[rows], host(dsoa.z)[rows])
        return out

    ci.device_step = wrapped
    try:
        yield
    finally:
        ci.device_step = real


def same_output(a, b) -> dict:
    """Two parquet files, every column bit for bit (same row order)."""
    import pyarrow.parquet as pq
    fa, fb = pq.ParquetFile(a), pq.ParquetFile(b)
    names = fa.schema_arrow.names
    out = {"columns": len(names), "rows": fa.metadata.num_rows, "rows_reference": fb.metadata.num_rows, "differ": []}
    if names != fb.schema_arrow.names or out["rows"] != out["rows_reference"]:
        out["differ"] = ["columns or number of rows"]
    else:
        for n in names:
            x, y = (f.read(columns=[n]).column(0).to_numpy() for f in (fa, fb))
            if x.dtype != y.dtype or x.tobytes() != y.tobytes():
                out["differ"].append(n)
    out["identical"] = not out["differ"]
    return out


def swim1(prepared, days, out_dir, reference, device="cuda") -> int:
    import run_expb
    if device != "cuda":
        raise lib.SettingsError("swim1 needs the GPU (the capture is a device array)")
    sc = json.loads((Path(prepared) / "scenario.json").read_text())
    bio = sc["biology"]
    origin = datetime.datetime.fromisoformat(sc["date_utc"])
    origin_s = origin.hour * 3600 + origin.minute * 60 + origin.second

    def make(mesh):
        return Swim1(mesh, origin.date(), origin_s, bio["sun_zenith_deg"], bio["day_depth_m"], bio["night_depth_m"],
                     bio["vmax_m_per_s"] * sc["dt"])

    holder = {}
    with capturing(make, holder):
        run_expb.run(prepared, device, days, out_dir, out=lambda m: None)
    res = holder["acc"].result()
    res["kz_constant_m2_per_s"] = bio["kz_constant_m2_per_s"]
    res["expected_steps"] = int(days * DAY_S // sc["dt"])
    res["output"] = same_output(Path(out_dir) / "traj.parquet", Path(reference) / "traj.parquet")
    res["reference"] = str(Path(reference).resolve())
    (Path(out_dir) / "swim1.json").write_text(json.dumps(res, indent=1))
    print(TITLE)
    print(json.dumps(res, indent=1))
    print(swim1_line(res))
    return 0


def swim1_line(r) -> str:
    out = r["output"]
    if not r["feeding_larva_steps"]:
        verdict = "NOT EVALUATED (no feeding larva-step)"
    else:
        verdict = "PASS" if r["violations"] == 0 and out["identical"] and r["steps"] == r["expected_steps"] else "FAIL"
    text = (f"SWIM-1 {verdict}: {r['violations']} violations in {r['larva_steps']} living larva-steps "
            f"({r['feeding_larva_steps']} feeding, {r['feeding_moved']} of them moved) over {r['steps']} of "
            f"{r['expected_steps']} steps; independent sun sample {r['independent']['n']}, "
            f"{r['independent']['disagreements']} disagreements; instrumented output "
            f"{'bit-identical to' if out['identical'] else 'DIFFERS from'} the normal swim run")
    if r["too_fast"]:
        text += (f". Of the violations, {r['too_fast_rounding_only']} are abs(dz_bio) > {r['dz_max_m']!r} m only by "
                 f"float64 rounding of z' = z +- dz_max (largest abs(dz) {r['max_abs_dz_feeding_m']!r} m); "
                 f"{r['violations_other_than_rounding']} are anything else")
    if r["kz_constant_m2_per_s"]:
        text += ". NOTE: mixing is on in this run, so dz_bio includes it and the swimming rules do not apply"
    return text


# ===================================================================================================== run folders
def load(folder) -> dict:
    """data[name][k, particle_id] = the row at output k (t = k * interval); present[k, id] = there is such a row."""
    import pyarrow.parquet as pq
    folder = Path(folder)
    with np.load(folder / "release.npz") as r:
        rel = {k: np.array(r[k], np.float64) for k in ("lon", "lat", "z", "t_release_s")}
    sc = json.loads((folder / "scenario.json").read_text())
    meta = json.loads((folder / "run.json").read_text())
    interval = float(sc["output_interval_s"])
    nk = int(round(meta["days"] * DAY_S / interval)) + 1
    n = rel["lon"].size
    pf = pq.ParquetFile(folder / "traj.parquet")
    schema = pf.schema_arrow
    data = {c: np.zeros((nk, n), schema.field(c).type.to_pandas_dtype()) for c in FIELDS}
    present = np.zeros((nk, n), bool)
    rows = 0
    for batch in pf.iter_batches(batch_size=500_000, columns=["particle_id", "t", *FIELDS]):
        pid = batch.column("particle_id").to_numpy()
        k = batch.column("t").to_numpy().astype(np.float64) / interval
        if np.any(k != np.rint(k)) or np.any((k < 0) | (k >= nk)):
            raise ValueError(f"{folder}: a row's time is not one of the {nk} output times")
        k = k.astype(np.int64)
        present[k, pid] = True
        rows += k.size
        for c in FIELDS:
            data[c][k, pid] = batch.column(c).to_numpy(zero_copy_only=False)
    if rows != int(present.sum()):
        raise ValueError(f"{folder}: two rows with the same particle_id and t")
    return {"folder": folder.resolve(), "release": rel, "scenario": sc, "run": meta, "data": data, "present": present,
            "interval": interval, "n": n}


def living(run):
    return run["present"] & (run["data"]["bio_stage"] > 0)


def release_identity(folders) -> dict:
    """{tag: bit-identical to the passive run's release set}."""
    sets = {}
    for tag, f in folders.items():
        with np.load(Path(f) / "release.npz") as r:
            sets[tag] = {k: np.array(r[k]).tobytes() for k in ("lon", "lat", "z", "t_release_s")}
    first = next(iter(sets.values()))
    return {tag: s == first for tag, s in sets.items()}


def summary(run) -> dict:
    d, present = run["data"], run["present"]
    nk, n = present.shape
    last = nk - 1 - np.argmax(present[::-1], axis=0)
    seen = present.any(axis=0)
    ids = np.arange(n)
    stage = np.where(seen, d["bio_stage"][last, ids], -1)
    cause = d["bio_cause"][last, ids]
    end = living(run)[nk - 1]
    length = d["bio_length_mm"][nk - 1][end].astype(np.float64)
    r = run["run"]
    out = {"days": r["days"], "larvae": n, "living at the end": int(end.sum()), "no row at all": int((~seen).sum())}
    for c, name in CAUSES.items():
        out[f"dead: {name}"] = int(((stage == 0) & (cause == c)).sum())
    out["beached (bio_cause 2 in any row, recorded)"] = int((present & (d["bio_cause"] == 2)).any(axis=0).sum())
    for name, q in (("min", 0), ("5 %", 5), ("median", 50), ("95 %", 95), ("max", 100)):
        out[f"length at the end, {name} (mm)"] = f"{np.percentile(length, q):.3f}" if length.size else "-"
    out.update({"setup (s)": f"{r.get('setup_s', 0):.1f}", "computing (s)": f"{r.get('execute_wall_s', 0):.1f}",
                "device ledger peak (bytes)": r.get("ledger", {}).get("peak_bytes", "-"),
                "host peak RSS (MiB)": f"{r.get('host_peak_rss_mb', 0):.0f}"})
    smi = run["folder"] / "gpu_memory.csv"
    values = [int(x) for x in smi.read_text().split() if x.isdigit()] if smi.is_file() else []
    out["GPU memory peak, nvidia-smi (MiB)"] = max(values) if values else "not sampled"
    return out


# ======================================================================================================== SWIM-2
def swim2(run) -> dict:
    """Median depth of feeding larvae at the outputs nearest local noon (18 UTC) and midnight (06 UTC)."""
    d = run["data"]
    origin = datetime.datetime.fromisoformat(run["scenario"]["date_utc"])
    out = {"noon": ([], []), "midnight": ([], [])}
    for k in range(run["present"].shape[0]):
        t = origin + datetime.timedelta(seconds=k * run["interval"])
        key = {18: "noon", 6: "midnight"}.get(t.hour)
        m = run["present"][k] & (d["bio_stage"][k] == 3)
        if key and m.any():
            out[key][0].append(k * run["interval"] / DAY_S)
            out[key][1].append(float(np.median(d["z"][k][m])))
    return out


# =========================================================================================================== MIX
def pooled_variance(z, bins, nbins=NBINS):
    """Sum of squares about each bin's mean, over (larvae - non-empty bins); NaN if that is 0."""
    z, bins = np.asarray(z, np.float64), np.asarray(bins)
    count = np.bincount(bins, minlength=nbins)
    mean = np.bincount(bins, z, minlength=nbins) / np.maximum(count, 1)
    dof = int(count.sum() - (count > 0).sum())
    return float(((z - mean[bins]) ** 2).sum() / dof) if dof > 0 else float("nan")


def mix_variances(run) -> dict:
    """{day: (pooled variance of depth within the release-depth bins, living larvae)}; days the run reaches."""
    bins = np.clip((run["release"]["z"] // BIN_M).astype(int), 0, NBINS - 1)
    alive = living(run)
    out = {}
    for day in MIX_DAYS:
        k = int(round(day * DAY_S / run["interval"]))
        if k < run["present"].shape[0]:
            m = alive[k]
            out[day] = (pooled_variance(run["data"]["z"][k][m], bins[m]), int(m.sum()))
    return out


def mix_check(passive: dict, mix: dict) -> tuple:
    if not all(d in passive and d in mix for d in MIX_PASS_DAYS):
        return "NOT EVALUATED", "the run does not reach days 1 and 5"
    ok = all(mix[d][0] > passive[d][0] for d in MIX_PASS_DAYS)
    text = ", ".join(f"day {d}: mix {mix[d][0]:.3f} m2, passive {passive[d][0]:.3f} m2" for d in MIX_PASS_DAYS)
    return ("PASS" if ok else "FAIL"), text


# ========================================================================================================== LOOP
def displacements(run) -> dict:
    """Per output k >= 1: max and median of the horizontal (m) and vertical (m) displacement since k - 1 of the larvae
    living at both; missing = larva-outputs where a larva living at k - 1 has no row at k."""
    d, present, alive = run["data"], run["present"], living(run)
    nk = present.shape[0]
    out = {k: np.full(nk, np.nan) for k in ("hmax", "hmed", "vmax", "vmed")}
    missing = 0
    for k in range(1, nk):
        missing += int((alive[k - 1] & ~present[k]).sum())
        m = alive[k - 1] & alive[k]
        if not m.any():
            continue
        h = lib.great_circle_m(*(d[c][j][m].astype(np.float64) for j in (k - 1, k) for c in ("x", "y")))
        v = np.abs(d["z"][k][m].astype(np.float64) - d["z"][k - 1][m])
        out["hmax"][k], out["hmed"][k] = h.max(), np.median(h)
        out["vmax"][k], out["vmed"][k] = v.max(), np.median(v)
    out["missing"] = missing
    out["t_days"] = np.arange(nk) * run["interval"] / DAY_S
    return out


def loop_check(disp: dict) -> tuple:
    t = disp["t_days"]
    before = np.zeros(t.size, bool)
    at = before.copy()
    step = t[1] - t[0]
    for mask, (lo, hi) in ((before, LOOP_BEFORE), (at, LOOP_AT)):
        mask[1:] = (t[1:] - step >= lo - 1e-9) & (t[1:] <= hi + 1e-9)     # the interval lies inside the window
    if t[-1] < LOOP_AT[1] or not np.isfinite(disp["hmax"][before]).any() or not np.isfinite(disp["hmax"][at]).any():
        return "NOT EVALUATED", "the run does not cover days 1 to 31.5 with living larvae"
    h0, h1, v0, v1 = (float(np.nanmax(disp[k][m])) for k in ("hmax", "vmax") for m in (before, at))
    ok = disp["missing"] == 0 and h1 <= h0 and v1 <= v0
    text = (f"missing rows {disp['missing']}; largest 6-hourly displacement: horizontal {h1:.3f} m in days 30 to 31.5 "
            f"against {h0:.3f} m in days 1 to 30, vertical {v1:.6f} m against {v0:.6f} m")
    return ("PASS" if ok else "FAIL"), text


# ======================================================================================================= RECRUIT
def coast_polygons(glamu, gphiv, land, lat_south, lat_north, distance_nm) -> list:
    """Polygons whose union is "within distance_nm of the coast" between the two latitudes. The coast is every face of
    the mesh between a land cell and a sea cell (islands included, crop edges not). Each face gives the convex hull of
    two 64-gons of that radius about its ends, in lon / lat with cos(latitude) of the face, clipped to the latitudes.
    Cell (j, i) spans glamu[j, i-1..i] x gphiv[j-1..j, i] (j, i >= 1)."""
    from scipy.spatial import ConvexHull
    r = distance_nm * lib.NM_M / M_PER_DEG
    ang = np.linspace(0.0, 2.0 * np.pi, 64, endpoint=False)
    faces = []
    jj, ii = np.nonzero(land[1:, 1:-1] != land[1:, 2:])                   # east face of (j, i)
    for j, i in zip(jj + 1, ii + 1):
        faces.append(((glamu[j, i], gphiv[j - 1, i]), (glamu[j, i], gphiv[j, i])))
    jj, ii = np.nonzero(land[1:-1, 1:] != land[2:, 1:])                   # north face of (j, i)
    for j, i in zip(jj + 1, ii + 1):
        faces.append(((glamu[j, i - 1], gphiv[j, i]), (glamu[j, i], gphiv[j, i])))
    out = []
    for (x1, y1), (x2, y2) in faces:
        if max(y1, y2) + r < lat_south or min(y1, y2) - r > lat_north:
            continue
        c = math.cos(math.radians(0.5 * (y1 + y2)))
        pts = np.concatenate([np.column_stack([x + r / c * np.cos(ang), y + r * np.sin(ang)])
                              for x, y in ((x1, y1), (x2, y2))])
        poly = pts[ConvexHull(pts).vertices]
        for limit, sign in ((lat_south, 1.0), (lat_north, -1.0)):           # Sutherland-Hodgman, one line at a time
            keep = []
            for k in range(len(poly)):
                a, b = poly[k - 1], poly[k]
                ina, inb = sign * (a[1] - limit) >= 0, sign * (b[1] - limit) >= 0
                if ina != inb:
                    keep.append(a + (b - a) * (limit - a[1]) / (b[1] - a[1]))
                if inb:
                    keep.append(b)
            poly = np.array(keep).reshape(-1, 2)
            if len(poly) < 3:
                break
        if len(poly) >= 3:
            out.append(poly.tolist())
    return out


def band_polygon(mesh, area, margin_nm=0.1, dlat=0.005) -> list:
    """The release box (band of distances to the nearest land T point) as one polygon, widened by margin_nm and 1e-6
    degrees of latitude to hold the chord error: per latitude the longitudes of the two distances, by bisection."""
    lats = np.linspace(area["lat_south"] - 1e-6, area["lat_north"] + 1e-6,
                       int(math.ceil((area["lat_north"] - area["lat_south"]) / dlat)) + 1)
    coast = np.empty(lats.size)
    for k, la in enumerate(lats):                                           # first land going east
        row = mesh.row_of(la)
        sea = np.flatnonzero(mesh.land[row])
        coast[k] = mesh.glamt[row, sea[0]] if sea.size else mesh.east()
    edges = []
    for d_nm in (area["offshore_min_nm"] - margin_nm, area["offshore_max_nm"] + margin_nm):
        lo, hi = np.full(lats.size, mesh.west()), coast.copy()
        for _ in range(50):
            mid = 0.5 * (lo + hi)
            far = lib.offshore_distance_m(mesh, mid, lats, area["offshore_from"]) / lib.NM_M > d_nm
            lo, hi = np.where(far, mid, lo), np.where(far, hi, mid)
        edges.append(0.5 * (lo + hi))
    east, west = edges
    return np.concatenate([np.column_stack([west, lats]), np.column_stack([east, lats])[::-1]]).tolist()


def recruit_settings_text(nurseries, release_areas, origin, interval) -> str:
    out = [f"# {TITLE}. Test settings of tools/recruitment.py (D-317): no value here is a choice for Exp B.",
           'criterion = "age"', f"age_days = {MIN_AGE_DAYS}",
           "length_mm = 0.0  # required key, not used by the criterion \"age\"",
           f"output_interval_s = {interval}", f't_origin = "{origin}"', ""]
    for section, polys in (("nurseries", nurseries), ("release_areas", release_areas)):
        out.append(f"[{section}]")
        out += [f"{name} = [" + ", ".join(f"[{float(x)!r}, {float(y)!r}]" for x, y in p) + "]" for name, p in polys.items()]
        out.append("")
    return "\n".join(out)


def independent_count(run, nurseries) -> tuple:
    """(released, recruited): larvae with a row; larvae with a row that is alive, >= 40 days old and in a nursery."""
    d = run["data"]
    k, ids = np.nonzero(run["present"] & (d["bio_stage"] >= 1) & (d["bio_stage"] <= 3)
                        & (d["bio_age_s"] >= MIN_AGE_DAYS * DAY_S))
    x, y = d["x"][k, ids].astype(np.float64), d["y"][k, ids].astype(np.float64)
    inside = np.zeros(k.size, bool)
    for poly in nurseries.values():
        p = np.asarray(poly, np.float64)
        m = np.flatnonzero(~inside & (x >= p[:, 0].min()) & (x <= p[:, 0].max())
                           & (y >= p[:, 1].min()) & (y <= p[:, 1].max()))
        inside[m] = lib.in_polygon(x[m], y[m], p)
    return int(run["present"].any(axis=0).sum()), int(np.unique(ids[inside]).size)


def recruit_run(run, settings_path, csv_path) -> dict:
    """tools/recruitment.py's command line on one output, and its CSV summed."""
    import recruitment
    with contextlib.redirect_stdout(io.StringIO()):
        recruitment.main(["--input", str(run["folder"] / "traj.parquet"), "--settings", str(settings_path),
                          "--out-csv", str(csv_path)])
    lines = Path(csv_path).read_text().splitlines()
    rows = list(csv.DictReader(lines[1:]))
    return {"header": lines[0], "released": sum(int(r["n_released"]) for r in rows),
            "recruited": sum(int(r["n_recruited"]) for r in rows),
            "released_outside_the_box_polygon": sum(int(r["n_released"]) for r in rows if r["area"] == "none")}


def recruit_check(results: dict, expected: int) -> tuple:
    """results: {tag: (recruit_run dict, (released, recruited) independent)}."""
    ok = len(results) == len(RUNS) and all(
        r["released"] == expected == ind[0] and r["recruited"] == ind[1] for r, ind in results.values())
    text = "; ".join(f"{t}: released {r['released']} (independent {i[0]}), recruited {r['recruited']}"
                     f"{' (zero)' if r['recruited'] == 0 else ''} (independent {i[1]})" for t, (r, i) in results.items())
    return ("PASS" if ok else "FAIL"), f"{text}; expected released {expected} in each"


# ======================================================================================================== report
def _figure(path, title, panels):
    """panels: [(ylabel, [(label, x, y)], invert)]."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(len(panels), 1, figsize=(11, 3.2 * len(panels)), layout="constrained", squeeze=False)
    for ax, (ylabel, lines, invert) in zip(axes[:, 0], panels):
        for label, x, y in lines:
            ax.plot(x, y, label=label, lw=1)
        ax.set_ylabel(ylabel)
        ax.set_xlabel("days since 2013-10-01 12:00 UTC")
        ax.axvspan(30, 31, color="0.9")
        if invert:
            ax.invert_yaxis()
        ax.legend(fontsize=8, ncols=2)
    fig.suptitle(f"{TITLE}: {title}")
    fig.savefig(path, dpi=130)
    plt.close(fig)


def report(folders: dict, swim1_folder, out_dir, mesh=None, out=print) -> Path:
    import run_expb
    dest = run_expb.new_folder(out_dir)
    s1 = json.loads((Path(swim1_folder) / "swim1.json").read_text())
    same_release = release_identity(folders)
    lines = [swim1_line(s1)]
    summaries, variances, noon, loops, recruits = {}, {}, {}, {}, {}
    nurseries = settings_file = None
    figures = []
    expected = None
    for tag, folder in folders.items():                                   # one run in memory at a time
        run = load(folder)
        summaries[tag] = summary(run)
        variances[tag] = mix_variances(run)
        noon[tag] = swim2(run)
        disp = displacements(run)
        loops[tag] = loop_check(disp)
        name = f"loop_{tag}.png"
        _figure(dest / name, f"6-hourly displacement of living larvae, run {tag} (grey: the restart of October)", [
            (f"horizontal (m)", [("max", disp["t_days"], disp["hmax"]), ("median", disp["t_days"], disp["hmed"])], False),
            (f"vertical (m)", [("max", disp["t_days"], disp["vmax"]), ("median", disp["t_days"], disp["vmed"])], False)])
        figures.append(name)
        if nurseries is None:
            settings = lib.load_settings(Path(folder) / "settings.toml")
            mesh = lib.Mesh(run["scenario"]["mesh_path"]) if mesh is None else mesh
            r = settings["release"]
            expected = r["larvae_per_day"] * len(r["release_days"])
            polys = coast_polygons(mesh.glamu, mesh.gphiv, mesh.land, **NURSERY)
            nurseries = {f"coast{k:03d}": p for k, p in enumerate(polys)}
            settings_file = dest / "recruit_test.toml"
            settings_file.write_text(recruit_settings_text(
                nurseries, {"expb_box": band_polygon(mesh, lib.release_area(settings))}, run["scenario"]["date_utc"],
                run["interval"]))
        recruits[tag] = (recruit_run(run, settings_file, dest / f"recruitment_{tag}.csv"),
                         independent_count(run, nurseries))
        del run

    _figure(dest / "swim2.png", "median depth of feeding larvae, swim against passive", [
        (f"{when}: median depth (m)", [(t, *noon[t][when]) for t in ("passive", "swim")], True)
        for when in ("noon", "midnight")])
    figures.insert(0, "swim2.png")

    lines.append("SWIM-2 (values, no rule): see the table and swim2.png")
    state, text = mix_check(variances["passive"], variances["mix"])
    lines.append(f"MIX {state}: {text}")
    lines += [f"LOOP {tag} {loops[tag][0]}: {loops[tag][1]}" for tag in folders]
    state, text = recruit_check(recruits, expected)
    lines.append(f"RECRUIT {state}: {text}")
    lines.append(f"RELEASE SETS {'PASS' if all(same_release.values()) else 'FAIL'}: bit-identical to passive: {same_release}")

    md = [f"# {TITLE}", "",
          "Swimming, mixing and 60 days on looped October (D-317). Not a science run; no number here has a biological meaning.",
          "", "## Checks", ""] + [f"- {x}" for x in lines] + [""]
    md += ["Run folders:", ""] + [f"- {t}: {Path(f).resolve()}" for t, f in folders.items()]
    md += [f"- instrumented swim run: {Path(swim1_folder).resolve()}", ""]
    md += ["Loop method: the fork's run-config key on_exhausted = \"cycle\" (FW3, period 31 days); no forcing is copied. The",
           "run clock does not wrap (FW7): the sun after day 31 is that of November, and output dates follow the clock.", ""]

    def table(title, head, rows):
        return [f"## {title}", "", "| " + " | ".join(head) + " |", "|" + "---|" * len(head),
                *("| " + " | ".join(str(c) for c in r) + " |" for r in rows), ""]

    md += table("Per run", ["quantity", *folders], [[k, *(summaries[t][k] for t in folders)] for k in summaries["passive"]])
    md += table("MIX: pooled variance of depth within 5 m release-depth bins (m2), living larvae",
                ["day", *folders], [[d, *(f"{variances[t][d][0]:.3f} (n {variances[t][d][1]})" if d in variances[t] else "-"
                                          for t in folders)] for d in MIX_DAYS])
    rows = []
    for when, hour in (("noon", "18"), ("midnight", "06")):
        for t in ("passive", "swim"):
            x, y = noon[t][when]
            pick = [f"{np.interp(d, x, y):.2f}" if x and x[0] <= d <= x[-1] else "-" for d in (5, 10, 20, 30, 45, 59)]
            rows.append([f"{when} ({hour} UTC), {t}", len(x), f"{np.median(y):.2f}" if y else "-", *pick])
    md += table("SWIM-2: median depth of feeding larvae (m)",
                ["output", "outputs", "median over outputs", "day 5", "day 10", "day 20", "day 30", "day 45", "day 59"], rows)
    md += ["## Recruitment (tools/recruitment.py, test settings: recruit_test.toml)", "",
           "Nursery: 15 to 20 degS within 5 nautical miles of the coast. Coast = every face of the fork's mesh between a land",
           "and a sea cell; one polygon per face (two 64-gons of 5 nm about its ends, convex hull, clipped to the latitudes).",
           f"The mesh spans latitude {mesh.south():.3f} to {mesh.north():.3f}. Criterion: age >= 40 days. Release area: the Exp B",
           "box as one polygon, widened by 0.1 nm to hold the chord error.", ""]
    md += [f"- {t}: {r['released_outside_the_box_polygon']} released outside the box polygon. {r['header'][2:]}"
           for t, (r, _) in recruits.items()]
    md += ["", "## Figures", ""] + [f"![{n}]({n})" for n in figures]
    md += ["", "## SWIM-1 counts", "", "```", json.dumps(s1, indent=1), "```"]
    path = dest / "report.md"
    path.write_text("\n".join(md) + "\n")
    out(TITLE)
    for x in lines:
        out(x)
    out(str(path))
    return path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="step", required=True)
    a = sub.add_parser("swim1")
    a.add_argument("prepared")
    a.add_argument("--days", type=int, required=True)
    a.add_argument("--out", required=True)
    a.add_argument("--reference", required=True)
    r = sub.add_parser("report")
    for k in (*RUNS, "swim1", "out"):
        r.add_argument(f"--{k}", required=True)
    a = ap.parse_args(argv)
    try:
        if a.step == "swim1":
            return swim1(a.prepared, a.days, a.out, a.reference)
        report({k: getattr(a, k) for k in RUNS}, a.swim1, a.out)
        return 0
    except lib.SettingsError as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
