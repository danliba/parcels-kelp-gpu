"""Case 2 benchmark figure (public, D-233): 3 panels in the style of docs/figures/plot_g46_public.py.

usage: python plot_g56_public.py <case2 json dir> <out.png>

Layout (a) only. Only status "ok" runs of 30 days are plotted; other runs are listed on stdout and are not drawn.
Missing points are drawn as gaps (NaN), never interpolated.

Series (file names are explicit, read from the json dir):
- fork GPU (RTX 2060), after tuning only: commit eebdf70c, *_final.json, at 1k, 10k, 1M, 2M. 100k is left out (D-232).
- fork CPU (6 cores), pre-tuning: the existing layout (a) runs at 1M and 2M. The 2M file records commit 425a16e1;
  the 1M file records commit 0d52c893 (a warning is printed; the point is plotted as the brief asks).
- KELP (6 cores): 1k, 10k, 100k (the month run, not the 1-day file), 1M, 2M.
- WY GPU (comparison): 1k, 10k, 100k, 1M (2M not run). The WY file names keep the on-disk pattern
  case2_wyatt_gpu_*.json; that string is the only remaining use of the old identifier.
- stock Parcels (1 core): no ok 30-day point (stopped at 1k on day 9, R-007); not drawn, stated in the caption.
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

src, out = sys.argv[1], sys.argv[2]

DT = 1200.0
NS = [1000, 10000, 100000, 1000000, 2000000]
FORK_GPU_COMMIT = "eebdf70c"
FORK_CPU_COMMIT = "425a16e1"

SPEC = {
    "gpu": {
        1000: "case2_gpu_a_1000_final.json",
        10000: "case2_gpu_a_10000_final.json",
        1000000: "case2_gpu_a_1000000_final.json",
        2000000: "case2_gpu_a_2000000_final.json",
    },
    "cpu": {
        1000000: "case2_cpu_a_1000000.json",
        2000000: "case2_cpu_a_2000000.json",
    },
    "kelp": {
        1000: "case2_kelp_a_1000.json",
        10000: "case2_kelp_a_10000.json",
        100000: "case2_kelp_a_100000_month.json",
        1000000: "case2_kelp_a_1000000.json",
        2000000: "case2_kelp_a_2000000.json",
    },
    "wy": {
        1000: "case2_wyatt_gpu_a_1000.json",
        10000: "case2_wyatt_gpu_a_10000.json",
        100000: "case2_wyatt_gpu_a_100000.json",
        1000000: "case2_wyatt_gpu_a_1000000.json",
    },
}
# expected fork commit prefix; for cpu a mismatch is only a warning (see the module docstring)
EXPECT_COMMIT = {"gpu": FORK_GPU_COMMIT, "cpu": FORK_CPU_COMMIT, "kelp": None, "wy": None}


def days_of(d):
    if d.get("days") is not None:
        return float(d["days"])
    n = (d.get("worker") or {}).get("n_steps")
    return None if n is None else n * DT / 86400.0


def fork_commit(d):
    env = d.get("environment") or {}
    return env.get("fork_commit") or d.get("bench_commit") or ""


def load(name, expect_commit):
    """Return the record for one file, or None (with a line on stdout) if it is not plotted."""
    path = os.path.join(src, name)
    if not os.path.exists(path):
        print(f"missing, not plotted: {name}")
        return None
    with open(path) as fh:
        d = json.load(fh)
    if d.get("status") != "ok":
        print(f"not plotted: {name} status={d.get('status')}")
        return None
    days = days_of(d)
    if days is None or abs(days - 30.0) > 1e-6:
        print(f"not plotted: {name} days={days}")
        return None
    commit = fork_commit(d)
    if expect_commit and not commit.startswith(expect_commit):
        print(f"WARNING, plotted anyway: {name} commit={commit[:8]} (expected {expect_commit})")
    w = d["worker"]
    released = w.get("particle_steps_released")
    ex = float(w["execute_s"])
    return {
        "file": name,
        "commit": commit[:8],
        "execute_s": ex,
        "ns": ex * 1e9 / released if released else None,
    }


RUNS = {}
for code, spec in SPEC.items():
    loaded = {n: load(f, EXPECT_COMMIT[code]) for n, f in spec.items()}
    RUNS[code] = {n: r for n, r in loaded.items() if r is not None}


def val(recs, n, key="execute_s"):
    r = recs.get(n)
    if r is None or r[key] is None:
        return float("nan")
    return r[key]


def ratio(num, den, n):
    if n in num and n in den:
        return num[n]["execute_s"] / den[n]["execute_s"]
    return float("nan")


GPU, CPU, KELP, WY = RUNS["gpu"], RUNS["cpu"], RUNS["kelp"], RUNS["wy"]

LABEL = {
    "gpu": "fork GPU (RTX 2060), after tuning (eebdf70c)",
    "cpu": "fork CPU (6 cores), pre-tuning",
    "kelp": "KELP (6 cores)",
    "wy": "WY GPU (comparison)",
}
COLOUR = {"gpu": "C0", "cpu": "C1", "kelp": "C2", "wy": "C4"}

fig, ax = plt.subplots(1, 3, figsize=(16, 6.4))

# Panel 1: execute time vs particles
for code in ("gpu", "cpu", "kelp", "wy"):
    y = [val(RUNS[code], n) for n in NS]
    marker = "s" if code == "wy" else "o"
    ax[0].plot(NS, y, linestyle="-", marker=marker, color=COLOUR[code], label=LABEL[code])
ax[0].set_xscale("log")
ax[0].set_yscale("log")
ax[0].set_xlabel("particles")
ax[0].set_ylabel("execute wall-clock [s]")
ax[0].set_title("execute time")

# Panel 2: speedups (execute_s ratios)
print("\nspeedups (execute_s ratio, base / other):")
sp_cpu_gpu = [ratio(CPU, GPU, n) for n in NS]
sp_kelp_gpu = [ratio(KELP, GPU, n) for n in NS]
sp_cpu_wy = [ratio(CPU, WY, n) for n in NS]
for n in NS:
    if n in CPU and n in GPU:
        print(f"  fork GPU (eebdf70c) vs fork CPU (pre-tuning) N={n}: {ratio(CPU, GPU, n):.4f}")
    if n in KELP and n in GPU:
        print(f"  fork GPU (eebdf70c) vs KELP N={n}: {ratio(KELP, GPU, n):.4f}")
    if n in CPU and n in WY:
        print(f"  WY GPU (comparison) vs fork CPU (pre-tuning) N={n}: {ratio(CPU, WY, n):.4f}")
ax[1].plot(NS, sp_cpu_gpu, linestyle="--", marker="o", color=COLOUR["gpu"],
           label="fork GPU (after tuning) vs fork CPU (pre-tuning)")
ax[1].plot(NS, sp_kelp_gpu, linestyle="-", marker="s", color=COLOUR["kelp"], label="fork GPU vs KELP (6 cores; more particle-steps for KELP)")
ax[1].plot(NS, sp_cpu_wy, linestyle="--", marker="s", color=COLOUR["wy"],
           label="WY GPU (comparison) vs fork CPU (pre-tuning)")
ax[1].axhline(1.0, color="k", lw=0.8, alpha=0.5)
ax[1].set_xscale("log")
ax[1].set_xlabel("particles")
ax[1].set_ylabel("speedup (execute_s ratio)")
ax[1].set_title("speedup of fork GPU")

# Panel 3: GPU ns per released particle-step (fork GPU and WY only)
ax[2].plot(NS, [val(GPU, n, "ns") for n in NS], linestyle="-", marker="o", color=COLOUR["gpu"], label=LABEL["gpu"])
ax[2].plot(NS, [val(WY, n, "ns") for n in NS], linestyle="-", marker="s", color=COLOUR["wy"], label=LABEL["wy"])
ax[2].set_xscale("log")
ax[2].set_yscale("log")
ax[2].set_xlabel("particles")
ax[2].set_ylabel("ns per RELEASED particle-step\n(execute_s x 1e9 / particle_steps_released)")
ax[2].set_title("GPU cost per released particle-step")

for a in ax:
    a.grid(True, which="both", alpha=0.3)

# one shared legend below the panels, outside the plot areas, no frame
handles, labels = [], []
for a in ax:
    for h, l in zip(*a.get_legend_handles_labels()):
        if l not in labels:
            handles.append(h)
            labels.append(l)
fig.legend(handles, labels, loc="lower center", ncol=4, fontsize=7, frameon=False, bbox_to_anchor=(0.5, 0.075))

# table of every plotted point (stdout)
print("\nplotted points (N, execute_s, ns per released particle-step, commit):")
for code in ("gpu", "cpu", "kelp", "wy"):
    for n in NS:
        if n in RUNS[code]:
            r = RUNS[code][n]
            ns = f"{r['ns']:.1f}" if r["ns"] is not None else ""
            print(f"  {code:5s} N={n:9d} execute_s={r['execute_s']:.2f} ns={ns:>10s} commit={r['commit']}  {r['file']}")

caption = (
    "Durations by time.perf_counter; cores per code: fork CPU 6, KELP 6, stock Parcels 1, fork GPU and WY GPU on the GPU. "
    "Layout (a), 30 days, dt 1200 s, daily releases (October 2013); points only for status ok.\n"
    "KELP releases all particles at t = 0 (more particle-steps than the other codes; not like-for-like).\n"
    "Fork CPU points are pre-tuning (code of 425a16e1); fork GPU points are after tuning "
    "(eebdf70c); fork GPU 100k is omitted (whole-run time at this size varies between runs; under investigation).\n"
    "Stock Parcels stopped at 1k on day 9 (R-007) and is not plotted; WY 2M not run."
)
fig.suptitle("case 2: Peru, October 2013 (30 days, dt 1200 s, daily releases), layout (a), RTX 2060, i5-9400F")
fig.text(0.01, 0.01, caption, fontsize=7)
fig.tight_layout(rect=(0, 0.19, 1, 0.94))
fig.savefig(out, dpi=130)
print("written", out)
