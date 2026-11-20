"""Closed-form C-grid cases for the analytic golden (G0.2). numpy + xarray only; run via orchestra/bin/run.
  analytic_cases.py --out ~/data/golden/p0/analytic
Planar grids, metres, SI; z positive up. C-grid: T[j,i] at ((i+.5)dx,(j+.5)dy); U[j,i] on the east face of T[j,i], at
xf[i]=(i+1)*dx is the east face, so U[j,i] sits at (xf[i], yt[j]); V[j,i] at (xt[i], yf[j]).
"""
import argparse, hashlib, json, os, platform, subprocess, sys
import numpy as np
import xarray as xr

def sha(p):
    h = hashlib.sha256(); h.update(open(p, "rb").read()); return h.hexdigest()

def planar(nx, ny, dx, dy):
    xt = (np.arange(nx) + .5) * dx; yt = (np.arange(ny) + .5) * dy
    xf = (np.arange(nx) + 1.) * dx; yf = (np.arange(ny) + 1.) * dy
    return xt, yt, xf, yf

def case_uniform(out):
    nx, ny, dx, dy, u0, v0 = 40, 20, 1000., 1000., 0.3, 0.0
    xt, yt, xf, yf = planar(nx, ny, dx, dy)
    U = np.full((ny, nx), u0); V = np.full((ny, nx), v0)
    t = np.arange(0, 86400 + 1, 3600.)
    x0 = np.array([5000., 6500., 8000.]); y0 = np.array([5000., 10000., 12500.])
    x = x0[:, None] + u0 * t[None]; y = y0[:, None] + v0 * t[None]
    xr.Dataset(
        {"U": (("y", "x"), U, {"units": "m/s", "point": "east face of T cell"}),
         "V": (("y", "x"), V, {"units": "m/s", "point": "north face of T cell"})},
        {"xt": xt, "yt": yt, "xf": xf, "yf": yf},
        {"e1": dx, "e2": dy, "closed_form": "x=x0+u0 t, y=y0+v0 t; u0=0.3 m/s, v0=0"}).to_netcdf(f"{out}/uniform_fields.nc")
    xr.Dataset({"x": (("particle", "time"), x), "y": (("particle", "time"), y)}, {"time": t},
               {"units": "m, s"}).to_netcdf(f"{out}/uniform_exact.nc")

def case_rotation(out):
    nx = ny = 41; dx = dy = 1000.; om = 2e-5
    xt, yt, xf, yf = planar(nx, ny, dx, dy); xc = yc = 21000.
    # u=-om (y-yc) at U points (xf, yt); v=om (x-xc) at V points (xt, yf)
    U = np.broadcast_to(-om * (yt - yc)[:, None], (ny, nx)).copy()
    V = np.broadcast_to(om * (xt - xc)[None, :], (ny, nx)).copy()
    t = np.arange(0, 86400 + 1, 3600.)
    r0 = np.array([5000., 8000., 10000.]); th0 = np.array([0., np.pi / 2, np.pi])
    th = th0[:, None] + om * t[None]
    x = xc + r0[:, None] * np.cos(th); y = yc + r0[:, None] * np.sin(th)
    xr.Dataset(
        {"U": (("y", "x"), U, {"units": "m/s"}), "V": (("y", "x"), V, {"units": "m/s"})},
        {"xt": xt, "yt": yt, "xf": xf, "yf": yf},
        {"e1": dx, "e2": dy, "omega": om, "xc": xc, "yc": yc,
         "closed_form": "x=xc+r0 cos(th0+om t), y=yc+r0 sin(th0+om t); u=-om(y-yc), v=om(x-xc); non-divergent"}
        ).to_netcdf(f"{out}/rotation_fields.nc")
    xr.Dataset({"x": (("particle", "time"), x), "y": (("particle", "time"), y)}, {"time": t},
               {"units": "m, s"}).to_netcdf(f"{out}/rotation_exact.nc")

def case_shear_partial(out):
    # one column (3x3 horizontally uniform), 5 levels, last cell partial. u(z)=a+b z, w=w0 uniform, v=0.
    e3t = np.array([10., 10., 10., 10., 6.])             # bottom cell is partial (full level thickness 10)
    zw = -np.concatenate([[0.], np.cumsum(e3t)])           # W faces, positive up: 0..-46
    zt = 0.5 * (zw[:-1] + zw[1:])                          # T centres -5,-15,-25,-35,-43
    a, b, w0 = 0.1, 0.002, 1e-3
    u = a + b * zt
    U = np.broadcast_to(u[:, None, None], (5, 3, 3)).copy(); V = np.zeros_like(U)
    W = np.full((6, 3, 3), w0)                              # on W faces; horizontally uniform => div-free
    t = np.arange(0, 20000 + 1, 1000.)
    x0, z0 = np.array([1000., 1500.]), np.array([-40., -30.])   # centres span -43..-5 so linear u is exact
    z = z0[:, None] + w0 * t[None]
    x = x0[:, None] + (a + b * z0[:, None]) * t[None] + 0.5 * b * w0 * t[None] ** 2
    xr.Dataset(
        {"U": (("zt", "y", "x"), U, {"units": "m/s"}), "V": (("zt", "y", "x"), V),
         "W": (("zw", "y", "x"), W, {"units": "m/s", "positive": "up"}),
         "e3t": (("zt",), e3t, {"note": "last cell partial (6 of 10 m)"})},
        {"zt": zt, "zw": zw},
        {"closed_form": "u=a+b z; z=z0+w0 t; x=x0+(a+b z0) t+0.5 b w0 t^2; a=0.1,b=0.002,w0=1e-3; H=46 m",
         "dx": 1000., "dy": 1000.}).to_netcdf(f"{out}/shear_partial_fields.nc")
    xr.Dataset({"x": (("particle", "time"), x), "z": (("particle", "time"), z)}, {"time": t},
               {"units": "m, s"}).to_netcdf(f"{out}/shear_partial_exact.nc")

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    case_uniform(a.out); case_rotation(a.out); case_shear_partial(a.out)
    files = sorted(f for f in os.listdir(a.out) if f.endswith(".nc"))
    try:
        commit = subprocess.check_output(["git", "-C", os.path.dirname(os.path.abspath(__file__)), "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        commit = "unknown"
    prov = {"script": "oracle/analytic_cases.py", "script_sha256": sha(os.path.abspath(__file__)),
            "repo_commit": commit, "inputs": "none (closed form, no random numbers, no seeds)",
            "env": {"python": sys.version.split()[0], "numpy": np.__version__, "xarray": xr.__version__,
                    "platform": platform.platform()},
            "command": f"orchestra/bin/run python oracle/analytic_cases.py --out {a.out}",
            "files_sha256": {f: sha(os.path.join(a.out, f)) for f in files}}
    json.dump(prov, open(os.path.join(a.out, "PROVENANCE.json"), "w"), indent=2)

if __name__ == "__main__":
    main()
