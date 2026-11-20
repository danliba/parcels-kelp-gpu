"""G0.5b faces (tolerances.yaml P0.G0.5b): adapter e3u_0 / e3v_0 vs min of the Fix_W e3t_full neighbours at every derived wet face
level, including the crop's last column / row (neighbour from the extension). Faces touching R are land and not compared."""
import numpy as np

from p0lib import KRNG, assert_exact


def test_e3u_e3v_vs_fixw_min(crop, fixw, record_property):
    c = crop
    f = fixw["e3t_full"]                                       # (50, ny+1, nx+1)
    k = np.arange(KRNG)[:, None, None]
    ref_u = np.minimum(f[:, :c.ny, :c.nx], f[:, :c.ny, 1:c.nx + 1])
    ref_v = np.minimum(f[:, :c.ny, :c.nx], f[:, 1:c.ny + 1, :c.nx])
    wet_u = k < c.levels("U", "der")[None]
    wet_v = k < c.levels("V", "der")[None]
    for w, wet, rawlev in (("U", wet_u, c.levels("U", "raw")), ("V", wet_v, c.levels("V", "raw"))):
        n_touch_R = int(((k < rawlev[None]) & ~wet).sum())
        record_property(f"e3{w.lower()}.n_faces_touching_R_not_compared", n_touch_R)
        record_property(f"e3{w.lower()}.n_wet_faces", int(wet.sum()))
        assert wet.any()
    assert_exact(c.mv("e3u_0"), ref_u, "e3u_0", record_property, mask=wet_u)
    assert_exact(c.mv("e3v_0"), ref_v, "e3v_0", record_property, mask=wet_v)
    # the last column / row are in the comparison (where wet): report their counts
    record_property("e3u.n_wet_last_column", int(wet_u[:, :, -1].sum()))
    record_property("e3v.n_wet_last_row", int(wet_v[:, -1, :].sum()))
