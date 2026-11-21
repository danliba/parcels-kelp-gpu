"""G1.5 report: Mercator regularity of the Peru crop mesh (tolerances.yaml P1.G1.5 report_contents, OPEN-9).

Reads the derived mesh (F and T points, float64) and reports m1-m4, each maximum with its (j, i) and lat/lon, and the
verdict rule (yes iff m1 <= 1e-6 deg and m2, m3, m4 <= 1e-4). Numbers only; nothing is decided here.

Writes <out>/P1-G1.5-mercator.md and .json; refuses to overwrite existing files.
Run:  orchestra/bin/run python tools/report_g15_mercator.py --out <dir> [--derived ~/data/derived/p0]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p0_common as pc  # noqa: E402

NAME = "P1-G1.5-mercator"
R_EARTH = 6371229.0          # NEMO ra, m
TOL_M1 = 1e-6                # deg
TOL_REL = 1e-4               # m2, m3, m4


def gitrev() -> str:
    try:
        root = Path(__file__).resolve().parents[1]
        h = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True, check=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain", "--", "src", "tools"], cwd=root, capture_output=True,
                               text=True, check=True).stdout.strip()
        return h + ("-dirty" if dirty else "")
    except Exception:  # noqa: BLE001
        return "unknown"


def loc(x: np.ndarray, glam: np.ndarray, gphi: np.ndarray, label: str, jshift: int = 0) -> dict:
    """Maximum of the non-negative array x with its (j, i) and the lat/lon of the grid point (glam, gphi) there."""
    j, i = np.unravel_index(int(np.argmax(x)), x.shape)
    return {"what": label, "value": float(x[j, i]), "j": int(j), "i": int(i),
            "lat": float(gphi[j, i]), "lon": float(glam[j, i])}


def main() -> None:
    t0 = time.time()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", required=True, type=Path, help="output directory (files are never overwritten)")
    ap.add_argument("--derived", type=Path, default=Path.home() / "data" / "derived" / "p0")
    args = ap.parse_args()
    out, der = args.out.expanduser(), args.derived.expanduser()
    md_p, js_p = out / f"{NAME}.md", out / f"{NAME}.json"
    pc.refuse_existing(md_p, js_p)
    out.mkdir(parents=True, exist_ok=True)

    mesh_p = der / pc.MESH_REL
    with pc.open_nc(mesh_p) as d:
        v = {k: np.asarray(d[k][:], dtype=np.float64) for k in ("glamf", "gphif", "glamt", "gphit", "e1t", "e2t")}
    glamf, gphif, glamt, gphit, e1t, e2t = (v[k] for k in ("glamf", "gphif", "glamt", "gphit", "e1t", "e2t"))
    ny, nx = glamf.shape

    # (m1) separability
    m1 = [loc(np.abs(glamf - glamf[0:1, :]), glamf, gphif, "F: abs(glamf[j, i] - glamf[0, i]) (deg)"),
          loc(np.abs(gphif - gphif[:, 0:1]), glamf, gphif, "F: abs(gphif[j, i] - gphif[j, 0]) (deg)"),
          loc(np.abs(glamt - glamt[0:1, :]), glamt, gphit, "T: abs(glamt[j, i] - glamt[0, i]) (deg)"),
          loc(np.abs(gphit - gphit[:, 0:1]), glamt, gphit, "T: abs(gphit[j, i] - gphit[j, 0]) (deg)")]
    m1_max = max(m1, key=lambda r: r["value"])

    # (m2) uniform zonal spacing along row 0 of the F points
    dlam = np.diff(glamf[0])
    med = float(np.median(dlam))
    rel2 = np.abs(dlam - med) / med
    i2 = int(np.argmax(rel2))
    m2 = {"what": "max over i of abs(dlam_i - median dlam) / median dlam", "value": float(rel2[i2]), "j": 0, "i": i2,
          "lat": float(gphif[0, i2]), "lon": float(glamf[0, i2]), "median_dlam_deg": med,
          "dlam_min_deg": float(dlam.min()), "dlam_max_deg": float(dlam.max()),
          "note": "location is F(0, i): the interval between F(0, i) and F(0, i+1)"}
    dlam_rad = np.deg2rad(med)

    # (m3) Mercator meridional spacing along column 0 of the F points
    phi = np.deg2rad(gphif[:, 0])
    Y = np.log(np.tan(np.pi / 4 + phi / 2))
    rel3 = np.abs(np.diff(Y) - dlam_rad) / dlam_rad
    j3 = int(np.argmax(rel3))
    m3 = {"what": "max over j of abs((Y[j+1] - Y[j]) - dlam_rad) / dlam_rad, dlam_rad = radians(median dlam)",
          "value": float(rel3[j3]), "j": j3, "i": 0, "lat": float(gphif[j3, 0]), "lon": float(glamf[j3, 0]),
          "note": "location is F(j, 0): the interval between F(j, 0) and F(j+1, 0)"}

    # (m4) scale factors at the T points
    e_merc = R_EARTH * np.cos(np.deg2rad(gphit)) * dlam_rad
    m4a = loc(np.abs(e1t - e_merc) / e1t, glamt, gphit, "max relative abs(e1t - R cos(phi_t) dlam_rad) / e1t")
    m4b = loc(np.abs(e2t - e1t) / e1t, glamt, gphit, "max relative abs(e2t - e1t) / e1t")
    m4 = max((m4a, m4b), key=lambda r: r["value"])

    c = {"m1": m1_max["value"] <= TOL_M1, "m2": m2["value"] <= TOL_REL, "m3": m3["value"] <= TOL_REL,
         "m4": m4["value"] <= TOL_REL}
    verdict = all(c.values())
    dim = max((("m2", m2), ("m3", m3), ("m4", m4)), key=lambda kv: kv[1]["value"])

    inputs = {"mesh": {"path": str(mesh_p), "sha256": pc.sha256_file(mesh_p)}}
    doc = {"report": NAME, "fork_commit": gitrev(), "runtime_s": time.time() - t0, "inputs": inputs,
           "shape": [ny, nx], "R_m": R_EARTH, "thresholds": {"m1_deg": TOL_M1, "m2_m3_m4_relative": TOL_REL},
           "m1": {"max": m1_max, "parts": m1}, "m2": m2, "m3": m3, "m4": {"max": m4, "parts": [m4a, m4b]},
           "pass": c, "verdict_regular_mercator": verdict,
           "max_deviation": {"m1_deg": m1_max["value"], "largest_dimensionless": {"which": dim[0], **dim[1]}}}
    js_p.write_text(json.dumps(doc, indent=1))

    def row(name, r):
        return (f"| {name} | {r['value']:.4e} | ({r['j']}, {r['i']}) | {r['lat']:.6f} | {r['lon']:.6f} |")
    L = ["# P1-G1.5 Mercator regularity of the Peru crop mesh\n",
         "Numbers only; the verdict is the OPEN-9 rule applied to them.\n",
         f"- Mesh: `{mesh_p}` (sha256 {inputs['mesh']['sha256']}), {ny} x {nx}, float64, F and T points.",
         f"- Fork commit: {gitrev()}. Runtime: {time.time() - t0:.1f} s.",
         f"- R = {R_EARTH:.0f} m (NEMO ra). Median dlam = {med:.12f} deg (min {dlam.min():.12f}, max {dlam.max():.12f}).\n",
         "| quantity | max | (j, i) | lat (deg N) | lon (deg E) |", "|---|---|---|---|---|"]
    for r in m1:
        L.append(row("m1 " + r["what"], r))
    L.append(row("m1 (largest of the four, deg)", m1_max))
    L.append(row("m2 " + m2["what"], m2))
    L.append(row("m3 " + m3["what"], m3))
    L.append(row("m4 " + m4a["what"], m4a))
    L.append(row("m4 " + m4b["what"], m4b))
    L.append(row("m4 (largest of the two)", m4))
    L += ["", "Location of m2 and m3: the F point at the start of the interval (see the JSON `note`); of m4 and the T parts "
          "of m1: the T point.\n",
          "## Verdict (OPEN-9: yes iff m1 <= 1e-6 deg and m2, m3, m4 <= 1e-4)\n",
          f"| criterion | threshold | value | holds |\n|---|---|---|---|",
          f"| m1 | 1e-6 deg | {m1_max['value']:.4e} deg | {c['m1']} |",
          f"| m2 | 1e-4 | {m2['value']:.4e} | {c['m2']} |",
          f"| m3 | 1e-4 | {m3['value']:.4e} | {c['m3']} |",
          f"| m4 | 1e-4 | {m4['value']:.4e} | {c['m4']} |", "",
          f"Regular Mercator mesh: **{'yes' if verdict else 'no'}**. Max deviation: m1 = {m1_max['value']:.4e} deg; "
          f"largest of m2, m3, m4 = {dim[1]['value']:.4e} ({dim[0]}) at (j, i) = ({dim[1]['j']}, {dim[1]['i']}), "
          f"lat {dim[1]['lat']:.6f}, lon {dim[1]['lon']:.6f}."]
    md_p.write_text("\n".join(L) + "\n")
    print("\n".join(L[-3:]))
    print(f"runtime {time.time() - t0:.1f} s")


if __name__ == "__main__":
    main()
