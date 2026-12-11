"""Summarise tools/measure_g54_rss.py runs: per label, per mapping class, Rss (MB) at days 12/20/32 and the least-squares slope MB/day over days 10-32.
    python tools/summarize_g54_rss.py DIR/label1/measure.json DIR/label2/measure.json ...
"""
import json
import sys

import numpy as np


def main(paths):
    for p in paths:
        d = json.load(open(p))
        days = [r for r in d["records"] if r["day"] is not None]
        print(f"== {d['label']} env={d['env']} rc={d['rc']} wall={d['wall_s']:.0f}s device_blob={d['device_blob'][:8]}, {len(days)} day samples")
        if not days:
            continue
        keys = sorted({k for r in days for k in r["classes"]})
        x = np.array([r["day"] for r in days], float)
        sel = x >= 10

        def row(name, y):
            y = np.asarray(y, float)
            sl = np.polyfit(x[sel], y[sel], 1)[0] if sel.sum() > 2 else float("nan")
            at = lambda dd: y[x == dd][0] if (x == dd).any() else float("nan")
            print(f"  {name:14s} d12={at(12):9.1f} d20={at(20):9.1f} d{int(x[-1])}={y[-1]:9.1f}  slope(10-32)={sl:7.2f} /day")

        row("RSS MB", [r["status"]["VmRSS"] / 1024 for r in days])
        row("RssAnon MB", [r["status"].get("RssAnon", 0) / 1024 for r in days])
        row("RssFile MB", [r["status"].get("RssFile", 0) / 1024 for r in days])
        for k in keys:
            row(k + " MB", [r["classes"].get(k, {}).get("rss_kb", 0) / 1024 for r in days])
        row("threads", [r["status"]["Threads"] for r in days])
        row("n_arenas", [r["n_arenas"] for r in days])
        row("n_arena_resid", [r["n_arenas_resident"] for r in days])
        row("n_stack_maps", [r["classes"].get("thread_stack", {}).get("n", 0) for r in days])
        row("n_anon_other", [r["classes"].get("anon_other", {}).get("n", 0) for r in days])
        print("  RSS by day:", " ".join(f"{r['status']['VmRSS'] / 1024:.0f}" for r in days))


if __name__ == "__main__":
    main(sys.argv[1:])
