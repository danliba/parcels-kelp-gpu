import json, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
src, out = sys.argv[1], sys.argv[2]
names = {"parcels_stock": "stock Parcels (1 core)", "kelp": "KELP (6 cores)",
         "fork_cpu": "fork CPU, AdvectionRK4_3D_KELP (6 cores)"}
Ns = [1000, 10000, 100000, 1000000]
fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
for c, label in names.items():
    ex, ns = [], []
    for n in Ns:
        with open(f"{src}/{c}_{n}.json") as fh:
            d = json.load(fh)
        ex.append(d["execute_s"]); ns.append(d["ns_per_particle_step"] / 1000)
    ax[0].loglog(Ns, ex, "o-", label=label)
    ax[1].loglog(Ns, ns, "o-", label=label)
ax[0].set_xlabel("particles"); ax[0].set_ylabel("execute wall-clock [s]")
ax[1].set_xlabel("particles"); ax[1].set_ylabel("time per particle-step [µs]")
for a in ax:
    a.grid(True, which="both", alpha=0.3)
ax[0].legend(fontsize=8)
fig.suptitle("G0.3 CPU baselines: W10, 10 days, dt 1200 s (720 steps), i5-9400F, exclusive lock")
fig.tight_layout()
fig.savefig(out, dpi=130)
print("written", out)
