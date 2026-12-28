"""Exp B prototype (P6-B6p): settings file, release area, release set and run config. No biology number lives here.

Positions: degrees east / north, z m positive down. Times: s since forcing record 0 (the fork's clock origin).
"""
import datetime
import json
import math
import tempfile
import tomllib
from pathlib import Path

import numpy as np

SET_ME = "SET_ME"
NM_M = 1852.0
EARTH_R_M = 6371008.8
DAY_S = 86400.0
W_SOURCE, W_SURFACE = "continuity", "fixw"          # WD5, D-305: every run names Wc explicitly
SECTIONS = {
    "paths": ("mesh_path", "forcing_stem"),
    "release": ("area", "lat_south", "lat_north", "offshore_min_nm", "offshore_max_nm", "offshore_from", "polygon",
                "depth_min_m", "depth_max_m", "larvae_per_day", "release_days", "release_hours_utc"),
    "run": ("seed", "lifetime_days", "output_interval_h", "dt_s", "on_exhausted"),
    "biology": None,                                 # validated by the fork
}
OFFSHORE_FROM = ("nearest_land", "coast_same_latitude")


class SettingsError(ValueError):
    pass


def death_code(stage, cause) -> np.ndarray:
    """bio_cause where the larva is dead (bio_stage 0), else 0 (alive). BS9: cause 2 with stage > 0 is a beached larva
    that lives, so deaths are never counted by bio_cause alone."""
    return np.where(np.asarray(stage) == 0, np.asarray(cause), 0).astype(np.int64)


def load_settings(path) -> dict:
    with open(path, "rb") as f:
        s = tomllib.load(f)
    for name, table in s.items():
        if name not in SECTIONS:
            raise SettingsError(f"unknown section [{name}]")
        if SECTIONS[name] is not None:
            for k in table:
                if k not in SECTIONS[name]:
                    raise SettingsError(f"unknown key [{name}] {k}")
    for name in SECTIONS:
        if name not in s:
            raise SettingsError(f"missing section [{name}]")
    for k in ("seed", "temperature_file"):
        if k in s["biology"]:
            raise SettingsError(f"[biology] {k} is set by the script ([run] seed, [paths] forcing_stem): delete it")
    return s


def set_me_keys(s: dict) -> list:
    """Every "[section] key" whose value is, or contains, the string SET_ME."""
    def has(v):
        if isinstance(v, str):
            return v == SET_ME
        if isinstance(v, dict):
            return any(has(x) for x in v.values())
        return isinstance(v, list) and any(has(x) for x in v)

    return [f"[{sec}] {k}" for sec in s for k, v in s[sec].items() if has(v)]


def _need(s, sec, key):
    if key not in s[sec]:
        raise SettingsError(f"[{sec}] {key}: missing")
    return s[sec][key]


def _number(s, sec, key):
    v = _need(s, sec, key)
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise SettingsError(f"[{sec}] {key} = {v!r}: expected a finite number")
    return float(v)


def _integer(s, sec, key, lo):
    v = _need(s, sec, key)
    if isinstance(v, bool) or not isinstance(v, int) or v < lo:
        raise SettingsError(f"[{sec}] {key} = {v!r}: expected an integer >= {lo}")
    return v


# ------------------------------------------------------------------------------------------------- forcing and mesh

def forcing_times(s) -> tuple:
    """(record 0 as datetime UTC, record times in s since record 0) from the U file."""
    import xarray as xr
    with xr.open_dataset(s["paths"]["forcing_stem"] + "U.nc") as d:
        t = d["time_counter"].values.astype("datetime64[s]")
    origin = t[0].astype(datetime.datetime)
    return origin, (t - t[0]).astype(np.int64).astype(np.float64)


class Mesh:
    """The crop as the fork sees it: element (j, i) spans glamu[j, i-1..i] x gphiv[j-1..j, i]; wet = nlev > 0 of the fork's
    converted mesh; H = its column floor; land for the offshore distance = surface tmask 0 of the mesh file."""

    def __init__(self, path):
        import xarray as xr
        from parcels.kelp import interfaces as ki
        cm = ki.convert_mesh(path)
        nlev = np.asarray(cm.nlev)
        zw = np.asarray(cm.zw, np.float64)
        e3b = np.asarray(cm.e3b, np.float64)
        with xr.open_dataset(path) as m:
            self.glamt, self.gphit, self.glamu, self.gphiv = (np.asarray(m[k].values, np.float64)
                                                              for k in ("glamt", "gphit", "glamu", "gphiv"))
            self.land = np.asarray(m["tmask"].values)[0] == 0
        self.ny, self.nx = nlev.shape
        self.wet = nlev > 0
        self.wet[0, :] = False
        self.wet[:, 0] = False
        self.H = np.where(nlev > 0, zw[np.maximum(nlev - 1, 0)] + e3b, 0.0)
        self._tree = None

    def west(self):
        return float(self.glamu[0, 0])

    def east(self):
        return float(self.glamu[0, -1])

    def south(self):
        return float(self.gphiv[0, 0])

    def north(self):
        return float(self.gphiv[-1, 0])

    def row_of(self, lat):
        return np.clip(np.searchsorted(self.gphiv[:, 0], lat, side="right"), 1, self.ny - 1)


def _unit(lon, lat):
    lo, la = np.radians(lon), np.radians(lat)
    return np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], axis=-1)


def great_circle_m(lon1, lat1, lon2, lat2):
    chord = np.linalg.norm(_unit(lon1, lat1) - _unit(lon2, lat2), axis=-1)
    return 2.0 * EARTH_R_M * np.arcsin(np.minimum(chord / 2.0, 1.0))


def offshore_distance_m(mesh: Mesh, lon, lat, method: str):
    """Distance offshore in m. "nearest_land": great circle to the nearest land T point. "coast_same_latitude": eastward
    distance to the west face of the land block that reaches the east edge of the crop in the point's row (negative
    inside it; islands west of it are ignored)."""
    lon, lat = np.atleast_1d(np.asarray(lon, np.float64)), np.atleast_1d(np.asarray(lat, np.float64))
    if method == "nearest_land":
        if mesh._tree is None:
            from scipy.spatial import cKDTree
            mesh._tree = cKDTree(_unit(mesh.glamt[mesh.land], mesh.gphit[mesh.land]))
        chord, _ = mesh._tree.query(_unit(lon, lat))
        return 2.0 * EARTH_R_M * np.arcsin(np.minimum(chord / 2.0, 1.0))
    if method == "coast_same_latitude":
        sea = ~mesh.land
        last_sea = mesh.nx - 1 - np.argmax(sea[:, ::-1], axis=1)          # easternmost sea column of each row
        ok = mesh.land[:, -1] & sea.any(axis=1)
        coast = np.where(ok, mesh.glamu[np.arange(mesh.ny), np.minimum(last_sea, mesh.nx - 1)], np.nan)
        j = mesh.row_of(lat)
        return EARTH_R_M * np.cos(np.radians(lat)) * np.radians(coast[j] - lon)
    raise SettingsError(f"[release] offshore_from = {method!r}: expected one of {OFFSHORE_FROM}")


# ------------------------------------------------------------------------------------------------- release area

def release_area(s) -> dict:
    """The validated area and depth range of [release]."""
    r = s["release"]
    kind = _need(s, "release", "area")
    a = {"area": kind, "depth_min_m": _number(s, "release", "depth_min_m"), "depth_max_m": _number(s, "release", "depth_max_m")}
    if not 0.0 <= a["depth_min_m"] < a["depth_max_m"]:
        raise SettingsError("[release] need 0 <= depth_min_m < depth_max_m")
    if kind == "band":
        if "polygon" in r:
            raise SettingsError('[release] polygon: only with area = "polygon"')
        for k in ("lat_south", "lat_north", "offshore_min_nm", "offshore_max_nm"):
            a[k] = _number(s, "release", k)
        a["offshore_from"] = _need(s, "release", "offshore_from")
        if a["offshore_from"] not in OFFSHORE_FROM:
            raise SettingsError(f"[release] offshore_from = {a['offshore_from']!r}: expected one of {OFFSHORE_FROM}")
        if not (a["lat_south"] < a["lat_north"] and 0.0 <= a["offshore_min_nm"] < a["offshore_max_nm"]):
            raise SettingsError("[release] need lat_south < lat_north and 0 <= offshore_min_nm < offshore_max_nm")
    elif kind == "polygon":
        poly = np.asarray(_need(s, "release", "polygon"), np.float64)
        if poly.ndim != 2 or poly.shape[1] != 2 or len(poly) < 3 or not np.isfinite(poly).all():
            raise SettingsError("[release] polygon: expected at least 3 [lon, lat] points")
        a["polygon"] = poly
    else:
        raise SettingsError(f'[release] area = {kind!r}: expected "band" or "polygon"')
    return a


def in_polygon(lon, lat, poly):
    inside = np.zeros(np.shape(lon), bool)
    x1, y1 = poly[-1]
    for x2, y2 in poly:
        cross = (y1 > lat) != (y2 > lat)
        with np.errstate(divide="ignore", invalid="ignore"):
            xc = (x2 - x1) * (lat - y1) / (y2 - y1) + x1
        inside ^= cross & (lon < xc)
        x1, y1 = x2, y2
    return inside


def in_area(mesh, a, lon, lat):
    if a["area"] == "polygon":
        return in_polygon(lon, lat, a["polygon"])
    d = offshore_distance_m(mesh, lon, lat, a["offshore_from"]) / NM_M
    return (lat >= a["lat_south"]) & (lat <= a["lat_north"]) & (d >= a["offshore_min_nm"]) & (d <= a["offshore_max_nm"])


def area_report(mesh: Mesh, a: dict) -> dict:
    """Wet cells whose T point is in the area (and deeper than depth_min_m), and whether the area lies inside the crop."""
    jj, ii = np.nonzero(mesh.wet & (mesh.H > a["depth_min_m"]))
    sel = in_area(mesh, a, mesh.glamt[jj, ii], mesh.gphit[jj, ii])
    jj, ii = jj[sel], ii[sel]
    reasons = []
    if a["area"] == "polygon":
        p = a["polygon"]
        if p[:, 0].min() < mesh.west() or p[:, 0].max() > mesh.east() or p[:, 1].min() < mesh.south() or p[:, 1].max() > mesh.north():
            reasons.append("a polygon vertex is outside the crop")
    else:
        if a["lat_south"] < mesh.south() or a["lat_north"] > mesh.north():
            reasons.append("the latitude range leaves the crop")
        rows = np.unique(mesh.row_of(np.linspace(a["lat_south"], a["lat_north"], 1000)))
        d = offshore_distance_m(mesh, np.full(rows.size, mesh.west()), mesh.gphit[rows, 1], a["offshore_from"]) / NM_M
        if np.any(d <= a["offshore_max_nm"]):
            reasons.append("the distance band reaches the western edge of the crop")
    if jj.size and (ii.min() <= 1 or jj.min() <= 1 or jj.max() >= mesh.ny - 2):
        reasons.append("wet cells of the area touch an open edge of the crop")
    return {"wet_cells": int(jj.size), "inside_crop": not reasons, "reasons": reasons,
            "lon_range": [float(mesh.glamt[jj, ii].min()), float(mesh.glamt[jj, ii].max())] if jj.size else None,
            "lat_range": [float(mesh.gphit[jj, ii].min()), float(mesh.gphit[jj, ii].max())] if jj.size else None}


def draw_positions(mesh: Mesh, a: dict, n: int, seed: int):
    """n points uniform in (area) x (wet), z uniform in [depth_min, min(depth_max, H)); deterministic for (area, n, seed)."""
    jj, ii = np.nonzero(mesh.wet & (mesh.H > a["depth_min_m"]))
    # candidate cells: any of the centre, corners or edge midpoints in the area (the area is far wider than one cell)
    touch = np.zeros(jj.size, bool)
    for fx in (0.0, 0.5, 1.0):
        for fy in (0.0, 0.5, 1.0):
            lo = mesh.glamu[jj, ii - 1] + fx * (mesh.glamu[jj, ii] - mesh.glamu[jj, ii - 1])
            la = mesh.gphiv[jj - 1, ii] + fy * (mesh.gphiv[jj, ii] - mesh.gphiv[jj - 1, ii])
            touch |= in_area(mesh, a, lo, la)
    jj, ii = jj[touch], ii[touch]
    if jj.size == 0:
        raise SettingsError("the release area holds no wet cell")
    lo0, dlo = mesh.glamu[jj, ii - 1], mesh.glamu[jj, ii] - mesh.glamu[jj, ii - 1]
    la0, dla = mesh.gphiv[jj - 1, ii], mesh.gphiv[jj, ii] - mesh.gphiv[jj - 1, ii]
    p = dlo * dla * np.cos(np.radians(la0 + 0.5 * dla))
    p = p / p.sum()
    zhi = np.minimum(a["depth_max_m"], mesh.H[jj, ii])
    rng = np.random.default_rng(seed)
    out = [np.empty(0), np.empty(0), np.empty(0)]
    for _ in range(1000):
        if out[0].size >= n:
            return tuple(o[:n] for o in out)
        m = max(1000, int(1.5 * (n - out[0].size)))
        c = rng.choice(jj.size, size=m, p=p)
        u, v, w = rng.random(m), rng.random(m), rng.random(m)
        lon, lat = lo0[c] + u * dlo[c], la0[c] + v * dla[c]
        z = a["depth_min_m"] + w * (zhi[c] - a["depth_min_m"])
        ok = in_area(mesh, a, lon, lat)
        out = [np.concatenate([o, x[ok]]) for o, x in zip(out, (lon, lat, z))]
    raise SettingsError("could not fill the release set: the area is too small a part of its cells")


def release_times(s, origin: datetime.datetime, file_times) -> np.ndarray:
    """t_release_s of every larva, in id order (days, then hours; the day's larvae split over its hours)."""
    days, hours = _need(s, "release", "release_days"), _need(s, "release", "release_hours_utc")
    per_day = _integer(s, "release", "larvae_per_day", 1)
    dt = _integer(s, "run", "dt_s", 1)
    if not isinstance(days, list) or not days:
        raise SettingsError("[release] release_days: expected a non-empty list of dates")
    if not isinstance(hours, list) or not hours:
        raise SettingsError("[release] release_hours_utc: expected a non-empty list of hours")
    try:
        days = sorted(datetime.date.fromisoformat(str(d)) for d in days)
    except ValueError as exc:
        raise SettingsError(f"[release] release_days: {exc}") from exc
    if len(set(days)) != len(days) or len(set(hours)) != len(hours):
        raise SettingsError("[release] release_days / release_hours_utc: duplicate entry")
    if any(isinstance(h, bool) or not isinstance(h, (int, float)) or not 0 <= h < 24 for h in hours):
        raise SettingsError("[release] release_hours_utc: every hour must be in [0, 24)")
    out = []
    for d in days:
        for k, h in enumerate(sorted(hours)):
            t = (datetime.datetime.combine(d, datetime.time()) - origin).total_seconds() + round(h * 3600.0)
            if t < 0 or t >= file_times[-1]:
                raise SettingsError(f"release {d} {h} h UTC is outside the forcing: {origin} .. "
                                    f"{origin + datetime.timedelta(seconds=float(file_times[-1]))} UTC")
            if t % dt:
                raise SettingsError(f"release {d} {h} h UTC is not on the {dt} s step grid")
            count = per_day // len(hours) + (1 if k < per_day % len(hours) else 0)
            out.append(np.full(count, t, np.float64))
    return np.concatenate(out)


# ------------------------------------------------------------------------------------------------- run config

def biology_table(s) -> dict:
    t = {"seed": _integer(s, "run", "seed", 0), "temperature_file": s["paths"]["forcing_stem"] + "T.nc"}
    t.update(s["biology"])
    return t


def _toml_value(v) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, str):
        return json.dumps(v)
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(_toml_value(x) for x in v) + "]"
    if isinstance(v, float) and math.isinf(v):
        return "inf" if v > 0 else "-inf"
    return repr(v)


def on_exhausted(s) -> str:
    """[run] on_exhausted, the fork's run-config key (FW3): "stop" (default) or "cycle" (the forcing is looped)."""
    v = s["run"].get("on_exhausted", "stop")
    if v not in ("stop", "cycle"):
        raise SettingsError(f'[run] on_exhausted = {v!r}: expected "stop" or "cycle"')
    return v


def config_text(s) -> str:
    """The run-config TOML of PARCELS_KELP_CONFIG."""
    head = {"mesh_path": s["paths"]["mesh_path"], "w_source": W_SOURCE, "w_surface": W_SURFACE, "on_exhausted": on_exhausted(s),
            "lifetime_s": _number(s, "run", "lifetime_days") * DAY_S}
    lines = [f"{k} = {_toml_value(v)}" for k, v in head.items()]
    lines += ["", "[biology]"] + [f"{k} = {_toml_value(v)}" for k, v in biology_table(s).items()]
    return "\n".join(lines) + "\n"


def validate(s) -> dict:
    """Everything `check` validates once no SET_ME is left. SettingsError / ValueError on the first problem."""
    from parcels.gpu.bio import interfaces as bi
    from parcels.kelp.run import interfaces as ri

    for k in ("mesh_path", "forcing_stem"):
        _need(s, "paths", k)
    for p in [s["paths"]["mesh_path"]] + [s["paths"]["forcing_stem"] + x + ".nc" for x in "UVWT"]:
        if not Path(p).is_file():
            raise SettingsError(f"file missing: {p}")
    dt = _integer(s, "run", "dt_s", 1)
    out_s = _number(s, "run", "output_interval_h") * 3600.0
    if out_s <= 0 or out_s % dt:
        raise SettingsError("[run] output_interval_h must be a positive multiple of dt_s")
    if _number(s, "run", "lifetime_days") <= 0:
        raise SettingsError("[run] lifetime_days must be > 0")
    area = release_area(s)
    with tempfile.TemporaryDirectory() as tmp:                       # the fork's own loader (WB1, BC1-BC3, lifetime)
        cfg_path = Path(tmp) / "run.toml"
        cfg_path.write_text(config_text(s))
        cfg = ri.load_run_config({ri.RUN_CONFIG_ENV: str(cfg_path)})
    constants = bi.biology_constants(cfg.biology, float(dt))
    origin, file_times = forcing_times(s)
    t = release_times(s, origin, file_times)
    notes = []
    if constants.daynight_mode == 0 and constants.dz_max_m > 0:
        notes.append("astronomical day / night with vmax > 0 needs BUILD task 3 merged (else the run refuses: NotImplementedError)")
    if constants.kz_constant > 0:
        notes.append("Kz > 0 needs BUILD task 4 merged; D-281 says vertical mixing off")
    return {"area": area, "origin": origin, "file_times": file_times, "t_release_s": t, "dt": dt, "notes": notes}


def run_length_limit_days(t_release, file_times) -> int:
    """The longest whole number of days from the first release that the forcing covers."""
    return int((file_times[-1] - t_release.min()) // DAY_S)


def particle_steps(t_release, t_end: float, dt: float, lifetime_s: float) -> int:
    """Particle-steps of a run ending at t_end: each larva from its release to min(t_end, release + lifetime)."""
    k_life = math.ceil(lifetime_s / dt)
    n = np.clip(np.floor((t_end - t_release) / dt), 0, k_life)
    return int(n.sum())
