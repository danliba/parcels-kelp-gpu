"""P5-O1c: independent BC4 band check of F-B's release file (MERGE_SPEC v1.68 BC4, D-187 (1)). Report only, no gate.

Run:  orchestra/bin/run-oracle python3 -I oracle/p5_band_check.py
Imports numpy and xarray only; never parcels, bench/ or tools/ (no fork code).

Mesh used: the RAW files ~/data/raw/PSY4V3R1_mesh_{hgr,zgr}.nc, cropped with the Peru slice of ~/data/derived/p0/PROVENANCE.json
(ys 1117:1507, xs 2232:2605, 0-based), mbathy -> nlev (0 = land), rule 4 (east column = wall = land) applied here from the contract text.
The derived mesh (tools/make_kelp_mesh.py output) is read only as a cross-check of the raw-derived nlev / partial-bottom thickness.
"""
import hashlib
import sys

import numpy as np
import xarray as xr

RAW_H = "/home/danliba/data/raw/PSY4V3R1_mesh_hgr.nc"
RAW_Z = "/home/danliba/data/raw/PSY4V3R1_mesh_zgr.nc"
DER = "/home/danliba/data/derived/p0/mesh/PSY4V3R1_peru_mesh_mask.nc"
REL = "/home/danliba/oracle-scratch/p5o1b/release_layout_c_100000.npz"
REL_SHA = "452b7d30924fb45bc6647c6b7e9b24c6a98e1f0b94a2bfe9bd96e31f214079c2"
YS, YE, XS, XE = 1117, 1507, 2232, 2605
BAND = 3
N_FORK = 5328


def first(a, n=20):
    return [int(v) for v in np.asarray(a)[:n]]


def main():
    sha = hashlib.sha256(open(REL, "rb").read()).hexdigest()
    print("release sha256", sha, "OK" if sha == REL_SHA else "MISMATCH")
    rel = np.load(REL)
    lon, lat, z = rel["lon"], rel["lat"], rel["z"]
    n = len(lon)
    print("keys", rel.files, "n", n, "dtypes", lon.dtype, lat.dtype, z.dtype)

    sl = dict(y=slice(YS, YE), x=slice(XS, XE))
    zg = xr.open_dataset(RAW_Z)
    hg = xr.open_dataset(RAW_H)
    mb = np.asarray(zg["mbathy"].isel(**sl).values).reshape(YE - YS, XE - XS).astype(int)
    ny, nx = mb.shape
    gdepw = np.asarray(zg["gdepw_0"].values).reshape(-1)
    e3t1d = np.asarray(zg["e3t_0"].values).reshape(-1)
    e3ps = np.asarray(zg["e3t_ps"].isel(**sl).values).reshape(ny, nx)
    print("raw shapes: mbathy", mb.shape, "gdepw_0", gdepw.shape, "e3t_0", e3t1d.shape, "e3t_ps", e3ps.shape)
    glamf = np.asarray(hg["glamf"].isel(**sl).values, np.float64).reshape(ny, nx)
    gphif = np.asarray(hg["gphif"].isel(**sl).values, np.float64).reshape(ny, nx)
    glamt = np.asarray(hg["glamt"].isel(**sl).values, np.float64).reshape(ny, nx)
    gphit = np.asarray(hg["gphit"].isel(**sl).values, np.float64).reshape(ny, nx)
    glamu = np.asarray(hg["glamu"].isel(**sl).values, np.float64).reshape(ny, nx)
    gphiv = np.asarray(hg["gphiv"].isel(**sl).values, np.float64).reshape(ny, nx)

    # nlev with rule 4 (east column is a wall = land)
    nlev = mb.copy()
    n_east_wet = int((nlev[:, nx - 1] > 0).sum())
    nlev[:, nx - 1] = 0
    print("raw crop mbathy east column wet cells turned land by rule 4:", n_east_wet)

    # cross-check against the derived mesh
    with xr.open_dataset(DER) as d:
        tm = np.asarray(d["tmask"].values)
        nlev_d = tm.sum(axis=0).astype(int)
        e3t_d = np.asarray(d["e3t_0"].values)
    print("cross-check raw-derived nlev vs derived tmask sum: differing columns =", int((nlev != nlev_d).sum()))
    jj, ii = np.nonzero(nlev > 0)
    bot = nlev[jj, ii] - 1
    print("cross-check raw e3t_ps vs derived e3t_0 at bottom: max |diff| =",
          float(np.abs(e3ps[jj, ii] - e3t_d[bot, jj, ii]).max()))

    # eligible columns
    element = np.zeros((ny, nx), bool)
    element[1:, 1:] = True
    land = element & (nlev == 0)
    near = np.zeros((ny, nx), bool)
    lj, li = np.nonzero(land)
    for dj in range(-BAND, BAND + 1):
        for di in range(-BAND, BAND + 1):
            a, b = lj + dj, li + di
            ok = (a >= 0) & (a < ny) & (b >= 0) & (b < nx)
            near[a[ok], b[ok]] = True
    J, I = np.meshgrid(np.arange(ny), np.arange(nx), indexing="ij")
    edge = ((J >= 1) & (J <= BAND)) | (J >= ny - BAND) | ((I >= 1) & (I <= BAND))
    elig = element & (nlev >= 1) & (near | edge)
    n_el = int(elig.sum())
    print("n_eligible (this check)", n_el, "fork reported", N_FORK, "equal" if n_el == N_FORK else "DIFFERENT")
    print("  of which land-band only", int((elig & near & ~edge).sum()), "edge only", int((elig & edge & ~near).sum()),
          "both", int((elig & edge & near).sum()))

    # point-in-cell on the C4 corners F(j-1,i-1), F(j-1,i), F(j,i), F(j,i-1)
    cj = np.clip(np.searchsorted(gphit[:, nx // 2], lat) , 1, ny - 1)
    ci = np.clip(np.searchsorted(glamt[ny // 2, :], lon), 1, nx - 1)
    found = np.full(n, -1, np.int64)       # flat index of the containing element
    nfound = np.zeros(n, np.int64)
    tol = 1e-12
    for dj in range(-3, 4):
        for di in range(-3, 4):
            j = np.clip(cj + dj, 1, ny - 1)
            i = np.clip(ci + di, 1, nx - 1)
            P = [(glamf[j - 1, i - 1], gphif[j - 1, i - 1]), (glamf[j - 1, i], gphif[j - 1, i]),
                 (glamf[j, i], gphif[j, i]), (glamf[j, i - 1], gphif[j, i - 1])]
            inside = np.ones(n, bool)
            for a in range(4):
                x0, y0 = P[a]
                x1, y1 = P[(a + 1) % 4]
                inside &= ((x1 - x0) * (lat - y0) - (y1 - y0) * (lon - x0)) >= -tol
            # clipped duplicates of the same cell must not be double counted
            new = inside & (found != j * nx + i)
            nfound += new
            found = np.where(new & (found < 0), j * nx + i, found)
    fj, fi = found // nx, found % nx
    none = found < 0
    print("starts in no element quad:", int(none.sum()), first(np.nonzero(none)[0]))
    print("starts in >1 quad (on a shared edge within 1e-12):", int((nfound > 1).sum()))
    ok = ~none
    outside = np.zeros(n, bool)
    outside[none] = True
    outside[ok] = ~elig[fj[ok], fi[ok]]
    print("starts outside the eligible mask (incl. in no quad):", int(outside.sum()), first(np.nonzero(outside)[0]))
    print("  of which in an element column that is not eligible:", int((outside & ok).sum()))
    # CV1 box check (glamu[j,i-1] <= lon < glamu[j,i], gphiv[j-1,i] <= lat < gphiv[j,i]) for the found column
    box = ok & (lon >= glamu[fj, fi - 1]) & (lon < glamu[fj, fi]) & (lat >= gphiv[fj - 1, fi]) & (lat < gphiv[fj, fi])
    print("starts outside CV1's U/V box of the found F-quad column:", int((ok & ~box).sum()), first(np.nonzero(ok & ~box)[0]))

    # columns covered
    cols = np.unique(found[ok & elig[fj, fi]])
    print("distinct eligible columns hit:", len(cols), "of", n_el)

    # depth
    nl = nlev[fj, fi]
    nl_ok = ok & (nl >= 1)
    H = np.full(n, np.nan)
    bk = nl[nl_ok] - 1
    H[nl_ok] = gdepw[bk] + e3ps[fj[nl_ok], fi[nl_ok]]
    Hd = np.full(n, np.nan)
    Hd[nl_ok] = gdepw[bk] + e3t_d[bk, fj[nl_ok], fi[nl_ok]]
    print("H raw (gdepw_0 + e3t_ps) vs derived (gdepw_0 + e3t_0): max |diff|", float(np.nanmax(np.abs(H - Hd))))
    zbad = ~(nl_ok & (z >= 0.0) & (z < H))
    print("starts with z outside [0, H):", int(zbad.sum()), first(np.nonzero(zbad)[0]))
    # per-id diagnosis of the starts with z outside [0, H)
    for q in np.nonzero(zbad)[0]:
        jq, iq = int(fj[q]), int(fi[q])
        mq = int(mb[jq, iq])
        hq = float(H[q])
        zq = float(z[q])
        print("ZBAD id", int(q), "lon", repr(float(lon[q])), "lat", repr(float(lat[q])), "z", repr(zq),
              "(j,i)", (jq, iq), "mbathy", mq,
              "gdepw_0[mbathy-1]", repr(float(gdepw[mq - 1])),
              "e3t_ps", repr(float(e3ps[jq, iq])), "H", repr(hq), "z-H", repr(zq - hq), "z/H", repr(zq / hq),
              "ulp(H)", repr(float(np.spacing(hq))), "(z-H)/ulp", repr((zq - hq) / float(np.spacing(hq))),
              "H derived", repr(float(Hd[q])), "z dtype", z.dtype)
    print("z min", float(z.min()), "z max", float(z.max()), "H range of the hit columns", float(np.nanmin(H)), float(np.nanmax(H)))

    # partial bottom cells (CV4): e3t_ps < e3t_1d[mbathy-1] * (1 - 1e-4); the draw is in the bottom cell when z >= gdepw[mbathy-1]
    ref = np.where(bk < len(e3t1d), e3t1d[bk], np.nan)
    ref2 = np.diff(gdepw)[np.minimum(bk, len(gdepw) - 2)]
    print("1-D e3t_0 vs diff(gdepw_0) for the wet bottom levels: max |diff|", float(np.nanmax(np.abs(ref[bk < len(gdepw) - 1] - ref2[bk < len(gdepw) - 1]))))
    partial_col = np.zeros(n, bool)
    partial_col[nl_ok] = e3ps[fj[nl_ok], fi[nl_ok]] < ref * (1 - 1e-4)
    in_bottom = np.zeros(n, bool)
    in_bottom[nl_ok] = z[nl_ok] >= gdepw[bk]
    pb = partial_col & in_bottom
    print("fraction of starts in a partial bottom cell (CV4):", float(pb.sum()) / n, "count", int(pb.sum()))
    print("  fraction in a column with a partial bottom cell (any z):", float(partial_col.sum()) / n)
    print("  fraction in the bottom cell of any kind:", float(in_bottom.sum()) / n)
    # eligible-column share with partial bottom, for reference
    ej, ei = np.nonzero(elig)
    eb = nlev[ej, ei] - 1
    print("  share of eligible columns with a partial bottom cell:", float((e3ps[ej, ei] < e3t1d[eb] * (1 - 1e-4)).mean()))


if __name__ == "__main__":
    sys.exit(main())
