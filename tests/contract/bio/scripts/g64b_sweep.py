"""G6.4b driver: report-only sub-step sweep of Visser's well-mixed run (tolerances.yaml P6.G6.4b rw_well_mixed_production `sweep`;
MERGE_SPEC v1.98 VG4, KZ5 linear interpolation only, D-278 / D-280). DRAFT (P6-T2f), not frozen, NOT part of any pytest collection
(the file name does not start with test_, and nothing under scripts/ is collected).

It asserts nothing and never gates (abs / rel null). For every setting S1..S6 of the entry's `sweep` list (read from
tolerances.yaml, never copied here), every F-KZ profile (constant, linear, curved) and every column (deep, shelf, partial) it runs
the well-mixed experiment of tests/contract/bio/test_g64_well_mixed.py through the same functions (build_kz_record, bio_apply via
_biolib.Run; N = 100,000 uniform on [0, H], seed and ids as the test, 20 bins, 2 simulated days of `sweep.dt_s` = 1200 s steps, day 1 and
day 2 read at the first step boundaries at or after 86,400 s and 172,800 s), with only the sub-step settings (c_curv, c_jump,
kz_substep_max) changed, and reports per (setting, profile, column): the max over bins and days of abs(n_b - N/20) / (N/20), the
chi-square p-values, the sub-step count n of the column (record 0) and the number of wet columns at the cap. 0.07 is printed for
orientation only.

It can run as soon as the random walk (BUILD task B4b) exists; on the stubs bio_apply raises NotImplementedError and the driver
stops with that message (rc 3). Fixtures are read, never regenerated.

Run (from the repository root; about 1-4 h on the laptop for the full sweep, the cost grows with n_sub; subset with the options):
  orchestra/bin/run python tests/contract/bio/scripts/g64b_sweep.py --out /tmp/g64b.md --json /tmp/g64b.json
  orchestra/bin/run python tests/contract/bio/scripts/g64b_sweep.py --settings S4 --profiles linear --columns shelf --n 20000   # smoke
The conductor saves the markdown as orchestra/reports/P6-G6.4b-well-mixed-production.md. Exit status: 0 done, 2 fixture missing,
3 the build is not implemented yet.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))               # _biolib
sys.path.insert(0, str(HERE.parents[1]))           # p0lib, p2lib

import numpy as np  # noqa: E402

import _biolib as B  # noqa: E402
import parcels.gpu.bio.interfaces as bi  # noqa: E402

NBINS = 20
NAMES = ("constant", "linear", "curved")
COLUMNS = ("deep", "shelf", "partial")
DAY_S = (86400.0, 172800.0)


def _sweep() -> dict:
    return B.tolerance("rw_well_mixed_production")["sweep"]


def _settings(setting: dict, name: str):
    return B.settings(kz_source="file", kz_constant_m2_per_s=None, kz_file=str(B.KZ_DIR / f"kz_{name}.nc"),
                      kz_variable=B.KZ_VARIABLE,
                      kz_substep_c_curv=float(setting["c_curv"]), kz_substep_c_jump=float(setting["c_jump"]),
                      kz_substep_max=int(setting["kz_substep_max"]), growth_c1_mm_per_day=0.0,
                      growth_c2_mm_per_day_per_degc=0.0, length_init_mm=1.0, length_hatch_mm=2.0, length_feeding_mm=3.0)


def _chi2_p(counts):
    try:
        from scipy import stats
    except ImportError:
        return None
    return float(stats.chisquare(counts).pvalue)


def run_case(setting: dict, name: str, cname: str, n_particles: int, dt: float) -> dict:
    m = B.mesh()
    st = _settings(setting, name)
    c = bi.biology_constants(st, dt)
    recs = [bi.build_kz_record(B.KZ_DIR / f"kz_{name}.nc", B.KZ_VARIABLE, r, m, c, st) for r in (0, 1)]
    j, i = B.columns()[cname]
    H = float(B.column_depth(j, i))
    rng = np.random.default_rng(6214)                              # the test's seed (test_g64_well_mixed.py)
    z0 = rng.uniform(0.0, H, n_particles)
    lv = B.Larvae.in_column(j, i, z0, B.make_bsoa(n_particles, stage=1))
    field = B.empty_temp_field()
    B.set_column_temp(field, j, i, np.full(field.shape[0], 15.0))
    run = B.Run(st, dt, lv, tracer=bi.RecordTracer(0, field), kz=(recs[0], recs[0]))
    steps = [int(np.ceil(t / dt)) for t in DAY_S]
    devs, pvals = [], []
    for step in range(steps[-1]):
        run.step(step)
        if step + 1 in steps:
            counts = np.histogram(lv.z, bins=NBINS, range=(0.0, H))[0]
            devs.append(float(np.max(np.abs(counts - n_particles / NBINS) / (n_particles / NBINS))))
            pvals.append(_chi2_p(counts))
    return {"setting": setting["id"], "profile": name, "column": cname, "max_rel_bin_deviation": max(devs),
            "day1_dev": devs[0], "day2_dev": devs[1], "chi2_p_day1": pvals[0], "chi2_p_day2": pvals[1],
            "n_sub_column_record0": int(recs[0].kz_nsub[j, i]), "n_sub_column_record1": int(recs[1].kz_nsub[j, i]),
            "n_capped_columns_record0": int(recs[0].n_capped), "n_capped_columns_record1": int(recs[1].n_capped),
            "n_nan_depth": int(np.isnan(lv.z).sum())}


def _markdown(rows: list, sweep: dict, n_particles: int) -> str:
    out = ["# P6 G6.4b well-mixed sweep (report only, never gates)", "",
           f"N = {n_particles} per case, {NBINS} bins, 2 simulated days of {sweep['dt_s']} s steps, linear Kz interpolation (KZ5, the only mode, "
           "D-280). Sweep values are TEST settings, not production values (D-278). 0.07 is rw_well_mixed's approved limit, shown for "
           "orientation only.", "",
           "| setting | c_curv | c_jump | kz_substep_max | profile | column | max rel bin deviation | day 1 | day 2 | chi2 p day 1 | "
           "chi2 p day 2 | n (record 0) | columns at cap (record 0) |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    by_id = {s["id"]: s for s in sweep["settings"]}
    for r in rows:
        s = by_id[r["setting"]]
        p1 = "n/a" if r["chi2_p_day1"] is None else f"{r['chi2_p_day1']:.3g}"
        p2 = "n/a" if r["chi2_p_day2"] is None else f"{r['chi2_p_day2']:.3g}"
        out.append(f"| {r['setting']} | {s['c_curv']} | {s['c_jump']} | {s['kz_substep_max']} | {r['profile']} | {r['column']} | "
                   f"{r['max_rel_bin_deviation']:.4f} | {r['day1_dev']:.4f} | {r['day2_dev']:.4f} | {p1} | {p2} | "
                   f"{r['n_sub_column_record0']} | {r['n_capped_columns_record0']} |")
    return "\n".join(out) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--settings", nargs="*", help="setting ids of the sweep to run (default: all)")
    ap.add_argument("--profiles", nargs="*", default=list(NAMES), choices=NAMES)
    ap.add_argument("--columns", nargs="*", default=list(COLUMNS), choices=COLUMNS)
    ap.add_argument("--n", type=int, default=100_000, help="particles per case (the report uses the default 100,000)")
    ap.add_argument("--out", help="markdown report path (default: stdout)")
    ap.add_argument("--json", help="machine-readable results path")
    a = ap.parse_args(argv)
    sweep = _sweep()
    dt = float(sweep["dt_s"])
    todo = [s for s in sweep["settings"] if not a.settings or s["id"] in a.settings]
    for f in [B.KZ_DIR / f"kz_{n}.nc" for n in a.profiles]:
        if not f.is_file():
            print(f"fixture missing: {f}", file=sys.stderr)
            return 2
    rows = []
    for s in todo:
        for name in a.profiles:
            for cname in a.columns:
                t0 = time.time()
                try:
                    rows.append(run_case(s, name, cname, a.n, dt))
                except NotImplementedError as exc:
                    print(f"the build is not implemented yet: {exc}", file=sys.stderr)
                    return 3
                print(f"[g64b] {s['id']} {name} {cname}: max dev {rows[-1]['max_rel_bin_deviation']:.4f} "
                      f"(n_sub {rows[-1]['n_sub_column_record0']}, {time.time() - t0:.0f} s)", file=sys.stderr, flush=True)
    text = _markdown(rows, sweep, a.n)
    if a.out:
        Path(a.out).write_text(text)
    else:
        print(text)
    if a.json:
        Path(a.json).write_text(json.dumps({"sweep": sweep, "n_particles": a.n, "rows": rows}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
