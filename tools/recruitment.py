"""Post-run recruitment from a particle output file (MERGE_SPEC RC1-RC6, BO7). Host only: NumPy and pyarrow.

Usage::

    orchestra/bin/run python tools/recruitment.py --input traj.parquet --settings settings.toml --out-csv out.csv

A larva is recruited iff at some output time it is alive (``bio_stage`` 1, 2 or 3), meets the criterion and is inside a
nursery polygon (RC2). The result counts, by UTC release date and release area, the larvae released and recruited (RC3).
The criterion, its thresholds and the polygons come from the settings file only (see
tools/recruitment_settings.example.toml).

Input: the fork's Parquet output of a run with ``[biology]`` (one file, forward run), or an Ichthyop NetCDF file (suffix
".nc", RC4). Both are read in batches into the same long table with the columns of `TABLE_COLUMNS`.

The release time of a larva is ``t - bio_age_s`` of its first row, and its release area is the area holding the position
of that row. A larva with no row at its release time (released between two outputs) is counted in the header note.
A release position in no release area gives the area "none"; on an edge shared by two areas, the first area in the
settings file wins.
"""

from __future__ import annotations

import argparse
import re
import sys
import tomllib
from collections import Counter
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

CRITERIA = ("length", "age", "length_or_age")
TABLE_COLUMNS = ("t", "x", "y", "z", "particle_id", "bio_stage", "bio_length_mm", "bio_age_s", "bio_cause")
#: Columns the recruitment itself reads; ``bio_death_t`` is used when present.
NEEDED_COLUMNS = ("t", "x", "y", "particle_id", "bio_stage", "bio_length_mm", "bio_age_s")
REQUIRED_KEYS = ("criterion", "length_mm", "age_days", "nurseries", "release_areas", "output_interval_s")
OPTIONAL_KEYS = ("t_origin", "placeholder")
#: Table column -> Ichthyop NetCDF variable, dimensions (time, drifter). ASSUMED names (contract gap G-RC): check them on
#: a real Ichthyop file before use (RC4).
ICHTHYOP_VARIABLES = {"x": "lon", "y": "lat", "z": "depth", "bio_length_mm": "length", "bio_stage": "stage", "bio_age_s": "age"}
BATCH_ROWS = 1_000_000
DAY_S = 86400.0
NO_AREA = "none"


class Table(dict):
    """A long table (dict of equal-length arrays) that also carries the clock origin its file states, or None."""

    t_origin = None


# ---------------------------------------------------------------------------------------------------- geometry (RC6)
def point_in_polygon(lon, lat, polygon):
    """Even-odd rule in planar (lon, lat), float64; a point on an edge or a vertex is inside.

    Parameters
    ----------
    lon, lat : array_like
        Point coordinates, degrees.
    polygon : sequence of (lon, lat)
        Vertices in order, either winding; closed implicitly.

    Returns
    -------
    numpy.ndarray of bool
    """
    px = np.atleast_1d(np.asarray(lon, np.float64))
    py = np.atleast_1d(np.asarray(lat, np.float64))
    poly = np.asarray(polygon, np.float64)
    out = np.zeros(px.shape, bool)
    low, high = poly.min(axis=0), poly.max(axis=0)
    near = np.nonzero((px >= low[0]) & (px <= high[0]) & (py >= low[1]) & (py <= high[1]))[0]
    if near.size == 0:
        return out
    px, py = px[near], py[near]
    inside = np.zeros(near.size, bool)
    edge = np.zeros(near.size, bool)
    for (x1, y1), (x2, y2) in zip(poly, np.roll(poly, -1, axis=0), strict=True):
        cross = (x2 - x1) * (py - y1) - (y2 - y1) * (px - x1)
        edge |= (
            (cross == 0.0)
            & (px >= min(x1, x2))
            & (px <= max(x1, x2))
            & (py >= min(y1, y2))
            & (py <= max(y1, y2))
        )
        if y1 != y2:
            crosses = (y1 > py) != (y2 > py)
            inside ^= crosses & (px < x1 + (py - y1) * (x2 - x1) / (y2 - y1))
    out[near] = inside | edge
    return out


# ---------------------------------------------------------------------------------------------------------- settings
def load_settings(path):
    """Read a recruitment settings file (TOML) and check it."""
    with open(path, "rb") as f:
        settings = tomllib.load(f)
    _check_settings(settings)
    return settings


def _check_settings(settings):
    missing = [k for k in REQUIRED_KEYS if k not in settings]
    unknown = [k for k in settings if k not in REQUIRED_KEYS + OPTIONAL_KEYS]
    if missing or unknown:
        raise ValueError(f"recruitment settings: missing keys {missing}, unknown keys {unknown}")
    if settings["criterion"] not in CRITERIA:
        raise ValueError(f"criterion must be one of {CRITERIA}, got {settings['criterion']!r}")
    for key in ("length_mm", "age_days", "output_interval_s"):
        if not np.isfinite(float(settings[key])):
            raise ValueError(f"{key} must be a finite number")
    for key in ("nurseries", "release_areas"):
        if not settings[key]:
            raise ValueError(f"{key} must name at least one polygon")
        for name, polygon in settings[key].items():
            a = np.asarray(polygon, np.float64)
            if a.ndim != 2 or a.shape[0] < 3 or a.shape[1] != 2 or not np.isfinite(a).all():
                raise ValueError(f"{key}.{name} must be at least three finite (lon, lat) vertices")
    if NO_AREA in settings["release_areas"]:
        raise ValueError(f"release area name {NO_AREA!r} is reserved for larvae outside every area")


def _parse_time(value):
    """A clock origin (text, TOML date or datetime) as a naive UTC datetime."""
    if isinstance(value, str):
        text = value.strip()
        if text.endswith(" UTC"):
            text = text[:-4]
        value = datetime.fromisoformat(text)
    if not isinstance(value, datetime):
        value = datetime(value.year, value.month, value.day)
    if value.tzinfo is not None:
        value = value.astimezone(UTC).replace(tzinfo=None)
    return value


def _origin_from_units(units):
    if units is None:
        return None
    m = re.fullmatch(r"\s*seconds since\s+(.+?)\s*", units)
    if m is None:
        raise ValueError(f"time units must be 'seconds since <time>', got {units!r}")
    return _parse_time(m.group(1))


def _origin(file_origin, settings):
    stated = settings.get("t_origin")
    stated = None if stated is None else _parse_time(stated)
    file_origin = None if file_origin is None else _parse_time(file_origin)
    if file_origin is not None and stated is not None and file_origin != stated:
        raise ValueError(f"t_origin differs: the file states {file_origin}, the settings {stated}")
    origin = file_origin if file_origin is not None else stated
    if origin is None:
        raise ValueError("t_origin is stated neither by the input file nor by the settings")
    return origin


# ----------------------------------------------------------------------------------------------------------- readers
def _parquet_source(path, columns):
    """(clock origin of the file or None, iterator of column dicts of at most BATCH_ROWS rows)."""
    pf = pq.ParquetFile(path)
    schema = pf.schema_arrow
    missing = [c for c in columns if c not in schema.names]
    if missing:
        raise ValueError(f"{path}: columns {missing} are missing (the output of a run with [biology] is needed)")
    dt = (schema.metadata or {}).get(b"kelp_dt_s")
    if dt is not None and float(dt) < 0:
        raise ValueError(f"{path}: backward run (kelp_dt_s {dt.decode()}); recruitment needs a forward run")
    units = (schema.field("t").metadata or {}).get(b"units")
    origin = _origin_from_units(None if units is None else units.decode())
    names = list(columns) + [c for c in ("bio_death_t",) if c in schema.names and c not in columns]

    def batches():
        for batch in pf.iter_batches(batch_size=BATCH_ROWS, columns=names):
            yield {n: batch.column(n).to_numpy(zero_copy_only=False) for n in names}

    return origin, batches()


def _ichthyop_source(path, columns):
    """As `_parquet_source`, for an Ichthyop NetCDF file; a (time, drifter) cell with no longitude is not a row."""
    import netCDF4

    names = [c for c in columns if c in ICHTHYOP_VARIABLES]
    with netCDF4.Dataset(str(path)) as d:
        missing = [v for v in ["time", *(ICHTHYOP_VARIABLES[c] for c in names)] if v not in d.variables]
        if missing:
            raise ValueError(f"{path}: variables {missing} are missing")
        units = getattr(d.variables["time"], "units", None)
        from_units = _origin_from_units(units) if units is not None and "since" in units else None
        attr = getattr(d, "t_origin", None)
        from_attr = None if attr is None else _parse_time(attr)
    if from_units is not None and from_attr is not None and from_units != from_attr:
        raise ValueError(f"{path}: t_origin attribute {from_attr} differs from the time units {from_units}")

    def batches():
        with netCDF4.Dataset(str(path)) as d:
            times = np.ma.filled(d.variables["time"][:], np.nan).astype(np.float64)
            x = d.variables[ICHTHYOP_VARIABLES["x"]]
            n = x.shape[1]
            ids = (
                np.asarray(d.variables["drifter_id"][:], np.int64)
                if "drifter_id" in d.variables
                else np.arange(n, dtype=np.int64)
            )
            step = max(1, BATCH_ROWS // max(n, 1))
            for i in range(0, len(times), step):
                part = times[i : i + step]
                lon = np.ma.filled(x[i : i + step, :].astype(np.float64), np.nan).ravel()
                keep = np.isfinite(lon)
                out = {"t": np.repeat(part, n)[keep], "particle_id": np.tile(ids, len(part))[keep]}
                for c in names:
                    if c == "x":
                        out[c] = lon[keep]
                        continue
                    v = d.variables[ICHTHYOP_VARIABLES[c]][i : i + step, :]
                    fill = -1 if c == "bio_stage" else np.nan
                    v = v if c == "bio_stage" else v.astype(np.float64)
                    out[c] = np.ma.filled(v, fill).ravel()[keep]
                if "bio_cause" in columns:
                    out["bio_cause"] = np.zeros(int(keep.sum()), np.int8)
                yield out

    return (from_units if from_units is not None else from_attr), batches()


def _source(path, columns):
    reader = _ichthyop_source if Path(path).suffix.lower() == ".nc" else _parquet_source
    return reader(path, columns)


def _whole_table(source):
    origin, batches = source
    parts = list(batches)
    table = Table({c: np.concatenate([p[c] for p in parts]) for c in parts[0]}) if parts else Table()
    table.t_origin = origin
    return table


def read_parquet(path):
    """The fork's Parquet output as one long table (whole file in memory; the CLI reads in batches instead)."""
    return _whole_table(_parquet_source(path, TABLE_COLUMNS))


def read_ichthyop(path):
    """An Ichthyop NetCDF file as the same long table (RC4; variable names: `ICHTHYOP_VARIABLES`)."""
    return _whole_table(_ichthyop_source(path, TABLE_COLUMNS))


def _table_batches(table):
    names = [c for c in (*NEEDED_COLUMNS, "bio_death_t") if c in table]
    for i in range(0, len(table["t"]), BATCH_ROWS):
        yield {c: np.asarray(table[c][i : i + BATCH_ROWS]) for c in names}


# --------------------------------------------------------------------------------------------------------- criterion
class _Larvae:
    """Per-larva state gathered over the batches: first row (release) and whether it was ever recruited."""

    FIELDS = ("t0", "x0", "y0", "age0", "stage0", "death0", "recruited")

    def __init__(self, settings):
        _check_settings(settings)
        self.settings = settings
        self.ids = np.empty(0, np.int64)
        self.t0 = np.empty(0)
        self.x0 = np.empty(0)
        self.y0 = np.empty(0)
        self.age0 = np.empty(0)
        self.stage0 = np.empty(0, np.int8)
        self.death0 = np.empty(0)
        self.recruited = np.empty(0, bool)
        self.intervals = Counter()
        self._last_time = None

    def _grow(self, new):
        ids = np.concatenate([self.ids, new])
        order = np.argsort(ids, kind="stable")
        self.ids = ids[order]
        for name in self.FIELDS:
            old = getattr(self, name)
            add = np.full(new.size, np.inf) if name == "t0" else np.zeros(new.size, old.dtype)
            setattr(self, name, np.concatenate([old, add])[order])

    def add(self, batch):
        t = np.asarray(batch["t"], np.float64)
        if t.size == 0:
            return
        pid = np.asarray(batch["particle_id"], np.int64)
        times = np.unique(t)
        if self._last_time is not None:
            times = np.unique(np.append(times, self._last_time))
        self.intervals.update(np.diff(times).tolist())
        self._last_time = times[-1]

        order = np.lexsort((t, pid))
        sorted_ids = pid[order]
        start = np.ones(t.size, bool)
        start[1:] = sorted_ids[1:] != sorted_ids[:-1]
        ids, first = sorted_ids[start], order[start]
        known = np.zeros(ids.size, bool)
        if self.ids.size:
            known = self.ids[np.minimum(np.searchsorted(self.ids, ids), self.ids.size - 1)] == ids
        if not known.all():
            self._grow(ids[~known])
        slot = np.searchsorted(self.ids, ids)
        earlier = t[first] < self.t0[slot]
        slot, first = slot[earlier], first[earlier]
        self.t0[slot] = t[first]
        self.x0[slot] = batch["x"][first]
        self.y0[slot] = batch["y"][first]
        self.age0[slot] = batch["bio_age_s"][first]
        self.stage0[slot] = batch["bio_stage"][first]
        self.death0[slot] = batch["bio_death_t"][first] if "bio_death_t" in batch else np.nan

        s = self.settings
        stage = np.asarray(batch["bio_stage"])
        by_length = np.asarray(batch["bio_length_mm"]) >= float(s["length_mm"])
        by_age = np.asarray(batch["bio_age_s"]) >= float(s["age_days"]) * DAY_S
        meets = {"length": by_length, "age": by_age, "length_or_age": by_length | by_age}[s["criterion"]]
        rows = np.nonzero((stage >= 1) & (stage <= 3) & meets)[0]
        slot = np.searchsorted(self.ids, pid[rows])
        open_ = ~self.recruited[slot]
        rows, slot = rows[open_], slot[open_]
        if rows.size:
            x = np.asarray(batch["x"][rows], np.float64)
            y = np.asarray(batch["y"][rows], np.float64)
            inside = np.zeros(rows.size, bool)
            for polygon in s["nurseries"].values():
                inside |= point_in_polygon(x, y, polygon)
            self.recruited[slot[inside]] = True

    def report(self, file_origin):
        s = self.settings
        origin = _origin(file_origin, s)
        dead = (self.stage0 == 0) & np.isfinite(self.death0)
        release = np.where(dead, self.death0, self.t0) - self.age0
        day0 = origin.replace(hour=0, minute=0, second=0, microsecond=0)
        seconds = (origin - day0) / timedelta(seconds=1) + release
        day = np.floor(seconds / DAY_S).astype(np.int64)

        areas = list(s["release_areas"])
        area = np.full(self.ids.size, len(areas), np.int64)
        for k, name in enumerate(areas):
            free = area == len(areas)
            area[free & point_in_polygon(self.x0, self.y0, s["release_areas"][name])] = k
        areas.append(NO_AREA)

        key = day * len(areas) + area
        keys, inverse = np.unique(key, return_inverse=True)
        released = np.bincount(inverse, minlength=keys.size)
        recruited = np.bincount(inverse[self.recruited], minlength=keys.size)
        rows = []
        for k, n, m in zip(keys.tolist(), released.tolist(), recruited.tolist(), strict=True):
            d, a = divmod(k, len(areas))
            released_on: date = (day0 + timedelta(days=d)).date()
            rows.append(
                {
                    "release_date": released_on.isoformat(),
                    "area": areas[a],
                    "n_released": n,
                    "n_recruited": m,
                    "percent": 100.0 * m / n,
                }
            )
        return {"header": self._header(int((self.age0 > 0).sum())), "rows": rows}

    def _header(self, n_late):
        s = self.settings
        x, y = f"length >= {s['length_mm']} mm", f"age >= {s['age_days']} d"
        rule = {"length": x, "age": y, "length_or_age": f"{x} or {y}"}[s["criterion"]]
        interval = float(s["output_interval_s"])
        parts = ["PLACEHOLDER SETTINGS"] if s.get("placeholder") else []
        parts += [
            f"Recruited: alive, inside a nursery and {rule} at an output time (criterion {s['criterion']!r}; "
            f"X = {s['length_mm']} mm, Y = {s['age_days']} d)",
            f"output interval {interval:g} s ({interval / 3600.0:g} h); a visit between two outputs is missed",
        ]
        if self.intervals:
            found = self.intervals.most_common(1)[0][0]
            if found != interval:
                parts.append(f"WARNING: the input's output times are {found:g} s apart, not the {interval:g} s of the settings")
        if n_late:
            parts.append(
                f"WARNING: {n_late} larvae have no row at their release time; their release area is that of the first row"
            )
        return ". ".join(parts) + "."


def _gather(batches, settings):
    larvae = _Larvae(settings)
    for batch in batches:
        larvae.add(batch)
    return larvae


def recruited_ids(table, settings):
    """Ids (sorted) of the larvae recruited at some output time (RC2)."""
    larvae = _gather(_table_batches(table), settings)
    return larvae.ids[larvae.recruited]


def report(table, settings):
    """``{"header": str, "rows": [...]}``: released and recruited counts and percent by release date and area (RC3, RC5)."""
    return _gather(_table_batches(table), settings).report(getattr(table, "t_origin", None))


def report_file(path, settings):
    """As `report`, reading an output file in batches and only the columns needed."""
    origin, batches = _source(path, NEEDED_COLUMNS)
    return _gather(batches, settings).report(origin)


# --------------------------------------------------------------------------------------------------------------- CLI
def _write_csv(path, result):
    import csv

    with open(path, "w", newline="") as f:
        f.write(f"# {result['header']}\n")
        writer = csv.DictWriter(f, ["release_date", "area", "n_released", "n_recruited", "percent"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(result["rows"])


def _format_table(result):
    width = max([4, *(len(r["area"]) for r in result["rows"])])
    lines = [result["header"], f"{'release_date':<12}  {'area':<{width}}  {'released':>9}  {'recruited':>9}  {'percent':>7}"]
    lines += [
        f"{r['release_date']:<12}  {r['area']:<{width}}  {r['n_released']:>9}  {r['n_recruited']:>9}  {r['percent']:>7.2f}"
        for r in result["rows"]
    ]
    return "\n".join(lines)


def main(argv=None):
    """Command line: write the CSV and print the table."""
    parser = argparse.ArgumentParser(description="Recruitment by release date and area from a particle output file.")
    parser.add_argument("--input", required=True, help="the run's Parquet output, or an Ichthyop .nc file")
    parser.add_argument("--settings", required=True, help="recruitment settings (TOML)")
    parser.add_argument("--out-csv", required=True, help="CSV file to write")
    args = parser.parse_args(argv)
    result = report_file(args.input, load_settings(args.settings))
    _write_csv(args.out_csv, result)
    print(_format_table(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
