"""G5.6 case 2 benchmark figure: 3 panels (16 x 5 in, dpi 130) from the case 2 result JSONs.

usage: python plot_g56.py <case2 json dir> <out.png>

Inputs: case2_<build>_<layout>_<N>[_<tag>].json. Skipped: names containing _probe_, names that do not match the
case 2 pattern, and runs that are not 30-day runs (days == 30 where the JSON has a days field, else
n_steps * 1200 s / 86400 == 30; this drops the 1-day test case2_kelp_a_100000.json). Only status "ok" runs are
plotted; other statuses are listed on stdout and in the caption. If one code+layout+N has two runs, the file whose
tag contains "month" is used.

Fork GPU runs are grouped by fork commit: "before tuning" = commit 425a16e1 or 4e8eb57e (solid lines); any other
commit is "after tuning" (dashed lines, labelled with the commit). Other codes are drawn once.

Panel 2 after-tuning fork GPU vs fork CPU ratios divide by the fork CPU run, labelled with the commit that the fork
CPU JSON records (no fork CPU run exists after tuning). KELP and stock ratios are labelled as such.

Legends are drawn once, below the panels (outside every plot area), so no legend covers data.

Panel 3 uses ns per RELEASED particle-step = execute_s * 1e9 / particle_steps_released, for fork GPU and WY only.
KELP (different release basis) and stock Parcels and fork CPU are not drawn in panel 3.
"""
import glob
import json
import os
import re
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

src, out = sys.argv[1], sys.argv[2]

DT = 1200.0
PRE_TUNING = ("425a16e1", "4e8eb57e")
LAYOUTS = ("a", "b", "c")
MARKER = {"a": "o", "b": "s", "c": "^"}
# code key -> (legend label, colour)
CODES = {
    "fork_gpu": ("fork GPU (RTX 2060)", "C0"),
    "fork_cpu": ("fork CPU (6 cores)", "C1"),
    "kelp": ("KELP (6 cores)", "C2"),
    "stock": ("stock Parcels (1 core)", "C3"),
    "wyatt": ("Wyatt fork GPU (comparison candidate)", "C4"),
}
# file-name build -> code key
BUILD = {"gpu": "fork_gpu", "cpu": "fork_cpu", "kelp": "kelp", "parcels_stock": "stock", "wyatt_gpu": "wyatt"}
NAME_RE = re.compile(r"^case2_(parcels_stock|wyatt_gpu|gpu|cpu|kelp)_([abc])_(\d+)(?:_(.+))?\.json$")


def days_of(d):
    if d.get("days") is not None:
        return float(d["days"])
    n = (d.get("worker") or {}).get("n_steps")
    return None if n is None else n * DT / 86400.0


def fork_commit(d):
    env = d.get("environment") or {}
    return env.get("fork_commit") or d.get("bench_commit") or ""


def group_of(code, d):
    if code != "fork_gpu":
        return ""
    c = fork_commit(d)
    return "before" if c.startswith(PRE_TUNING) else "after:" + c[:8]


# runs[(code, layout, group)] = {N: rec}
runs = {}
nonok = []
for path in sorted(glob.glob(os.path.join(src, "case2_*.json"))):
    name = os.path.basename(path)
    if "_probe_" in name:
        continue
    m = NAME_RE.match(name)
    if not m:
        print(f"skipped (not a case 2 month-run name): {name}")
        continue
    bkey, layout, n_name, tag = m.groups()
    code = BUILD[bkey]
    with open(path) as fh:
        d = json.load(fh)
    days = days_of(d)
    if days is None or abs(days - 30.0) > 1e-6:
        print(f"skipped (not a 30-day run, days={days}): {name}")
        continue
    N = int(d.get("N") or n_name)
    if d.get("status") != "ok":
        nonok.append((code, layout, N, d.get("status")))
        print(f"not plotted: {code} layout {layout} N={N} status={d.get('status')} ({name})")
        continue
    w = d["worker"]
    released = w.get("particle_steps_released")
    rec = {
        "file": name,
        "tag": tag or "",
        "execute_s": float(w["execute_s"]),
        "released": released,
        "ns": float(w["execute_s"]) * 1e9 / released if released else None,
        "commit": fork_commit(d),
    }
    key = (code, layout, group_of(code, d))
    slot = runs.setdefault(key, {})
    if N in slot:
        old = slot[N]
        if "month" in rec["tag"] and "month" not in old["tag"]:
            print(f"duplicate {key} N={N}: using {name}, not {old['file']}")
            slot[N] = rec
        else:
            print(f"duplicate {key} N={N}: keeping {old['file']}, not {name}")
        continue
    slot[N] = rec


def gdesc(group):
    if group == "":
        return ""
    if group == "before":
        return ", before tuning"
    return ", after tuning (commit " + group[len("after:"):] + ")"


def style(group, n_points):
    if n_points < 2:
        return "none"
    return "--" if group.startswith("after") else "-"


def keys_in_order(code_list):
    out_keys = []
    for code in code_list:
        for lay in LAYOUTS:
            ks = [k for k in runs if k[0] == code and k[1] == lay]
            ks.sort(key=lambda k: (k[2] != "before", k[2]))
            out_keys.extend(ks)
    return out_keys


def ordered(key):
    d = runs[key]
    ns = sorted(d)
    return ns, [d[n] for n in ns]


def label(key):
    code, lay, g = key
    return f"{CODES[code][0]}, layout {lay}{gdesc(g)}"


def cpu_desc(cpu):
    # fork CPU run(s) for this layout: name the commit exactly as the fork CPU JSON records it
    if not cpu:
        return "fork CPU"
    c = next(iter(cpu.values()))["commit"][:8]
    return f"fork CPU (commit {c})"


def fork_ratio_label(lay, g, cpu):
    # panel 2 label for fork GPU vs fork CPU; the after-tuning case names both commits explicitly
    if g.startswith("after"):
        gpu_c = g[len("after:"):]
        return f"fork GPU after tuning ({gpu_c}) vs {cpu_desc(cpu)}, layout {lay}"
    return f"fork GPU vs fork CPU, layout {lay}{gdesc(g)}"


fig, ax = plt.subplots(1, 3, figsize=(16, 5))

# Panel 1: execute time vs particles
for key in keys_in_order(["fork_gpu", "fork_cpu", "kelp", "stock", "wyatt"]):
    code, lay, g = key
    ns, recs = ordered(key)
    ex = [r["execute_s"] for r in recs]
    ax[0].plot(ns, ex, linestyle=style(g, len(ns)), marker=MARKER[lay], color=CODES[code][1], label=label(key))
ax[0].set_xscale("log")
ax[0].set_yscale("log")
ax[0].set_xlabel("particles")
ax[0].set_ylabel("execute wall-clock [s]")
ax[0].set_title("execute time")

# Panel 2: speedups (execute_s ratios)
print("\nspeedups (execute_s ratio, base / other):")
for key in keys_in_order(["fork_gpu"]):
    code, lay, g = key
    gpu = runs[key]
    cpu = runs.get(("fork_cpu", lay, ""), {})
    common = sorted(set(gpu) & set(cpu))
    if common:
        sp = [cpu[n]["execute_s"] / gpu[n]["execute_s"] for n in common]
        ax[1].semilogx(common, sp, linestyle=style(g, len(common)), marker=MARKER[lay], color=CODES["fork_gpu"][1],
                       label=fork_ratio_label(lay, g, cpu))
        for n, s in zip(common, sp):
            print(f"  fork GPU{gdesc(g)} vs {cpu_desc(cpu)}  layout {lay} N={n}: {s:.4f}")
    if lay == "a":
        for other, colour, name in (("kelp", CODES["kelp"][1], "KELP"), ("stock", CODES["stock"][1], "stock Parcels")):
            base = runs.get((other, "a", ""), {})
            common = sorted(set(gpu) & set(base))
            if common:
                sp = [base[n]["execute_s"] / gpu[n]["execute_s"] for n in common]
                ax[1].semilogx(common, sp, linestyle=style(g, len(common)), marker=MARKER[lay], color=colour,
                               label=f"fork GPU vs {name}, layout a{gdesc(g)} (different particle-step bases)")
                for n, s in zip(common, sp):
                    print(f"  fork GPU{gdesc(g)} vs {name}  layout a N={n}: {s:.4f}")
ax[1].axhline(1.0, color="k", lw=0.8, alpha=0.5)
ax[1].set_xscale("log")
ax[1].set_yscale("log")
ax[1].set_xlabel("particles")
ax[1].set_ylabel("speedup (execute_s ratio, log scale)")
ax[1].set_title("speedup of fork GPU")

# Panel 3: ns per released particle-step (fork GPU and WY only)
for key in keys_in_order(["fork_gpu", "wyatt"]):
    code, lay, g = key
    ns, recs = ordered(key)
    pts = [(n, r["ns"]) for n, r in zip(ns, recs) if r["ns"] is not None]
    if pts:
        ax[2].plot([p[0] for p in pts], [p[1] for p in pts], linestyle=style(g, len(pts)), marker=MARKER[lay],
                   color=CODES[code][1], label=label(key))
ax[2].set_xscale("log")
ax[2].set_yscale("log")
ax[2].set_xlabel("particles")
ax[2].set_ylabel("ns per RELEASED particle-step\n(execute_s x 1e9 / particle_steps_released)")
ax[2].set_title("GPU cost per released particle-step")

for a in ax:
    a.grid(True, which="both", alpha=0.3)

# one shared legend below the panels, outside every plot area (merged over all panels, no duplicates)
handles, labels = [], []
for a in ax:
    h, l = a.get_legend_handles_labels()
    for hh, ll in zip(h, l):
        if ll not in labels:
            handles.append(hh)
            labels.append(ll)
fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.25), ncol=5, fontsize=6, frameon=False)

# table of every plotted point (stdout)
print("\nplotted points:")
print(f"{'code':10s} {'layout':6s} {'group':22s} {'N':>9s} {'execute_s':>11s} {'speedup vs fork CPU':>20s} {'ns/released p-step':>19s}  file")
for key in keys_in_order(list(CODES)):
    code, lay, g = key
    cpu = runs.get(("fork_cpu", lay, ""), {})
    for n in sorted(runs[key]):
        r = runs[key][n]
        sp = f"{cpu[n]['execute_s'] / r['execute_s']:.3f}" if (code == "fork_gpu" and n in cpu) else ""
        ns = f"{r['ns']:.1f}" if r["ns"] is not None else ""
        print(f"{code:10s} {lay:6s} {(g or '-'):22s} {n:9d} {r['execute_s']:11.2f} {sp:>20s} {ns:>19s}  {r['file']}")

nonok_txt = "; ".join(f"{c} layout {l} N={n} status {s}" for c, l, n, s in nonok) or "none"
caption = (
    "Durations by time.perf_counter. Not like-for-like: KELP releases all particles at t = 0 (no release schedule), "
    "uses its own W treatment and writes one NetCDF; WY GPU (comparison) uses stock Parcels' RK4 with W read from file, "
    "deletes particles on error and runs one execute. Report only; neither is part of any gate. "
    "stock Parcels: AdvectionRK4_3D, W from file, 1 core, deletes on error (R-010, R-011). "
    "Fork GPU before tuning = commits 425a16e1 / 4e8eb57e (solid); after tuning = other commits (dashed). "
    "Panel 3: fork GPU and WY only (KELP is on a different basis; stock and fork CPU not drawn). "
    "Panel 2 speedups over KELP and stock use different particle-step bases. "
    f"Not plotted (status not ok): {nonok_txt}."
)
fig.suptitle(
    "case 2 (Peru, M31 records 0-30, 30 days, dt 1200 s, daily releases, output every 4 h), RTX 2060, i5-9400F; "
    "cores per code: fork CPU 6, KELP 6, stock Parcels 1, GPU codes on the GPU"
)
fig.text(0.01, 0.01, caption, fontsize=7, wrap=True)
fig.tight_layout(rect=(0, 0.32, 1, 0.94))
fig.savefig(out, dpi=130)
print("written", out)
