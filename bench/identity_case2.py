"""D-196 coastal identity gate helper: bitwise comparison of two case 2 run directories.

    orchestra/bin/run python bench/identity_case2.py --ref-dir A --cand-dir B --out J.json [--md M.md]

Compares (1) the kelp_state dumps state_day01.npz / state_day10.npz per particle_id, every field bitwise (raw bytes viewed as
integers, NaN-safe: NaN payloads count), and the same set of ids; (2) the output files traj_day*.parquet row for row, every
column bitwise (row order counts). Exit 0 when identical, 1 when anything differs. No GPU, no fork imports.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

DUMP_DAYS = (1, 10)
FIRST = 20


def bits(a) -> np.ndarray:
    """A 1-d integer (or object) view of ``a`` such that equality is bitwise."""
    a = np.ascontiguousarray(a)
    if a.dtype.kind in "fiuMm":
        return a.view(f"u{a.dtype.itemsize}")
    if a.dtype.kind == "b":
        return a.view(np.uint8)
    return a.astype(object)


def _neq(x, y) -> np.ndarray:
    return np.asarray(bits(x) != bits(y), dtype=bool)


def _val(a, i):
    v = np.asarray(a)[i]
    return v.item() if hasattr(v, "item") else v


def compare_dump(ref_npz, cand_npz) -> dict:
    """Per-id bitwise comparison of two kelp_state dumps."""
    r, c = dict(np.load(ref_npz)), dict(np.load(cand_npz))
    out = {"fields": {}, "fields_only_ref": sorted(set(r) - set(c)), "fields_only_cand": sorted(set(c) - set(r))}
    ri, ci = r["particle_id"], c["particle_id"]
    ro, co = np.argsort(ri, kind="stable"), np.argsort(ci, kind="stable")
    ri, ci = ri[ro], ci[co]
    ids_ref, ids_cand = set(ri.tolist()), set(ci.tolist())
    out["n_ref"], out["n_cand"] = int(len(ri)), int(len(ci))
    out["ids_only_ref"] = sorted(ids_ref - ids_cand)[:FIRST]
    out["n_ids_only_ref"] = len(ids_ref - ids_cand)
    out["ids_only_cand"] = sorted(ids_cand - ids_ref)[:FIRST]
    out["n_ids_only_cand"] = len(ids_cand - ids_ref)
    out["duplicate_ids"] = bool(len(ids_ref) != len(ri) or len(ids_cand) != len(ci))
    common = np.array(sorted(ids_ref & ids_cand), dtype=ri.dtype)
    ir = np.searchsorted(ri, common)
    ic = np.searchsorted(ci, common)
    for f in sorted(set(r) & set(c)):
        a, b = r[f][ro][ir], c[f][co][ic]
        if a.shape != b.shape or a.dtype != b.dtype:
            out["fields"][f] = {"n_differ": int(len(common)), "dtype_or_shape_mismatch": [str(a.dtype), str(b.dtype)], "first": []}
            continue
        bad = np.flatnonzero(_neq(a, b).reshape(len(common), -1).any(axis=1)) if len(common) else np.array([], dtype=int)
        out["fields"][f] = {"n_differ": int(len(bad)),
                            "first": [{"particle_id": int(common[i]), "ref": _val(a, i), "cand": _val(b, i)} for i in bad[:FIRST]]}
    out["identical"] = bool(not out["fields_only_ref"] and not out["fields_only_cand"] and not out["n_ids_only_ref"]
                            and not out["n_ids_only_cand"] and not out["duplicate_ids"]
                            and all(v["n_differ"] == 0 for v in out["fields"].values()))
    return out


def _column(col):
    """(mask, values) of a pyarrow ChunkedArray: null mask and a numpy array with nulls filled."""
    import pyarrow as pa
    mask = np.asarray(col.is_null().to_numpy(zero_copy_only=False), dtype=bool)
    t = col.type
    if pa.types.is_floating(t) or pa.types.is_integer(t) or pa.types.is_boolean(t) or pa.types.is_temporal(t):
        zero = pa.scalar(0, type=t) if not pa.types.is_boolean(t) else pa.scalar(False)
        try:
            vals = col.fill_null(zero).to_numpy(zero_copy_only=False)
        except Exception:                                                                       # noqa: BLE001
            vals = np.array(col.to_pylist(), dtype=object)
    else:
        vals = np.array(col.to_pylist(), dtype=object)
    return mask, vals


def compare_table(ref_path, cand_path) -> dict:
    """Row-for-row bitwise comparison of two parquet files (all columns)."""
    import pyarrow.parquet as pq
    t1, t2 = pq.read_table(ref_path), pq.read_table(cand_path)
    out = {"n_rows_ref": int(t1.num_rows), "n_rows_cand": int(t2.num_rows), "columns": {},
           "columns_only_ref": sorted(set(t1.column_names) - set(t2.column_names)),
           "columns_only_cand": sorted(set(t2.column_names) - set(t1.column_names))}
    n = min(t1.num_rows, t2.num_rows)
    for name in t1.column_names:
        if name not in t2.column_names:
            continue
        m1, v1 = _column(t1[name])
        m2, v2 = _column(t2[name])
        if v1.dtype != v2.dtype:
            out["columns"][name] = {"n_differ": n, "dtype_mismatch": [str(v1.dtype), str(v2.dtype)], "first": []}
            continue
        v1, v2, m1, m2 = v1[:n], v2[:n], m1[:n], m2[:n]
        bad = np.flatnonzero((_neq(v1, v2) & ~(m1 & m2)) | (m1 != m2)) if n else np.array([], dtype=int)
        out["columns"][name] = {"n_differ": int(len(bad)),
                                "first": [{"row": int(i), "ref": None if m1[i] else _val(v1, i), "cand": None if m2[i] else _val(v2, i)}
                                          for i in bad[:FIRST]]}
    out["identical"] = bool(t1.num_rows == t2.num_rows and not out["columns_only_ref"] and not out["columns_only_cand"]
                            and all(v["n_differ"] == 0 for v in out["columns"].values()))
    return out


def build(ref_dir, cand_dir) -> dict:
    ref_dir, cand_dir = Path(ref_dir), Path(cand_dir)
    rep = {"ref_dir": str(ref_dir), "cand_dir": str(cand_dir), "dumps": {}, "outputs": {}}
    for d in DUMP_DAYS:
        name = f"state_day{d:02d}.npz"
        rp, cp = ref_dir / name, cand_dir / name
        if rp.exists() and cp.exists():
            rep["dumps"][str(d)] = compare_dump(rp, cp)
        else:
            rep["dumps"][str(d)] = {"missing": [str(p) for p in (rp, cp) if not p.exists()], "identical": False}
    names = sorted({p.name for p in ref_dir.glob("traj_day*.parquet")} | {p.name for p in cand_dir.glob("traj_day*.parquet")})
    for name in names:
        rp, cp = ref_dir / name, cand_dir / name
        if rp.exists() and cp.exists():
            rep["outputs"][name] = compare_table(rp, cp)
        else:
            rep["outputs"][name] = {"missing": [str(p) for p in (rp, cp) if not p.exists()], "identical": False}
    rep["no_output_files"] = not names
    ok = all(v["identical"] for v in rep["dumps"].values()) and all(v["identical"] for v in rep["outputs"].values()) and bool(names)
    rep["verdict"] = "identical" if ok else "differs"
    return rep


def to_md(rep: dict) -> str:
    L = [f"# Case 2 identity (D-196): {rep['verdict']}", "", f"- ref: `{rep['ref_dir']}`", f"- cand: `{rep['cand_dir']}`", ""]
    L += ["## kelp_state dumps", "", "| day | field | ids differing |", "|---|---|---|"]
    for d, v in rep["dumps"].items():
        if "missing" in v:
            L.append(f"| {d} | MISSING {', '.join(v['missing'])} | - |")
            continue
        for f, s in v["fields"].items():
            L.append(f"| {d} | {f} | {s['n_differ']} |")
        L.append(f"| {d} | ids only in ref / cand | {v['n_ids_only_ref']} / {v['n_ids_only_cand']} |")
    L += ["", "## output files", "", "| file | column | rows differing |", "|---|---|---|"]
    for n, v in rep["outputs"].items():
        if "missing" in v:
            L.append(f"| {n} | MISSING {', '.join(v['missing'])} | - |")
            continue
        for f, s in v["columns"].items():
            L.append(f"| {n} | {f} | {s['n_differ']} |")
        L.append(f"| {n} | rows ref / cand | {v['n_rows_ref']} / {v['n_rows_cand']} |")
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ref-dir", required=True)
    ap.add_argument("--cand-dir", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--md")
    a = ap.parse_args(argv)
    rep = build(a.ref_dir, a.cand_dir)
    Path(a.out).write_text(json.dumps(rep, indent=1, default=str))
    if a.md:
        Path(a.md).write_text(to_md(rep))
    print(rep["verdict"])
    return 0 if rep["verdict"] == "identical" else 1


if __name__ == "__main__":
    sys.exit(main())
