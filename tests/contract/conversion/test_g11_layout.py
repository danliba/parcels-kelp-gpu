"""G1.1 layout_refusal (tolerances.yaml P1.G1.1 layout_refusal; MERGE_SPEC v1.1 H1, OPEN-1 (a)). Boolean.

detect_layout on the Peru mesh == the regional layout; the fixture's layout label; scratch meshes with Iperio = 1, Jperio = 1 or
NFold = 1 are refused (NotImplementedError whose message names the attribute).
"""
import shutil

import pytest

import p1lib
from p1lib import p1_static  # noqa: F401  (fixture)

ki = pytest.importorskip("parcels.kelp.interfaces")


def test_detect_layout_peru_is_regional(p1_static):
    """H1: pad_cols False, pad_row False, c0 0, ni 0, shape == raw shape, periodic False, fold None; the fixture's
    KELP label is 'no fold; unjoined raster edges (open where wet): S, N, E, W'; convert_mesh carries the same layout."""
    lay = ki.detect_layout(p1lib.PERU_MESH)
    ny, nx = (int(v) for v in p1_static["shape"])
    assert p1_static["info"]["layout_label"] == p1lib.LAYOUT_LABEL
    assert lay.raw_shape == (ny, nx)
    assert (lay.pad_cols, lay.pad_row, lay.c0, lay.ni) == (False, False, 0, 0)
    assert lay.shape == lay.raw_shape == (ny, nx)
    assert lay.periodic is False and lay.fold is None and not lay.halo_cols and not lay.halo_row
    assert ki.convert_mesh(p1lib.PERU_MESH).layout == lay


@pytest.mark.parametrize("attr", ["Iperio", "Jperio", "NFold"])
def test_periodic_or_folded_mesh_is_refused(attr, tmp_path):
    """H1: a scratch copy of the derived piece mesh with Iperio = 1, Jperio = 1 or NFold = 1 is refused with a message naming the
    attribute; the unedited copy is regional (control). The refusal is distinct from the stub's empty NotImplementedError."""
    import netCDF4
    p1lib.require(p1lib.PIECE_MESH, what="derived piece (data-clerk P0-T5)")
    ok = tmp_path / "ok.nc"
    bad = tmp_path / f"{attr}.nc"
    shutil.copy(p1lib.PIECE_MESH, ok)
    shutil.copy(p1lib.PIECE_MESH, bad)
    with netCDF4.Dataset(str(bad), "a") as d:
        d.setncattr(attr, __import__("numpy").int32(1))
    lay = ki.detect_layout(ok)
    assert lay.pad_cols is False and lay.pad_row is False and lay.c0 == 0 and lay.ni == 0
    with pytest.raises(NotImplementedError) as ei:
        ki.detect_layout(bad)
    assert attr in str(ei.value), f"the refusal must name {attr}: {str(ei.value)!r}"
    with pytest.raises(NotImplementedError) as ei:
        ki.convert_mesh(bad)
    assert attr in str(ei.value)
