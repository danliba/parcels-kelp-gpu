"""Helpers of tests/contract/runloop/test_g33b_forcing_identity.py (P5a G3.3b; MERGE_SPEC v1.77 AC12). Test-engineer, P5-T4c.

RULES (as _rl.py, tests/contract/conftest.py classify_failure): no assert / pytest.fail / pytest.skip in this module (an
AssertionError raised outside a tests/contract/**/test_*.py file is classified "other"); helpers return data and the test
file asserts. Nothing here imports an implementation module; nothing writes the golden or derived data: every changed file is
a scratch copy under the caller's directory.
"""
from __future__ import annotations

import hashlib
import os
import shutil
from pathlib import Path

import parcels
import p2lib

KINDS = ("U", "V", "W")
VARS = {"U": "vozocrtx", "V": "vomecrty", "W": "vovecrtz"}


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def link_or_copy(src, dst) -> Path:
    """An unchanged copy of `src` at `dst` (a hard link when the file system allows it: same bytes, another path)."""
    dst = Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.link(src, dst)
    except OSError:
        shutil.copyfile(src, dst)
    return dst


def changed_copy(src, dst, mode: str) -> Path:
    """A real copy of `src` at `dst` with one change: mode "flip" = one byte in the middle XOR 0x01 (same size, other
    sha256); "append" = one byte 0x00 appended (other size, other sha256)."""
    dst = Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    size = os.path.getsize(dst)
    with open(dst, "r+b") as f:
        if mode == "flip":
            f.seek(size // 2)
            b = f.read(1)
            f.seek(size // 2)
            f.write(bytes([b[0] ^ 0x01]))
        else:
            f.seek(0, os.SEEK_END)
            f.write(b"\x00")
    return dst


def fieldset_from_files(files: dict):
    """p2lib.make_fieldset's construction (nemo_to_sgrid of the W10 crop, glamf / gphif coords, fillna(0.0),
    FieldSet.from_sgrid_conventions) over the given files {"U": path, "V": path, "W": path} (a kind may be omitted: that
    field is not built). Fresh each call (about 6 s, 1 GB)."""
    import xarray as xr

    def load(kind):
        da = xr.open_dataset(files[kind], decode_cf=True, mask_and_scale=True)[VARS[kind]]
        filled = da.fillna(0.0)                              # fillna drops encoding["source"]: put it back (AC12 (i), D-183)
        src = da.encoding.get("source")
        if src:
            filled.encoding["source"] = src
        return filled

    coords = xr.open_dataset(p2lib.PERU_MESH)[["glamf", "gphif"]]
    fields = {k: load(k) for k in KINDS if k in files}
    ds = parcels.convert.nemo_to_sgrid(fields=fields, coords=coords)
    return parcels.FieldSet.from_sgrid_conventions(ds)
