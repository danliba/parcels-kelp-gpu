"""F-SUN generator (STAGING, P6-O1): independent sunrise / sunset reference.

Meeus-based NOAA Solar Calculator algorithm (NOAA GML "Solar Calculator" / spreadsheet; Meeus, Astronomical
Algorithms, 2nd ed., ch. 7, 22, 25, 28), implemented from the published equations. NOT the fork's Spencer form.
No fork / kelp / tools imports. Run: orchestra/bin/run python /abs/oracle/p6/sun_reference.py --out DIR

Convention (recorded): longitude degrees EAST positive, latitude degrees north; solar day k = the UTC calendar date k;
sunrise = solar noon - HA, sunset = solar noon + HA (minutes from 00:00 UTC of date k, may be < 0 or > 1440 in the
box's west); zenith 90.833 deg (altitude -0.833 deg: refraction 34' + solar semi-diameter 16') for the main
arrays, also 90.0 deg. Times in s since the clock origin 2013-10-01T12:00:00 UTC (MERGE_SPEC v1.16 T1, C9).
As in NOAA's JavaScript calculator the event time is refined once: the declination and equation of time are
re-evaluated at the first estimate of the event.
"""
import argparse, datetime as dt, hashlib, json, math, os
import numpy as np

ORIGIN = dt.datetime(2013, 10, 1, 12, 0, 0)


def julian_day(y, m, d):  # Meeus ch.7, Gregorian, 0h UT of the date
    if m <= 2:
        y -= 1
        m += 12
    A = math.floor(y / 100)
    B = 2 - A + math.floor(A / 4)
    return math.floor(365.25 * (y + 4716)) + math.floor(30.6001 * (m + 1)) + d + B - 1524.5


def sun_pos(jd):
    """declination (deg), equation of time (min) at Julian day jd (NOAA spreadsheet columns)."""
    T = (jd - 2451545.0) / 36525.0
    L0 = (280.46646 + T * (36000.76983 + T * 0.0003032)) % 360.0
    M = 357.52911 + T * (35999.05029 - 0.0001537 * T)
    e = 0.016708634 - T * (0.000042037 + 0.0000001267 * T)
    Mr = math.radians(M)
    C = (math.sin(Mr) * (1.914602 - T * (0.004817 + 0.000014 * T))
         + math.sin(2 * Mr) * (0.019993 - 0.000101 * T) + math.sin(3 * Mr) * 0.000289)
    true_long = L0 + C
    omega = 125.04 - 1934.136 * T
    lam = true_long - 0.00569 - 0.00478 * math.sin(math.radians(omega))
    eps0 = 23.0 + (26.0 + (21.448 - T * (46.815 + T * (0.00059 - T * 0.001813))) / 60.0) / 60.0
    eps = eps0 + 0.00256 * math.cos(math.radians(omega))
    decl = math.degrees(math.asin(math.sin(math.radians(eps)) * math.sin(math.radians(lam))))
    y = math.tan(math.radians(eps / 2.0)) ** 2
    L0r = math.radians(L0)
    eqt = 4.0 * math.degrees(y * math.sin(2 * L0r) - 2 * e * math.sin(Mr)
                             + 4 * e * y * math.sin(Mr) * math.cos(2 * L0r)
                             - 0.5 * y * y * math.sin(4 * L0r) - 1.25 * e * e * math.sin(2 * Mr))
    return decl, eqt


def hour_angle(lat, decl, zen):
    la, de = math.radians(lat), math.radians(decl)
    c = math.cos(math.radians(zen)) / (math.cos(la) * math.cos(de)) - math.tan(la) * math.tan(de)
    if abs(c) > 1:
        raise ValueError(f"no sunrise/sunset lat={lat} decl={decl}")
    return math.degrees(math.acos(c))


def events_min(lat, lon_east, y, m, d, zen=90.833):
    """(sunrise, sunset, noon) in minutes from 00:00 UTC of the UTC date (y, m, d)."""
    jd0 = julian_day(y, m, d)
    out = []
    # solar noon, refined once at its own time
    decl, eqt = sun_pos(jd0 + 0.5)
    noon = 720.0 - 4.0 * lon_east - eqt
    decl, eqt = sun_pos(jd0 + noon / 1440.0)
    noon = 720.0 - 4.0 * lon_east - eqt
    for sign in (-1.0, +1.0):
        decl, eqt = sun_pos(jd0 + noon / 1440.0)
        t = noon + sign * 4.0 * hour_angle(lat, decl, zen)
        decl, eqt = sun_pos(jd0 + t / 1440.0)  # refine at the first estimate
        t = (720.0 - 4.0 * lon_east - eqt) + sign * 4.0 * hour_angle(lat, decl, zen)
        out.append(t)
    return out[0], out[1], noon


def secs_since_origin(y, m, d, minutes):
    return (dt.datetime(y, m, d) - ORIGIN).total_seconds() + minutes * 60.0


def iso(sec):
    return (ORIGIN + dt.timedelta(seconds=float(sec))).strftime("%Y-%m-%dT%H:%M:%S.%f")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--mesh", default=os.path.expanduser("~/data/derived/p0/mesh/PSY4V3R1_peru_mesh_mask.nc"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    import netCDF4
    m = netCDF4.Dataset(a.mesh)
    glam, gphi = m["glamt"][:].data, m["gphit"][:].data
    ny, nx = glam.shape
    cells = [("SW", 0, 0), ("SE", 0, nx - 1), ("NW", ny - 1, 0), ("NE", ny - 1, nx - 1), ("centre", ny // 2, nx // 2)]
    pts = [(n, j, i, float(glam[j, i]), float(gphi[j, i])) for n, j, i in cells]
    dates = [(2013, mo, 1) for mo in range(1, 13)]
    ks = (-1, 0, 1)  # solar days d-1, d, d+1 (SN2)
    res = {}
    for zen in (90.833, 90.0):
        sr = np.zeros((len(pts), len(dates), 3)); ss = np.zeros_like(sr); noon = np.zeros_like(sr)
        for p, (_, _, _, lo, la) in enumerate(pts):
            for q, (y, mo, d) in enumerate(dates):
                for r, k in enumerate(ks):
                    day = dt.date(y, mo, d) + dt.timedelta(days=k)
                    s1, s2, nn = events_min(la, lo, day.year, day.month, day.day, zen)
                    sr[p, q, r] = secs_since_origin(day.year, day.month, day.day, s1)
                    ss[p, q, r] = secs_since_origin(day.year, day.month, day.day, s2)
                    noon[p, q, r] = secs_since_origin(day.year, day.month, day.day, nn)
        res[zen] = (sr, ss, noon)
    sr, ss, noon = res[90.833]
    sr0, ss0, _ = res[90.0]
    d0 = np.array([(dt.datetime(*x) - ORIGIN).total_seconds() for x in dates])
    iso_rows = [[(pts[p][0], f"{y}-{mo:02d}-{d:02d}", iso(sr[p, q, 1]), iso(ss[p, q, 1]))
                 for q, (y, mo, d) in enumerate(dates)] for p in range(len(pts))]
    npz = os.path.join(a.out, "sun_reference.npz")
    np.savez(npz, point_names=np.array([p[0] for p in pts]), point_j=np.array([p[1] for p in pts]),
             point_i=np.array([p[2] for p in pts]), point_lon=np.array([p[3] for p in pts]),
             point_lat=np.array([p[4] for p in pts]), date_ymd=np.array(dates), date_s0=d0,
             solar_day_offsets=np.array(ks), sunrise_s=sr, sunset_s=ss, solar_noon_s=noon,
             sunrise_zenith90_s=sr0, sunset_zenith90_s=ss0, zenith_deg=np.array(90.833))
    with open(os.path.join(a.out, "sun_reference.json"), "w") as f:
        json.dump({"convention": "lon east+, UTC, s since 2013-10-01T12:00:00 UTC, zenith 90.833 (altitude -0.833 deg); "
                   "arrays (point, date, solar day k in {d-1,d,d+1}); date = first day of each month 2013",
                   "points": [dict(name=p[0], j=p[1], i=p[2], lon=p[3], lat=p[4]) for p in pts],
                   "iso_solar_day_d": iso_rows}, f, indent=1)
    # ---- self-checks
    fails = []
    def chk(name, exp, got, ok):
        print(f"{'PASS' if ok else 'FAIL'}  {name}: expected {exp}; measured {got}")
        if not ok: fails.append(name)
    for p, (nm, *_r) in enumerate(pts):
        okord = bool(np.all(sr[p] < noon[p]) and np.all(noon[p] < ss[p]))
        chk(f"sunrise < noon < sunset ({nm})", "all 36", okord, okord)
    # equinox day length at equator (lon 0, lat 0): 2013-03-20, zenith 90.0 -> ~12 h (within a few min), 90.833 -> ~12h07
    s1, s2, _ = events_min(0.0, 0.0, 2013, 3, 20, 90.0)
    chk("equinox day length equator, zenith 90 (h)", "12.0 +-0.02", round((s2 - s1) / 60, 4), abs((s2 - s1) / 60 - 12) < 0.02)
    s1, s2, _ = events_min(0.0, 0.0, 2013, 3, 20, 90.833)
    chk("equinox day length equator, zenith 90.833 (h)", "12.12 +-0.03 (refraction adds ~7 min)", round((s2 - s1) / 60, 4),
        abs((s2 - s1) / 60 - 12.12) < 0.03)
    # solstice day length 30 S, zenith 90.833: geometric formula with decl=+-23.44 gives ~ 10.2 h (Jun) / 14.1 h (Dec)
    for (mo, d, exp, nm) in ((6, 21, 10.2, "June"), (12, 21, 14.1, "December")):
        s1, s2, _ = events_min(-30.0, -75.0, 2013, mo, d, 90.833)
        L = (s2 - s1) / 60
        chk(f"solstice day length 30 S {nm} (h)", f"{exp} +-0.15 (textbook: ~10.2 / ~14.1)", round(L, 4), abs(L - exp) < 0.15)
    # external published value (recalled from timeanddate.com, NOT fetched in this run): London 2013-06-21
    # sunrise 04:43 BST = 03:43 UTC, sunset 21:21 BST = 20:21 UTC (lat 51.5072 N, lon -0.1276 E), +-2 min
    s1, s2, _ = events_min(51.5072, -0.1276, 2013, 6, 21, 90.833)
    chk("external London 2013-06-21 sunrise (UTC min; 03:43 = 223)", "223 +-2", round(s1, 2), abs(s1 - 223) <= 2)
    chk("external London 2013-06-21 sunset (UTC min; 20:21 = 1221)", "1221 +-2", round(s2, 2), abs(s2 - 1221) <= 2)
    # finite
    chk("all finite", True, bool(np.isfinite(sr).all() and np.isfinite(ss).all()), bool(np.isfinite(sr).all() and np.isfinite(ss).all()))
    # box-west crosses UTC midnight: sunset of solar day d at SW corner after the next UTC midnight at least once
    cross = bool(np.any(ss[0, :, 1] - d0 > 86400))
    chk("SW corner sunset crosses 24:00 UTC on some date (SN2 premise)", True, cross, cross)
    with open(os.path.join(a.out, "SELFCHECK.txt"), "w") as f:
        f.write("all PASS\n" if not fails else "FAIL: " + ", ".join(fails) + "\n")
    print("sha256", npz, sha(npz))
    if fails:
        raise SystemExit(1)

if __name__ == "__main__":
    main()
