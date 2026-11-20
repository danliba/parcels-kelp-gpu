"""G0.5 crop rule (MERGE_SPEC section 3, D-005 amended): the slice recomputed from the RAW hgr; rule 4 / R recomputed from the
RAW zgr and compared with PROVENANCE.json ("crop_rule4_landed") and with the mesh. Plus the G0.1 piece (section 7)."""
import json

import numpy as np
import pytest

from p0lib import (DERIVED, LAST_FORCING_X0, Crop, raw_forcing_origin, raw_hgr, raw_zgr, require, read_var)


def provenance():
    require(DERIVED / "PROVENANCE.json")
    return json.loads((DERIVED / "PROVENANCE.json").read_text())


def test_slice_rules_1_to_3_and_rule_4_east_edge(crop_peru, record_property):
    c = crop_peru
    y0, x0 = raw_forcing_origin()
    ymax = y0 + 437 - 1                                   # last forcing row (0-based global)
    assert (y0, x0) == (1117, 2125)
    assert c.ys == y0, "rule 1: the first forcing row is the frame row"                   # rule 1
    assert c.xe == LAST_FORCING_X0, "rule 4: xe is the last forcing column (0-based 2604)"  # rule 4
    # coordinates of the files: y, x are the 1-based global indices
    assert np.array_equal(c.y1, np.arange(c.ys + 1, c.ye + 2)) and np.array_equal(c.x1, np.arange(c.xs + 1, c.xe + 2))
    # independent recomputation from the raw hgr over the forcing box
    gp_box = raw_hgr("gphit", y0, ymax, x0, LAST_FORCING_X0)
    j0_box = y0 + int(np.nonzero(gp_box.max(axis=1) <= 0.0)[0][-1])        # rule 2 on the whole box columns
    gp = raw_hgr("gphit", c.ys, ymax, c.xs, c.xe)                           # rule 2 on the slice's own columns
    rowmax = gp.max(axis=1)
    j0 = c.ys + int(np.nonzero(rowmax <= 0.0)[0][-1])
    assert j0 == j0_box
    assert c.ye == j0 + 12, f"rule 2: ye = j0 + 12 ({j0 + 12}), got {c.ye}"
    assert c.ye <= ymax
    gl_box = raw_hgr("glamt", c.ys, c.ye, x0, LAST_FORCING_X0)
    i0 = x0 + int(np.nonzero(gl_box.min(axis=0) >= -100.0)[0][0])          # rule 3, rows of the slice
    assert c.xs == i0 - 13, f"rule 3: xs = i0 - 13 ({i0 - 13}), got {c.xs}"
    record_property("ys_ye_xs_xe_0based", [c.ys, c.ye, c.xs, c.xe])
    record_property("j0_i0", [j0, i0])
    record_property("ny_nx", [c.ny, c.nx])
    assert (c.ny, c.nx) == (c.ye - c.ys + 1, c.xe - c.xs + 1)
    # mesh file attributes (section 4) and the derived glamt/gphit lines
    assert int(c.attrs["orca_j0_1based"]) == c.ys + 1 and int(c.attrs["orca_i0_1based"]) == c.xs + 1
    jc0, ic0 = c.edge_lines()
    assert (c.ys + jc0, c.xs + ic0) == (j0, i0)


def test_rule4_set_R_recomputed_from_raw_zgr(crop_peru, record_property):
    c = crop_peru
    R = c.R                                                   # crop-local rows, from the RAW zgr
    prov = provenance()
    landed = prov["crop_rule4_landed"]
    rows_raw = {(c.ys + int(j) + 1, c.xe + 1, int(c.raw_ext[j, c.nx - 1])) for j in R}
    rows_prov = {(int(e["j_1based"]), int(e["i_1based"]), int(e["mbathy_raw"])) for e in landed}
    assert rows_raw == rows_prov, f"R from raw zgr {sorted(rows_raw)} != PROVENANCE {sorted(rows_prov)}"
    for e in landed:
        assert int(e["j0"]) == int(e["j_1based"]) - 1 and int(e["i0"]) == int(e["i_1based"]) - 1
        raw_lat = float(raw_hgr("gphit", int(e["j0"]), int(e["j0"]), int(e["i0"]), int(e["i0"]))[0, 0])
        assert abs(raw_lat - float(e["gphit"])) < 1e-4
    # the conductor's measurement of 2026-11-20: a different R is a finding for the human, not an automatic update
    assert len(R) == 7, f"|R| = {len(R)}, the conductor measured 7"
    lat = np.array([float(raw_hgr('gphit', c.ys + int(j), c.ys + int(j), c.xe, c.xe)[0, 0]) for j in R])
    assert np.all((lat >= -21.7) & (lat <= -21.1)), lat
    record_property("R_list", sorted(rows_raw))
    record_property("R_lat", lat.tolist())


def test_mesh_carries_rule4(crop_peru):
    c = crop_peru
    mb, mraw = c.mv("mbathy").astype(int), c.mv("mbathy_raw").astype(int)
    raw = raw_zgr("mbathy", c.ys, c.ye, c.xs, c.xe).astype(int)
    assert np.array_equal(mraw, raw), "mbathy_raw must equal the raw zgr mbathy at every crop cell"
    R = c.R
    onR = np.zeros(mb.shape, bool)
    onR[R, c.nx - 1] = True
    assert (mb[onR] == 0).all() and (mraw[onR] > 0).all()
    assert np.array_equal(mb[~onR], mraw[~onR]), "mbathy == mbathy_raw outside R"
    tm = c.mv("tmask")
    assert (tm[:, :, -1] == 0).all(), "the crop's last column is all land"
    for q in np.nonzero(onR[:, -1])[0]:
        assert (c.mv("e3t_0")[:, q, -1] == c.mv("e3t_1d")).all()
    # F corners of the element at (ny-1, nx-1) are finite
    assert np.isfinite(c.mv("glamf")[-1, -1]) and np.isfinite(c.mv("gphif")[-1, -1])
    # the R list of the file attributes equals PROVENANCE
    prov = provenance()["crop_rule4_landed"]
    assert int(c.attrs["crop_rule4_n_landed"]) == len(prov)
    for attr, key in (("crop_rule4_j_1based", "j_1based"), ("crop_rule4_i_1based", "i_1based"),
                      ("crop_rule4_mbathy_raw", "mbathy_raw")):
        assert [int(v) for v in np.atleast_1d(c.attrs[attr])] == [int(e[key]) for e in prov], attr


def test_piece_is_a_subslice_of_peru_and_follows_section_7(record_property):
    """MERGE_SPEC section 7: 32 x 32 T cells, rows jc-15..jc+16 around the row whose median gphit is closest to -12.0,
    last column = the first all-land column of those rows; no cell of R; equals the Peru mesh at its offset."""
    peru, piece = Crop("peru"), Crop("piece")
    assert (piece.ny, piece.nx) == (32, 32)
    dj, di = piece.ys - peru.ys, piece.xs - peru.xs
    assert dj >= 0 and di >= 0 and dj + 32 <= peru.ny and di + 32 <= peru.nx
    med = np.median(peru.mv("gphit"), axis=1)
    jc = int(np.argmin(np.abs(med + 12.0)))
    assert dj == jc - 15, f"piece rows: expected start {jc - 15}, got {dj}"
    rows = slice(dj, dj + 32)
    allland = (peru.mbathy[rows, :] == 0).all(axis=0)
    ie = int(np.nonzero(allland)[0][0])
    assert di + 31 == ie, f"piece last column: expected {ie}, got {di + 31}"
    for name in ("glamt", "gphit", "glamf", "gphif", "e1t", "e2t", "mbathy", "mbathy_raw", "e3t_ps", "hdepw"):
        assert np.array_equal(piece.mv(name), peru.mv(name)[rows, di:di + 32]), name
    for name in ("tmask", "e3t_0", "e3u_0", "e3v_0"):
        assert np.array_equal(piece.mv(name), peru.mv(name)[:, rows, di:di + 32]), name
    assert np.array_equal(piece.mv("mbathy"), piece.mv("mbathy_raw")), "the piece contains no cell of R"
    assert (piece.mv("tmask")[:, :, -1] == 0).all()
    assert (piece.mbathy > 0).any() and (piece.mbathy == 0).any()
    record_property("piece_offset_dj_di", [dj, di])
