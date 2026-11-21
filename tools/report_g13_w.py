"""G1.3 report: continuity W (a) against GLORYS vovecrtz (b) on the Peru crop (tolerances.yaml P1.G1.3 report_contents).

a = fork ``w_from_continuity`` on the conversion fluxes (``parcels.kelp.interfaces.face_velocities`` / ``face_fluxes``
of the W10 grid_U / grid_V), positive down. b = GLORYS vovecrtz of the W10 grid_W, decoded per MERGE_SPEC v1.7 L2 and
negated to positive down. Interfaces 0..49 at derived wet W points (k < nlev, element cells; the rule-4 cells R and
the frame are nlev == 0 and so excluded), W10 records 0..10 and their mean.

Reports numbers only: no w_source / w_surface proposal (the conductor proposes, the human decides, OPEN-3).

Writes <out>/P1-G1.3-w-comparison.md, .json and the PNG maps; refuses to overwrite existing files.
Run:  orchestra/bin/run python tools/report_g13_w.py --out <dir> [--derived ~/data/derived/p0]
Uses the fork only through parcels.kelp.interfaces and parcels.gpu.interfaces; never imports kelp.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import netCDF4  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p0_common as pc  # noqa: E402

from parcels.gpu import interfaces as gi  # noqa: E402
from parcels.kelp import interfaces as ki  # noqa: E402

NAME = "P1-G1.3-w-comparison"
K = 50
NREC = 11
MAP_K = (0, 1, 2, 5, 10, 20, 30)
PROXY_LABEL = "river-mouth proxy (coastal, vosaline < 34.0 PSU, record 0)"
REGIONS = ("top layers (k = 0..4)", "shelf (H < 200 m)", "slope (200-2000 m)", "deep (> 2000 m)", PROXY_LABEL)
SALINITY_LIMIT = 34.0


# ------------------------------------------------------------------------------------------------------ statistics
def stats(a: np.ndarray, b: np.ndarray) -> dict:
    """Statistics of two 1-D arrays of valid points (m/s)."""
    n = int(a.size)
    if n == 0:
        return {"n": 0}
    d = np.abs(a - b)
    rms_a = float(np.sqrt(np.mean(a * a)))
    rms_b = float(np.sqrt(np.mean(b * b)))
    sa, sb = a.std(), b.std()
    corr = float(np.mean((a - a.mean()) * (b - b.mean())) / (sa * sb)) if sa > 0 and sb > 0 else None
    p95 = float(np.percentile(d, 95))
    return {"n": n, "median_abs_diff": float(np.median(d)), "p95_abs_diff": p95, "max_abs_diff": float(d.max()),
            "rms_a": rms_a, "rms_b": rms_b, "corr": corr,
            "p95_over_rms_b": (p95 / rms_b) if rms_b > 0 else None}


def abs_stats(x: np.ndarray) -> dict:
    if x.size == 0:
        return {"n": 0}
    x = np.abs(x)
    return {"n": int(x.size), "median": float(np.median(x)), "p95": float(np.percentile(x, 95)), "max": float(x.max())}


def argmax_loc(x2d: np.ndarray, valid: np.ndarray) -> list:
    v = np.where(valid, np.abs(x2d), -1.0)
    j, i = np.unravel_index(int(np.argmax(v)), v.shape)
    return [int(j), int(i)]


# ------------------------------------------------------------------------------------------------------ data access
def read_rec(path: Path, var: str, rec: int, kind: str) -> np.ndarray:
    """One raw record of T/S/W decoded per MERGE_SPEC v1.7 L2 (float32, land NaN)."""
    with pc.open_nc(path) as d:
        v = d[var]
        fill = float(v.getncattr("_FillValue")) if "_FillValue" in v.ncattrs() else None
        raw = np.asarray(v[rec])
    return ki.decode_land(raw, kind, fill)


def divergence(fu: np.ndarray, fv: np.ndarray, nlev: np.ndarray) -> np.ndarray:
    """Net horizontal outflow of every cell, m^3/s, zero at k >= nlev (the quantity continuity integrates)."""
    div = fu + fv
    div[:, :, 1:] -= fu[:, :, :-1]
    div[:, 1:, :] -= fv[:, :-1, :]
    div[np.arange(K)[:, None, None] >= nlev[None]] = 0.0
    return div


def cell_residual(w: np.ndarray, div: np.ndarray, area: np.ndarray) -> np.ndarray:
    """(area * (w[k] - w[k+1]) - div[k]) / area, m/s, for a positive-down w (K+1, ny, nx): zero for an exactly
    non-divergent w. Meaningful at wet cells only (the caller masks)."""
    return (area[None] * (w[:-1] - w[1:]) - div) / area[None]


# ----------------------------------------------------------------------------------------------------------- maps
def draw_maps(path: Path, a, b, wet3, zw, mesh, proxy, title):
    ny, nx = mesh.nlev.shape
    fig, axes = plt.subplots(len(MAP_K), 3, figsize=(17, 4.4 * len(MAP_K)))
    cm = plt.get_cmap("RdBu_r").copy()
    cm.set_bad("0.85")
    pj, pi = np.nonzero(proxy)
    for r, k in enumerate(MAP_K):
        wk = wet3[k]
        ak = np.where(wk, a[k], np.nan)
        bk = np.where(wk & np.isfinite(b[k]), b[k], np.nan)
        dk = ak - bk
        vm = max(float(np.nanpercentile(np.abs(np.concatenate([ak[wk], bk[np.isfinite(bk)]])), 99)), 1e-12)
        vd = max(float(np.nanpercentile(np.abs(dk[np.isfinite(dk)]), 99)), 1e-12)
        for c, (arr, vmax, lab) in enumerate(((ak, vm, "a continuity"), (bk, vm, "b GLORYS (negated)"),
                                              (dk, vd, "a - b"))):
            ax = axes[r, c]
            im = ax.imshow(arr, origin="lower", cmap=cm, vmin=-vmax, vmax=vmax, aspect="equal")
            if c == 2 and pj.size:
                ax.plot(pi, pj, ",", color="k", alpha=0.6)
            ax.set_title(f"{lab}, k = {k} (zw[{k}] = {zw[k]:.2f} m), m/s", fontsize=9)
            ax.set_xlabel("i")
            ax.set_ylabel("j")
            fig.colorbar(im, ax=ax, shrink=0.8)
    fig.suptitle(f"{title}; positive down; black dots in the a - b panels: {PROXY_LABEL}, "
                 f"{int(proxy.sum())} columns", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.99))
    fig.savefig(path, dpi=60)
    plt.close(fig)


def draw_surface(path: Path, a0, b0, wet2, proxy, tags):
    fig, axes = plt.subplots(len(tags), 3, figsize=(17, 4.4 * len(tags)), squeeze=False)
    cm = plt.get_cmap("RdBu_r").copy()
    cm.set_bad("0.85")
    pj, pi = np.nonzero(proxy)
    for r, tag in enumerate(tags):
        a, b = a0[tag], b0[tag]
        ak = np.where(wet2, a, np.nan)
        bk = np.where(wet2 & np.isfinite(b), b, np.nan)
        dk = ak - bk
        vm = max(float(np.nanpercentile(np.abs(np.concatenate([ak[wet2], bk[np.isfinite(bk)]])), 99)), 1e-12)
        vd = max(float(np.nanpercentile(np.abs(dk[np.isfinite(dk)]), 99)), 1e-12)
        for c, (arr, vmax, lab) in enumerate(((ak, vm, "continuity w[0]"), (bk, vm, "GLORYS W at depthw = 0, negated"),
                                              (dk, vd, "residual w[0] - W(0)"))):
            ax = axes[r, c]
            im = ax.imshow(arr, origin="lower", cmap=cm, vmin=-vmax, vmax=vmax)
            if c == 2 and pj.size:
                ax.plot(pi, pj, ",", color="k", alpha=0.6)
            ax.set_title(f"{tag}: {lab}, m/s", fontsize=9)
            fig.colorbar(im, ax=ax, shrink=0.8)
    fig.suptitle(f"Surface residual (positive down); black dots: {PROXY_LABEL}, {int(proxy.sum())} columns", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.99))
    fig.savefig(path, dpi=60)
    plt.close(fig)


def draw_nondiv(path: Path, nd, wet2, proxy, tags):
    fig, axes = plt.subplots(1, len(tags), figsize=(8.5 * len(tags), 5), squeeze=False)
    cm = plt.get_cmap("RdBu_r").copy()
    cm.set_bad("0.85")
    pj, pi = np.nonzero(proxy)
    for c, tag in enumerate(tags):
        x = np.where(wet2, nd[tag], np.nan)
        vm = max(float(np.nanpercentile(np.abs(x[wet2]), 99)), 1e-12)
        ax = axes[0, c]
        im = ax.imshow(x, origin="lower", cmap=cm, vmin=-vm, vmax=vm)
        if pj.size:
            ax.plot(pi, pj, ",", color="k", alpha=0.6)
        ax.set_title(f"{tag}: column-integrated non-divergence of b, (b[0] - sum div / area), m/s", fontsize=9)
        fig.colorbar(im, ax=ax, shrink=0.8)
    fig.suptitle(f"b on the fork's mesh (floor = 0); black dots: {PROXY_LABEL}, {int(proxy.sum())} columns", fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(path, dpi=60)
    plt.close(fig)


# ------------------------------------------------------------------------------------------------------- markdown
def fnum(x, fmt="{:.3e}"):
    return "-" if x is None else fmt.format(x)


def stat_row(label, s):
    if s["n"] == 0:
        return f"| {label} | 0 | - | - | - | - | - | - | - |"
    return (f"| {label} | {s['n']} | {fnum(s['median_abs_diff'])} | {fnum(s['p95_abs_diff'])} | "
            f"{fnum(s['max_abs_diff'])} | {fnum(s['rms_a'])} | {fnum(s['rms_b'])} | {fnum(s['corr'], '{:.4f}')} | "
            f"{fnum(s['p95_over_rms_b'], '{:.3e}')} |")


STAT_HEAD = ("| {what} | n | median abs(a-b) | p95 abs(a-b) | max abs(a-b) | rms(a) | rms(b) | corr(a,b) | "
             "p95 abs(a-b)/rms(b) |\n|---|---|---|---|---|---|---|---|---|")


# ------------------------------------------------------------------------------------------------------------ main
def main() -> None:
    t0 = time.time()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", required=True, type=Path, help="output directory (files are never overwritten)")
    ap.add_argument("--derived", type=Path, default=Path.home() / "data" / "derived" / "p0")
    ap.add_argument("--nrec", type=int, default=NREC, help="records to use (default 11 = W10; smaller for a smoke run)")
    args = ap.parse_args()
    out = args.out.expanduser()
    der = args.derived.expanduser()
    md_p, js_p = out / f"{NAME}.md", out / f"{NAME}.json"
    pngs = {"rec0": out / "P1-G1.3-maps-record0.png", "mean": out / "P1-G1.3-maps-mean.png",
            "surf": out / "P1-G1.3-surface-residual.png", "nondiv": out / "P1-G1.3-nondivergence.png"}
    pc.refuse_existing(md_p, js_p, *pngs.values())
    out.mkdir(parents=True, exist_ok=True)

    mesh_p = der / pc.MESH_REL
    fp = {g: der / pc.forcing_rel("w10", g) for g in "TUVW"}
    mesh = ki.convert_mesh(mesh_p)
    nlev, area, zw = mesh.nlev, mesh.area, mesh.zw
    ny, nx = nlev.shape
    wet3 = np.arange(K)[:, None, None] < nlev[None]          # interfaces 0..49 at wet W points (element cells)
    wet2 = nlev > 0
    H = gi.column_depth(zw, nlev, mesh.e3b)
    d_if = gi.interface_depth(zw, nlev, mesh.e3b)

    # coast subset (MERGE_SPEC section 8) from the derived surface mask; river-mouth proxy from W10 grid_T record 0
    with pc.open_nc(mesh_p) as dm:
        tmask0 = np.asarray(dm["tmask"][0]) > 0
    land = np.pad(~tmask0, 1, constant_values=False)       # outside the crop is not land
    coast = np.zeros_like(tmask0)
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            if dj or di:
                coast |= land[1 + dj:1 + dj + ny, 1 + di:1 + di + nx]
    coast &= tmask0
    sal0 = read_rec(fp["T"], "vosaline", 0, "S")[0]
    sal_ok = np.isfinite(sal0)
    proxy = coast & wet2 & sal_ok & (sal0 < SALINITY_LIMIT)
    n_proxy = int(proxy.sum())
    n_coast_wet = int((coast & wet2).sum())
    n_coast_nan_salinity = int((coast & wet2 & ~sal_ok).sum())

    region3 = {
        REGIONS[0]: wet3 & (np.arange(K)[:, None, None] < 5),
        REGIONS[1]: wet3 & ((H < 200.0) & wet2)[None],
        REGIONS[2]: wet3 & ((H >= 200.0) & (H <= 2000.0) & wet2)[None],
        REGIONS[3]: wet3 & ((H > 2000.0) & wet2)[None],
        REGIONS[4]: wet3 & proxy[None],
    }
    ncol = {REGIONS[0]: int(wet2.sum()), REGIONS[1]: int(((H < 200.0) & wet2).sum()),
            REGIONS[2]: int(((H >= 200.0) & (H <= 2000.0) & wet2).sum()), REGIONS[3]: int(((H > 2000.0) & wet2).sum()),
            REGIONS[4]: n_proxy}

    # ------------------------------------------------------------------------------------------ per-record fields
    sumA = np.zeros((K + 1, ny, nx))
    sumB = np.zeros((K, ny, nx))
    sumBfloor = np.zeros((ny, nx))
    res: dict = {}
    keep: dict = {}
    w7_all: dict = {}
    combos = [("continuity", "residual", gi.WSource.CONTINUITY, gi.WSurface.RESIDUAL, "KELP"),
              ("file", "fixw", gi.WSource.FILE, gi.WSurface.FIXW, "the human's W_YYYY-MMfc.nc practice"),
              ("file", "residual", gi.WSource.FILE, gi.WSurface.RESIDUAL, "stock Parcels"),
              ("continuity", "fixw", gi.WSource.CONTINUITY, gi.WSurface.FIXW, "new")]
    nrec = args.nrec
    wet_nan_counts = {}

    def analyse(tag, a, b, div, bfloor):
        """a (K+1, ...) continuity, b (K, ...) file W positive down with NaN at land markers; bfloor (ny, nx) raw
        negated file value at k = nlev (0 on land)."""
        valid3 = wet3 & np.isfinite(b)
        per_if = []
        for k in range(K):
            m = valid3[k]
            s = stats(a[k][m], b[k][m])
            s["k"] = k
            s["zw"] = float(zw[k])
            per_if.append(s)
        reg = {}
        for name, m3 in region3.items():
            m = m3 & valid3
            s = stats(a[:K][m], b[m])
            s["n_columns"] = ncol[name]
            reg[name] = s
        allp = stats(a[:K][valid3], b[valid3])
        # surface residual
        m0 = wet2 & np.isfinite(b[0])
        r0 = a[0] - b[0]
        sr = abs_stats(r0[m0])
        sr["max_loc_ji"] = argmax_loc(r0, m0)
        sr["signed_median"] = float(np.median(r0[m0]))
        sr["rms_a0"] = float(np.sqrt(np.mean(a[0][m0] ** 2)))
        sr["rms_b0"] = float(np.sqrt(np.mean(b[0][m0] ** 2)))
        sr["proxy"] = abs_stats(r0[m0 & proxy])
        # (5) non-divergence of b with the floor interface = 0 (the seam W3 convention): the file W as the fork sees it
        bz = np.where(np.isfinite(b), b, 0.0)
        bw = np.zeros((K + 1, ny, nx))
        bw[:K] = np.where(wet3, bz, 0.0)
        cell = np.where(wet3, cell_residual(bw, div, area)[:K], 0.0)
        colsum = cell.sum(axis=0)                        # sum over k of (area dw - div)/area, m/s
        colsum_tel = bw[0] - div.sum(axis=0) / area      # telescoped form, identity check
        sumabs = np.abs(div).sum(axis=0) / area
        nd = {"column_m_per_s": abs_stats(colsum[wet2]),
              "column_m3_per_s": abs_stats((colsum * area)[wet2]),
              "column_over_sum_abs_div": abs_stats((colsum / np.where(sumabs > 0, sumabs, np.nan))[wet2 & (sumabs > 0)]),
              "identity_max_abs_telescoped_minus_summed": float(np.abs(colsum - colsum_tel)[wet2].max()),
              "equals_surface_residual_max_abs_diff": float(np.abs(colsum - (b[0] - a[0]))[wet2 & np.isfinite(b[0])].max()),
              "cell_m_per_s": abs_stats(cell[wet3]),
              "column_max_loc_ji": argmax_loc(colsum, wet2),
              "file_floor_value_at_k_nlev_abs": abs_stats(bfloor[wet2])}
        # with the file's own floor value instead of 0: the column telescopes to b[0] - b_raw[nlev] - sum div / area
        col_raw = bw[0] - bfloor - div.sum(axis=0) / area
        nd["column_with_file_floor_value_m_per_s"] = abs_stats(col_raw[wet2])
        per_cell_if = []
        for k in (0, 1, 2, 5, 10, 20, 30):
            per_cell_if.append({"k": k, **abs_stats(cell[k][wet3[k]])})
        nd["cell_m_per_s_at_map_interfaces"] = per_cell_if
        res[tag] = {"all_wet_interfaces": allp, "per_interface": per_if, "regions": reg, "surface_residual": sr,
                    "nondivergence_b": nd}
        keep[tag] = {"colsum": colsum}

    # W7 helper
    def w7(a_cont, b_up_f32, div):
        rows = []
        w_ref = None
        for src, surf, s_e, f_e, who in combos:
            if s_e is gi.WSource.CONTINUITY:
                w = gi.w_at_seam(a_cont, None, s_e, f_e, d_if, H, nlev)
            else:
                w = gi.w_at_seam(None, b_up_f32, s_e, f_e, d_if, H, nlev)
            if w_ref is None:
                w_ref = w
            cell = cell_residual(w, div, area)
            colm = (w[0] - div.sum(axis=0) / area)
            below = np.arange(K + 1)[:, None, None] >= nlev[None]
            wet_if = ~below
            wet_if[0] &= wet2
            wet_if[:, ~wet2] = False
            rows.append({
                "source": src, "surface": surf, "label": who,
                "w0_abs": abs_stats(w[0][wet2]),
                "cell_divergence_m_per_s": abs_stats(cell[wet3]),
                "column_divergence_m_per_s": abs_stats(colm[wet2]),
                "rms_diff_from_continuity_residual": float(np.sqrt(np.mean((w - w_ref)[wet_if] ** 2))),
                "max_abs_at_k_ge_nlev": float(np.abs(w[below]).max()) if below.any() else 0.0,
                "rms_w": float(np.sqrt(np.mean(w[wet_if] ** 2))),
            })
        return rows

    for r in range(nrec):
        u, v = ki.face_velocities(fp["U"], fp["V"], r, mesh)
        fu, fv = ki.face_fluxes(u, v, mesh)
        a = gi.w_from_continuity(fu, fv, area, nlev)
        div = divergence(fu, fv, nlev)
        wdec = read_rec(fp["W"], "vovecrtz", r, "W")                     # float32 (K, ny, nx), land NaN
        b = -wdec.astype(np.float64)
        wet_nan_counts[r] = int((wet3 & ~np.isfinite(b)).sum())
        kk = np.minimum(nlev, K - 1)
        bfloor = np.where(wet2, np.take_along_axis(b, kk[None], axis=0)[0], 0.0)
        bfloor = np.where(np.isfinite(bfloor), bfloor, 0.0)
        analyse(f"record {r}", a, b, div, bfloor)
        w7_all[r] = w7(a, np.nan_to_num(wdec, nan=0.0).astype(np.float32), div)
        sumA += a
        sumB += b
        sumBfloor += bfloor
        if r == 0:
            keep["rec0"] = (a.copy(), b.copy(), div.copy())
            keep["a0"] = {"record 0": a[0].copy()}
            keep["b0"] = {"record 0": b[0].copy()}
        print(f"record {r} done, {time.time() - t0:.0f} s", flush=True)
    a_m, b_m = sumA / nrec, sumB / nrec
    # the divergence is linear in the records: the mean divergence is area * (a_m[k] - a_m[k+1]) at wet cells
    div_m = (area[None] * (a_m[:-1] - a_m[1:]))
    div_m[np.arange(K)[:, None, None] >= nlev[None]] = 0.0
    analyse("mean", a_m, b_m, div_m, sumBfloor / nrec)
    keep["a0"]["mean"] = a_m[0]
    keep["b0"]["mean"] = b_m[0]
    seconds_compute = time.time() - t0

    # -------------------------------------------------------------------------------------------------------- PNGs
    a0r, b0r, _ = keep["rec0"]
    draw_maps(pngs["rec0"], a0r, b0r, wet3, zw, mesh, proxy, "Record 0")
    draw_maps(pngs["mean"], a_m, b_m, wet3, zw, mesh, proxy, f"Mean of W10 records 0-{nrec - 1}")
    draw_surface(pngs["surf"], keep["a0"], keep["b0"], wet2, proxy, ["record 0", "mean"])
    draw_nondiv(pngs["nondiv"], {t: keep[t]["colsum"] for t in ("record 0", "mean")}, wet2, proxy, ["record 0", "mean"])

    # ------------------------------------------------------------------------------------------------- markdown
    L: list[str] = []
    L.append("# P1-G1.3 W comparison: continuity W (a) against GLORYS vovecrtz (b)\n")
    L.append("Numbers only. No w_source / w_surface proposal is made here (OPEN-3).\n")
    L.append("- a = fork `w_from_continuity` on `face_fluxes(face_velocities(W10 grid_U, grid_V))`, positive down, m/s.")
    L.append("- b = W10 grid_W `vovecrtz` decoded per MERGE_SPEC v1.7 L2, negated to positive down, m/s.")
    L.append(f"- Points: interfaces k = 0..49 at derived wet W points (k < nlev, element cells; rule-4 cells R and the "
             f"frame excluded), W10 records 0..{nrec - 1} and their mean. Wet columns: {int(wet2.sum())}; wet interfaces: "
             f"{int(wet3.sum())}.")
    L.append(f"- Fork commit: {gitrev()}. Runtime: {time.time() - t0:.0f} s.")
    L.append(f"- Wet W points with a land marker in b (refused by MERGE_SPEC v1.7 L3 from Phase 2; excluded here): "
             f"{sum(wet_nan_counts.values())} over the records ({wet_nan_counts}).")
    L.append(f"- {PROXY_LABEL}: {n_proxy} columns (of {n_coast_wet} coastal wet columns; {n_coast_nan_salinity} of those "
             f"have a land marker in vosaline at the surface).")
    L.append("- Files: " + ", ".join(f"`{p.name}`" for p in pngs.values()) + ".\n")
    L.append("## (1) Maps\n")
    L.append("Captions: depths zw[k] = " + ", ".join(f"k = {k}: {zw[k]:.2f} m" for k in MAP_K) + ".\n")
    L.append(f"- `{pngs['rec0'].name}`: record 0, rows k = {list(MAP_K)}, columns a, b, a - b (m/s, positive down). "
             f"Black dots in the a - b panels: {PROXY_LABEL}, {n_proxy} columns.")
    L.append(f"- `{pngs['mean'].name}`: mean of records 0-{nrec - 1}, same layout and same labelling "
             f"({PROXY_LABEL}, {n_proxy} columns).\n")
    tags = ["record 0", "mean"]
    L.append("## (2) Per interface (all wet columns)\n")
    for tag in tags:
        L.append(f"### {tag}\n")
        L.append(STAT_HEAD.format(what="k (zw, m)"))
        for s in res[tag]["per_interface"]:
            L.append(stat_row(f"{s['k']} ({s['zw']:.1f})", s))
        L.append(stat_row("all wet interfaces", res[tag]["all_wet_interfaces"]))
        L.append("")
    L.append("Per interface for records 1..%d: see the JSON (`records[...]['per_interface']`).\n" % (nrec - 1))
    L.append("## (3) Per region\n")
    L.append("Regions: top layers = k 0..4 at all wet columns; shelf H < 200 m; slope 200-2000 m; deep > 2000 m "
             "(H = `column_depth`, all wet interfaces of those columns); proxy as labelled. Column counts in the label.\n")
    for tag in tags:
        L.append(f"### {tag}\n")
        L.append(STAT_HEAD.format(what="region"))
        for name in REGIONS:
            L.append(stat_row(f"{name}; {ncol[name]} columns", res[tag]["regions"][name]))
        L.append("")
    L.append("### p95 abs(a-b) per region, every record\n")
    L.append("| record | " + " | ".join(f"{n}; {ncol[n]} columns" for n in REGIONS) + " | all |")
    L.append("|---|" + "---|" * (len(REGIONS) + 1))
    for r in range(nrec):
        s = res[f"record {r}"]
        L.append(f"| {r} | " + " | ".join(fnum(s["regions"][n].get("p95_abs_diff")) for n in REGIONS) + " | "
                 + fnum(s["all_wet_interfaces"]["p95_abs_diff"]) + " |")
    L.append("")
    L.append("## (4) Surface residual (continuity w[0] against GLORYS W at depthw = 0, negated)\n")
    L.append("Fix_W treats the GLORYS W at depthw = 0 as deta/dt. Statistics of abs(w[0] - W(0)) at wet columns, m/s.\n")
    L.append(f"| record | n | median | p95 | max | (j, i) of max | signed median | rms w[0] | rms W(0) | "
             f"{PROXY_LABEL}: median / p95 / max ({n_proxy} columns) |\n|---|---|---|---|---|---|---|---|---|---|")
    for tag in [f"record {r}" for r in range(nrec)] + ["mean"]:
        s = res[tag]["surface_residual"]
        p = s["proxy"]
        L.append(f"| {tag} | {s['n']} | {fnum(s['median'])} | {fnum(s['p95'])} | {fnum(s['max'])} | {s['max_loc_ji']} | "
                 f"{fnum(s['signed_median'])} | {fnum(s['rms_a0'])} | {fnum(s['rms_b0'])} | "
                 + (f"{fnum(p['median'])} / {fnum(p['p95'])} / {fnum(p['max'])}" if p["n"] else "-") + " |")
    L.append(f"\nMap: `{pngs['surf'].name}` (record 0 and mean; black dots: {PROXY_LABEL}, {n_proxy} columns).\n")
    L.append("## (5) Column-integrated non-divergence of b on the fork's mesh\n")
    L.append("b is taken as the seam hands it over (floor interface and below = 0). For every cell, "
             "e[k] = (area * (b[k] - b[k+1]) - div[k]) / area, with div the net horizontal outflow of the conversion "
             "fluxes, is zero for a non-divergent W (a gives zero by construction). Column integral = sum over k of e[k] "
             "(m/s); by telescoping it equals b[0] - a[0] (identity check below). 'with file floor value' keeps "
             "the file's own value at k = nlev instead of 0.\n")
    L.append("| record | column abs median | column p95 | column max | (j, i) of max | column max / sum abs div: p95 | "
             "cell abs p95 | cell abs max | file value at k = nlev: p95 / max | with file floor value: p95 / max | "
             "identity max diff |\n|---|---|---|---|---|---|---|---|---|---|---|")
    for tag in [f"record {r}" for r in range(nrec)] + ["mean"]:
        n = res[tag]["nondivergence_b"]
        c, cr, cl = n["column_m_per_s"], n["column_over_sum_abs_div"], n["cell_m_per_s"]
        fl, wf = n["file_floor_value_at_k_nlev_abs"], n["column_with_file_floor_value_m_per_s"]
        L.append(f"| {tag} | {fnum(c['median'])} | {fnum(c['p95'])} | {fnum(c['max'])} | {n['column_max_loc_ji']} | "
                 f"{fnum(cr['p95'])} | {fnum(cl['p95'])} | {fnum(cl['max'])} | {fnum(fl['p95'])} / {fnum(fl['max'])} | "
                 f"{fnum(wf['p95'])} / {fnum(wf['max'])} | {n['equals_surface_residual_max_abs_diff']:.2e} |")
    L.append(f"\nMap: `{pngs['nondiv'].name}`. Cell non-divergence of b at the map interfaces, record 0 (abs, m/s):\n")
    L.append("| k | median | p95 | max |\n|---|---|---|---|")
    for c in res["record 0"]["nondivergence_b"]["cell_m_per_s_at_map_interfaces"]:
        L.append(f"| {c['k']} | {fnum(c.get('median'))} | {fnum(c.get('p95'))} | {fnum(c.get('max'))} |")
    L.append("")
    L.append("## (6) The four MERGE_SPEC v1.5 W7 combinations (record 0; every record in the JSON)\n")
    L.append("Through `w_at_seam` with `interface_depth` / `column_depth` (true floor). Each line: abs(w[0]) median / max; "
             "cell divergence abs(area (w[k]-w[k+1]) - div)/area p95 / max; column divergence abs(w[0] - sum div / "
             "area) max; rms difference from (continuity, residual); max abs(w) at k >= nlev.\n")
    for row in w7_all[0]:
        L.append(f"- ({row['source']}, {row['surface']}) [{row['label']}]: w[0] {fnum(row['w0_abs']['median'])} / "
                 f"{fnum(row['w0_abs']['max'])}; cell divergence {fnum(row['cell_divergence_m_per_s']['p95'])} / "
                 f"{fnum(row['cell_divergence_m_per_s']['max'])}; column divergence max "
                 f"{fnum(row['column_divergence_m_per_s']['max'])}; rms diff from (continuity, residual) "
                 f"{fnum(row['rms_diff_from_continuity_residual'])}; max abs(w) below floor {fnum(row['max_abs_at_k_ge_nlev'])}.")
    md_p.write_text("\n".join(L) + "\n")

    # ------------------------------------------------------------------------------------------------------ JSON
    inputs = {"mesh": {"path": str(mesh_p), "sha256": pc.sha256_file(mesh_p)}}
    for g in "TUVW":
        inputs[f"w10_grid_{g}"] = {"path": str(fp[g]), "sha256": pc.sha256_file(fp[g])}
    doc = {"report": NAME, "fork_commit": gitrev(), "runtime_s": time.time() - t0, "compute_s": seconds_compute,
           "inputs": inputs, "records": nrec, "proxy_label": PROXY_LABEL, "proxy_columns": n_proxy,
           "coastal_wet_columns": n_coast_wet, "wet_columns": int(wet2.sum()), "wet_interfaces": int(wet3.sum()),
           "map_interfaces": {str(k): float(zw[k]) for k in MAP_K},
           "region_columns": ncol, "wet_points_with_land_marker_in_b": wet_nan_counts,
           "results": res, "w7_combinations": {str(r): w7_all[r] for r in w7_all},
           "pngs": [p.name for p in pngs.values()]}
    js_p.write_text(json.dumps(doc, indent=1))
    print(f"wrote {md_p}\nruntime {time.time() - t0:.0f} s")


def gitrev() -> str:
    try:
        root = Path(__file__).resolve().parents[1]
        h = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True, check=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain", "--", "src", "tools"], cwd=root, capture_output=True,
                               text=True, check=True).stdout.strip()
        return h + ("-dirty" if dirty else "")
    except Exception:  # noqa: BLE001
        return "unknown"


if __name__ == "__main__":
    main()
