"""Case 2 BC10 parity: GPU vs CPU kelp_state dumps (state_day01/10/30.npz), per particle_id.

Usage: parity_case2.py --gpu-dir D --cpu-dir D --out J.json [--md M.md] [--gpu-json G.json --cpu-json C.json]

Reported only (no pass/fail exit code). Thresholds: orchestra/contracts/tolerances.yaml P5.G5.6 parity_report.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import numpy as np

DAYS = (1, 10, 30)
ALIVE = 1  # KelpStatus.ALIVE (src/parcels/kelp/run/interfaces.py, MERGE_SPEC v1.12)
# Separation formula of tests/contract/p2lib.py separation() (tolerances P2 header; a = GPU, b = CPU reference):
# h = hypot(dx, dy), dx = (lon_a - lon_b) * M * cos(lat_b * D2R), dy = (lat_a - lat_b) * M; v = |z_a - z_b|.
# Copied (p2lib needs the P1 fixture); M = 111120.0 as in src/parcels/gpu/step/_cgrid.py (K3), D2R = pi / 180.
M_PER_DEG_LAT = 111120.0
DEG2RAD = np.pi / 180.0
THRESHOLDS_FALLBACK = {"horizontal_m": {"median": 0.1, "p95": 1.0, "max": 10.0},
                       "vertical_m": {"median": 0.01, "p95": 0.1, "max": 1.0}}


def separation(lon_a, lat_a, z_a, lon_b, lat_b, z_b):
    dx = (np.asarray(lon_a, np.float64) - lon_b) * M_PER_DEG_LAT * np.cos(np.asarray(lat_b, np.float64) * DEG2RAD)
    dy = (np.asarray(lat_a, np.float64) - lat_b) * M_PER_DEG_LAT
    return np.hypot(dx, dy), np.abs(np.asarray(z_a, np.float64) - z_b)


def stats(d) -> dict:
    """median, p95 (numpy.percentile linear), max, n over finite values (tests/contract/p0lib.stats)."""
    d = np.asarray(d, np.float64)
    d = d[np.isfinite(d)]
    if d.size == 0:
        return {"max": 0.0, "median": 0.0, "p95": 0.0, "n": 0}
    return {"max": float(d.max()), "median": float(np.median(d)), "p95": float(np.percentile(d, 95)), "n": int(d.size)}


def _bits(a):
    return np.ascontiguousarray(a, dtype=np.float64).view(np.uint64)


def read_thresholds(repo: Path | None = None) -> dict:
    """P5.G5.6 parity_report thresholds from tolerances.yaml (text scan); fallback to the copied values."""
    repo = repo or Path(__file__).resolve().parent.parent
    try:
        text = (repo / "orchestra/contracts/tolerances.yaml").read_text()
        i = text.index("    parity_report:")
        blk = text[i:i + 3000]
        out = {}
        for key in ("horizontal_m", "vertical_m"):
            m = re.search(key + r":\s*\{median:\s*([\d.eE+-]+),\s*p95:\s*([\d.eE+-]+),\s*max:\s*([\d.eE+-]+)\}", blk)
            out[key] = {"median": float(m.group(1)), "p95": float(m.group(2)), "max": float(m.group(3))}
        return out
    except Exception:
        return THRESHOLDS_FALLBACK


def compare_day(gpu_npz, cpu_npz) -> dict:
    g, c = dict(np.load(gpu_npz)), dict(np.load(cpu_npz))
    gid, cid = g["particle_id"], c["particle_id"]
    common, gi, ci = np.intersect1d(gid, cid, return_indices=True)
    res = {"n_gpu": int(gid.size), "n_cpu": int(cid.size), "matched": int(common.size),
           "unmatched_gpu": int(gid.size - common.size), "unmatched_cpu": int(cid.size - common.size)}
    gs, cs = g["kelp_status"][gi], c["kelp_status"][ci]
    gr, cr = g["failure_reason"][gi], c["failure_reason"][ci]
    disagree = (gs != cs) | (gr != cr)
    res["code_agree"] = int((~disagree).sum())
    res["code_disagree"] = int(disagree.sum())
    ids = common[disagree]
    res["code_disagree_ids_first20"] = [int(x) for x in ids[:20]]
    res["code_disagree_examples"] = [{"particle_id": int(common[k]), "gpu": [int(gs[k]), int(gr[k])],
                                      "cpu": [int(cs[k]), int(cr[k])]} for k in np.flatnonzero(disagree)[:20]]
    alive = (gs == ALIVE) & (cs == ALIVE)
    res["alive_both"] = int(alive.sum())
    a = {k: g[k][gi][alive] for k in ("lon", "lat", "z")}
    b = {k: c[k][ci][alive] for k in ("lon", "lat", "z")}
    h, v = separation(a["lon"], a["lat"], a["z"], b["lon"], b["lat"], b["z"])
    res["h"], res["v"] = stats(h), stats(v)
    same = (_bits(a["lon"]) == _bits(b["lon"])) & (_bits(a["lat"]) == _bits(b["lat"])) & (_bits(a["z"]) == _bits(b["z"]))
    res["bit_identical"] = int(same.sum())
    return res


def against(res: dict, thr: dict) -> dict:
    out = {}
    for q, key in (("h", "horizontal_m"), ("v", "vertical_m")):
        for s in ("median", "p95", "max"):
            out[f"{q}_{s}"] = {"value": res[q][s], "threshold": thr[key][s], "within": bool(res[q][s] <= thr[key][s])}
    return out


def _bc9(path):
    if not path:
        return None
    return json.loads(Path(path).read_text()).get("worker", {}).get("bc9") or json.loads(Path(path).read_text()).get("bc9")


def build(gpu_dir, cpu_dir, gpu_json=None, cpu_json=None) -> dict:
    thr = read_thresholds()
    rep = {"gpu_dir": str(gpu_dir), "cpu_dir": str(cpu_dir), "thresholds": thr, "alive_code": ALIVE, "days": {}}
    for d in DAYS:
        name = f"state_day{d:02d}.npz"
        gp, cp = Path(gpu_dir) / name, Path(cpu_dir) / name
        if not (gp.exists() and cp.exists()):
            rep["days"][str(d)] = {"missing": [str(p) for p in (gp, cp) if not p.exists()]}
            continue
        r = compare_day(gp, cp)
        r["vs_thresholds"] = against(r, thr)
        rep["days"][str(d)] = r
    if gpu_json or cpu_json:
        rep["bc9"] = {"gpu": _bc9(gpu_json), "cpu": _bc9(cpu_json)}
    return rep


def to_md(rep: dict) -> str:
    L = ["# Case 2 BC10 parity (GPU vs CPU)", "", f"GPU: {rep['gpu_dir']}  ", f"CPU: {rep['cpu_dir']}", "",
         "Reported only; thresholds from P5.G5.6 parity_report.", "",
         "| day | matched | unmatched g/c | alive both | bit-identical | code agree | code disagree | h med | h p95 | h max | v med | v p95 | v max |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for d, r in rep["days"].items():
        if "missing" in r:
            L.append(f"| {d} | missing {r['missing']} |")
            continue
        L.append(f"| {d} | {r['matched']} | {r['unmatched_gpu']}/{r['unmatched_cpu']} | {r['alive_both']} | {r['bit_identical']} | "
                 f"{r['code_agree']} | {r['code_disagree']} | " + " | ".join(f"{r[q][s]:.6g}" for q in ("h", "v") for s in ("median", "p95", "max")) + " |")
    t = rep["thresholds"]
    L += ["", f"Thresholds: h {t['horizontal_m']}, v {t['vertical_m']}", ""]
    for d, r in rep["days"].items():
        if "vs_thresholds" in r:
            bad = [k for k, x in r["vs_thresholds"].items() if not x["within"]]
            L.append(f"- day {d}: beyond thresholds: {bad or 'none'}; first code disagreements: {r['code_disagree_ids_first20']}")
    if "bc9" in rep:
        L += ["", "BC9 counts", "", "```", json.dumps(rep["bc9"], indent=1), "```"]
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--gpu-dir", required=True)
    p.add_argument("--cpu-dir", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--md")
    p.add_argument("--gpu-json")
    p.add_argument("--cpu-json")
    a = p.parse_args(argv)
    rep = build(a.gpu_dir, a.cpu_dir, a.gpu_json, a.cpu_json)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(rep, indent=1))
    if a.md:
        Path(a.md).write_text(to_md(rep))
    print(to_md(rep))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
