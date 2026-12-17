"""F-KZ generator (STAGING, P6-O1): synthetic Kz NetCDF files on the Peru mesh columns (MERGE_SPEC KZ1-KZ9, VG4).

No fork / kelp / tools imports. Run: orchestra/bin/run python /abs/oracle/p6/kz_files.py --out DIR
Files (NEMO gridKZ style: votkeavt(time_counter, depthw, y, x) float32, nav_lon / nav_lat, depthw, 2 daily records):
  kz_constant.nc, kz_linear.nc, kz_curved.nc, plus kz_expected_<name>.npy (cleaned, KZ3) and kz_columns.npz
  (per-column W depths zw (K,ny,nx) float64 = Fix_W formula on the derived mesh, H_e, nlev_e) and kz_injected.npz.
All values are test inputs, not biology parameters.
Profiles (z = per-column W depth in m, record r = 0, 1):
  constant: K = 1.0e-3 * (1 + r)           m2/s
  linear  : K = (1.0e-4 + 1.0e-5 * z) * (1 + r)
  curved  : K = 1.0e-5 + 0.1 * exp(-((z - z0_r)/4)^2), z0 = 30 (r0), 35 (r1)   (max |K''| ~ 2*0.1/16 = 0.0125 1/(m s))
Injected defects (record r in {0,1}; rng seed 20261216 + r): 150 negative values (-1.0e-3) at mid-column W points of wet
columns with nlev >= 4 (k = nlev//2); one all-fill wet column (j = 195, i = 100 if wet, else the next wet i) in every
record; curved file record 1 also 10 NaN at interior points. _FillValue = 1.0e20 at land columns and k >= nlev_e.
"""
import argparse, hashlib, json, os
import numpy as np
import netCDF4

FILL = np.float32(1.0e20)
DEFAULT_MESH = os.path.expanduser("~/data/derived/p0/mesh/PSY4V3R1_peru_mesh_mask.nc")
WTIME = os.path.expanduser("~/data/derived/p0/forcing/w10/PSY4V3R1_peru_1d_20131001_20131011_grid_W.nc")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def columns(m):
    """Fix_W cells 4-6 on the derived mesh (zps): zw (K,ny,nx), H_e, nlev_e."""
    mb = m["mbathy"][:].data.astype(np.int64)
    e3t0 = m["e3t_0"][:].data
    e3tps = m["e3t_ps"][:].data
    K = e3t0.shape[0]
    z = np.arange(K)[:, None, None]
    full = np.where(z + 1 <= mb - 1, e3t0, e3tps)
    full = np.where(z + 1 <= mb, full, 0.0)
    cs = np.cumsum(full, axis=0)
    zw = np.concatenate([np.zeros((1,) + mb.shape), cs[:-1]], axis=0)
    H = full.sum(axis=0)
    return zw, H, mb


def profile(name, zw, r):
    if name == "constant":
        return np.full(zw.shape, 1.0e-3 * (1 + r))
    if name == "linear":
        return (1.0e-4 + 1.0e-5 * zw) * (1 + r)
    z0 = 30.0 if r == 0 else 35.0
    return 1.0e-5 + 0.1 * np.exp(-(((zw - z0) / 4.0) ** 2))


def build(name, zw, H, nlev):
    K, ny, nx = zw.shape
    wetw = np.arange(K)[:, None, None] < nlev[None]          # W points that exist (k < nlev_e)
    raw = np.empty((2, K, ny, nx), np.float32)
    exp = np.empty_like(raw)
    inj = {}
    wetcols = np.argwhere(nlev >= 4)
    # the all-fill wet column
    j0, i0 = 195, 100
    while nlev[j0, i0] < 4:
        i0 += 1
    for r in range(2):
        an = profile(name, zw, r).astype(np.float32)          # analytic values, built independently of the defects
        e = np.where(wetw, an, np.float32(0.0)).astype(np.float32)   # expected cleaned: 0 at land / below the floor
        rw = np.where(wetw, an, FILL).astype(np.float32)
        rng = np.random.default_rng(20261216 + r)
        pick = wetcols[rng.choice(len(wetcols), 150, replace=False)]
        negk = []
        for j, i in pick:
            if (j, i) == (j0, i0):
                continue
            k = nlev[j, i] // 2
            rw[k, j, i] = np.float32(-1.0e-3)
            e[k, j, i] = 0.0                                   # negative -> 0 (D-267 c)
            negk.append((r, k, j, i))
        # all-fill wet column
        rw[:, j0, i0] = FILL
        e[:, j0, i0] = 0.0
        nanl = []
        if name == "curved" and r == 1:
            for t in range(10):
                j, i = pick[t]
                if (j, i) == (j0, i0) or nlev[j, i] < 6:
                    continue
                k = 2
                rw[k, j, i] = np.nan
                e[k, j, i] = 0.0
                nanl.append((r, k, j, i))
                negk = [x for x in negk if x[1:] != (k, j, i)]
        raw[r], exp[r] = rw, e
        inj.setdefault("neg", []).extend(negk)
        inj.setdefault("nan", []).extend(nanl)
    inj["allfill_col"] = (j0, i0)
    return raw, exp, inj


def write_nc(path, name, raw, m, inj, ntime_vals, gdepw, attrs):
    K, ny, nx = raw.shape[1:]
    with netCDF4.Dataset(path, "w", format="NETCDF4") as d:
        d.createDimension("time_counter", 2); d.createDimension("depthw", K)
        d.createDimension("y", ny); d.createDimension("x", nx)
        t = d.createVariable("time_counter", "f4", ("time_counter",))
        t.units = "hours since 1950-01-01"; t.calendar = "gregorian"; t.axis = "T"; t[:] = ntime_vals
        dz = d.createVariable("depthw", "f4", ("depthw",)); dz.units = "m"; dz.positive = "down"; dz[:] = gdepw
        yv = d.createVariable("y", "i4", ("y",)); yv[:] = m["y"][:]
        xv = d.createVariable("x", "i4", ("x",)); xv[:] = m["x"][:]
        lo = d.createVariable("nav_lon", "f4", ("y", "x")); lo.units = "degrees_east"; lo[:] = m["glamt"][:].data.astype(np.float32)
        la = d.createVariable("nav_lat", "f4", ("y", "x")); la.units = "degrees_north"; la[:] = m["gphit"][:].data.astype(np.float32)
        v = d.createVariable("votkeavt", "f4", ("time_counter", "depthw", "y", "x"), fill_value=FILL,
                             zlib=True, complevel=1)
        v.units = "m2 s-1"; v.long_name = "vertical eddy diffusivity (synthetic test input)"
        v[:] = np.ma.array(raw, mask=False)   # raw values written as-is (fill / NaN / negatives are real data here)
        d.title = "synthetic Kz test input (P6-O1 F-KZ), not a biology parameter"
        d.profile = name
        for k, val in attrs.items():
            setattr(d, k, val)
        d.negative_count_record0 = sum(1 for x in inj["neg"] if x[0] == 0)
        d.negative_count_record1 = sum(1 for x in inj["neg"] if x[0] == 1)
        d.nan_count_record1 = len(inj["nan"])
        d.allfill_wet_column_j_i = np.array(inj["allfill_col"], dtype="i4")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--mesh", default=DEFAULT_MESH)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    m = netCDF4.Dataset(a.mesh)
    zw, H, nlev = columns(m)
    K, ny, nx = zw.shape
    gdepw = m["gdepw_1d"][:].data.astype(np.float32)
    with netCDF4.Dataset(WTIME) as w:
        tv = w["time_counter"][:2].data.astype(np.float32)
    np.savez(os.path.join(a.out, "kz_columns.npz"), zw=zw, H_e=H, nlev_e=nlev.astype(np.int32),
             KZ4_note="z_w[k]=zw[k] for k<nlev_e, z_w[nlev_e]=H_e, K at the floor 0.0")
    P = {"constant": dict(profile_params="K=1.0e-3*(1+r)"),
         "linear": dict(profile_params="K=(1.0e-4+1.0e-5*z)*(1+r)"),
         "curved": dict(profile_params="K=1.0e-5+0.1*exp(-((z-z0_r)/4)^2), z0_r=30 (r0), 35 (r1)")}
    fails = []
    def chk(n, e, g, ok):
        print(f"{'PASS' if ok else 'FAIL'}  {n}: expected {e}; measured {g}")
        if not ok: fails.append(n)
    summary = {}
    for name in ("constant", "linear", "curved"):
        raw, exp, inj = build(name, zw, H, nlev)
        path = os.path.join(a.out, f"kz_{name}.nc")
        write_nc(path, name, raw, m, inj, tv, gdepw, dict(P[name], fill_value_text="1.0e20", rng_seed_base=20261216))
        np.save(os.path.join(a.out, f"kz_expected_{name}.npy"), exp)
        np.savez(os.path.join(a.out, f"kz_injected_{name}.npz"), neg=np.array(inj["neg"], dtype=np.int64).reshape(-1, 4),
                 nan=np.array(inj["nan"], dtype=np.int64).reshape(-1, 4), allfill_col=np.array(inj["allfill_col"]))
        # ---- self-checks: re-read the file, clean by a separate vectorised code path, compare with expected
        with netCDF4.Dataset(path) as d:
            v = d["votkeavt"]; v.set_auto_maskandscale(False)
            back = np.asarray(v[:])
            fv = np.float32(v._FillValue)
        isfill = (back == fv)
        isnan = np.isnan(back)
        isneg = (back < 0) & ~isnan
        clean = back.copy(); clean[isfill | isnan | isneg] = 0.0
        for r in range(2):
            nf, nn, ng = int(isfill[r].sum()), int(isnan[r].sum()), int(isneg[r].sum())
            j0, i0 = inj["allfill_col"]
            ef = int(K * ny * nx - nlev.sum() + nlev[j0, i0])   # land + below floor + the all-fill wet column
            chk(f"{name} r{r} fill count", ef, nf, ef == nf)
            en = sum(1 for x in inj["neg"] if x[0] == r)
            chk(f"{name} r{r} negative count", en, ng, en == ng)
            enn = sum(1 for x in inj["nan"] if x[0] == r)
            chk(f"{name} r{r} NaN count", enn, nn, enn == nn)
        chk(f"{name} cleaned == expected (bitwise)", True, bool(np.array_equal(clean.view(np.uint32), exp.view(np.uint32))),
            bool(np.array_equal(clean.view(np.uint32), exp.view(np.uint32))))
        # mid-column negatives are not at the floor, wet K=0 only where defect; K at W points positive elsewhere
        wetw = np.arange(K)[:, None, None] < nlev[None]
        nz = int(((clean == 0) & wetw[None]).sum())
        ez = len(inj["neg"]) + len(inj["nan"]) + 2 * K * 0 + sum(int(nlev[j0, i0]) for _ in range(2)) \
            - sum(1 for x in inj["neg"] if (x[2], x[3]) == (j0, i0))
        chk(f"{name} wet W points that clean to 0", ez, nz, ez == nz)
        # all-fill wet column cleaned to 0 everywhere
        chk(f"{name} all-fill wet column cleaned all 0", True, bool((clean[:, :, j0, i0] == 0).all()), bool((clean[:, :, j0, i0] == 0).all()))
        # profile shape checks on a clean full-depth column (no defect): discrete second derivative magnitude
        jj, ii = np.argwhere(nlev == K - 1)[1000]
        zc = zw[:, jj, ii]; Kc = exp[0, :, jj, ii].astype(np.float64)
        sl = np.diff(Kc[:-1]) / np.diff(zc[:-1]); dd = np.abs(np.diff(sl) / (0.5 * (np.diff(zc[:-2]) + np.diff(zc[1:-1]))))
        summary[name] = dict(sha256=sha(path), max_abs_Kpp_sample_col=float(dd.max()), col=(int(jj), int(ii)))
        if name == "curved":
            chk("curved: max |K''| sample column (1/(m s)) large enough for n>1 (>2e-3)", ">2e-3", float(dd.max()), dd.max() > 2e-3)
        if name == "constant":
            chk("constant: max |K''| == 0", 0.0, float(dd.max()), dd.max() == 0.0 or dd.max() < 1e-12)
        if name == "linear":
            chk("linear: K' == 1e-5 (rel 1e-3) at layer 5", 1e-5, float(sl[5]), abs(sl[5] - 1e-5) < 1e-8)
        # time axis: two daily records 24 h apart
    chk("time axis 24 h apart", 24.0, float(tv[1] - tv[0]), float(tv[1] - tv[0]) == 24.0)
    with open(os.path.join(a.out, "SELFCHECK.txt"), "w") as f:
        f.write("all PASS\n" if not fails else "FAIL: " + ", ".join(fails) + "\n")
    json.dump(summary, open(os.path.join(a.out, "summary.json"), "w"), indent=1)
    if fails:
        raise SystemExit(1)

if __name__ == "__main__":
    main()
