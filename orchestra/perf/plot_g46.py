"""G4.6 benchmark figure: 3 panels from the P4-G4.6 result JSONs (plus the G0.3 baselines as faint lines).

usage: python plot_g46.py <P4-G4.6 dir> <P2b dir> <out.png>

Only status == "ok" runs are plotted. Non-ok runs are listed on stdout and are not drawn.
Optional series: <P4-G4.6 dir>/wyatt_gpu_<N>.json, picked up automatically if present.
"""
import glob
import json
import os
import re
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

src, base, out = sys.argv[1], sys.argv[2], sys.argv[3]

# contender -> (label, colour)
CONTENDERS = {
    "fork_gpu": ("fork GPU (RTX 2060)", "C0"),
    "fork_cpu": ("fork CPU, AdvectionRK4_3D_KELP (6 cores)", "C1"),
    "kelp": ("KELP (6 cores)", "C2"),
    "parcels_stock": ("stock Parcels (1 core)", "C3"),
}
WYATT = ("wyatt_gpu", "Wyatt fork GPU (comparison candidate)", "C4")
N_RE = re.compile(r"_(\d+)\.json$")


def load_runs(directory, prefix):
    """Return {N: record} for files <prefix>_<N>.json in directory, status ok only."""
    runs, skipped = {}, []
    for path in glob.glob(os.path.join(directory, f"{prefix}_*.json")):
        m = N_RE.search(path)
        if not m:
            continue
        with open(path) as fh:
            d = json.load(fh)
        n = int(m.group(1))
        if d.get("status") != "ok":
            skipped.append((n, d.get("status")))
            continue
        runs[n] = d
    for n, st in sorted(skipped):
        print(f"not plotted: {prefix} N={n} status={st}")
    return runs


def series(runs, key):
    ns = sorted(runs)
    return ns, [runs[n][key] for n in ns]


P4 = {c: load_runs(src, c) for c in CONTENDERS}
P4_WYATT = load_runs(src, WYATT[0])
P2B = {c: load_runs(base, c) for c in CONTENDERS if c != "fork_gpu"}

fig, ax = plt.subplots(1, 3, figsize=(16, 5))

# Panel 1: execute time vs N
for c, (label, colour) in CONTENDERS.items():
    if P4[c]:
        ns, ex = series(P4[c], "execute_s")
        ax[0].loglog(ns, ex, "o-", color=colour, label=label)
    if c in P2B and P2B[c]:
        ns, ex = series(P2B[c], "execute_s")
        ax[0].loglog(ns, ex, "--", color=colour, alpha=0.25, label=f"{label}, G0.3 (time.time)")
if P4_WYATT:
    ns, ex = series(P4_WYATT, "execute_s")
    ax[0].loglog(ns, ex, "s-", color=WYATT[2], label=WYATT[1])
ax[0].set_xlabel("particles")
ax[0].set_ylabel("execute wall-clock [s]")
ax[0].set_title("execute time")

# Panel 2: speedup of fork GPU over fork CPU and over KELP (same N in P4-G4.6 only)
gpu = P4["fork_gpu"]
for other, colour, marker in (("fork_cpu", "C1", "o"), ("kelp", "C2", "s")):
    common = sorted(set(gpu) & set(P4[other]))
    if common:
        sp = [P4[other][n]["execute_s"] / gpu[n]["execute_s"] for n in common]
        ax[1].semilogx(common, sp, marker + "-", color=colour, label=f"fork GPU vs {CONTENDERS[other][0]}")
        for n, s in zip(common, sp):
            print(f"speedup fork_gpu vs {other} N={n}: {s:.4f}")
if P4_WYATT:
    common = sorted(set(P4_WYATT) & set(P4["fork_cpu"]))
    if common:
        sp = [P4["fork_cpu"][n]["execute_s"] / P4_WYATT[n]["execute_s"] for n in common]
        ax[1].semilogx(common, sp, "s--", color=WYATT[2], label="Wyatt fork GPU vs fork CPU")
ax[1].axhline(1.0, color="k", lw=0.8, alpha=0.5)
ax[1].set_xlabel("particles")
ax[1].set_ylabel("speedup (execute_s ratio)")
ax[1].set_title("speedup of fork GPU")

# Panel 3: GPU ns per particle-step vs N
ns, v = series(gpu, "ns_per_particle_step")
if ns:
    ax[2].loglog(ns, v, "o-", color="C0", label="fork GPU")
if P4_WYATT:
    ns, v = series(P4_WYATT, "ns_per_particle_step")
    ax[2].loglog(ns, v, "s-", color=WYATT[2], label=WYATT[1])
ax[2].set_xlabel("particles")
ax[2].set_ylabel("ns per particle-step (execute)")
ax[2].set_title("GPU cost per particle-step")

for a in ax:
    a.grid(True, which="both", alpha=0.3)
    a.legend(fontsize=7)

fig.suptitle("G4.6 case 1: W10, 10 days, dt 1200 s (720 steps), RTX 2060, i5-9400F")
fig.text(
    0.01, 0.01,
    "P4-G4.6 durations by time.perf_counter; the faint G0.3 baselines were timed with time.time (N9-2). "
    "Cores: fork CPU 6, KELP 6 (all cores), stock Parcels 1, fork GPU on the GPU. "
    "Points only for status ok; stock and KELP not run at every N (OPEN-65 a).",
    fontsize=7, wrap=True,
)
fig.tight_layout(rect=(0, 0.06, 1, 0.95))
fig.savefig(out, dpi=130)
print("written", out)
