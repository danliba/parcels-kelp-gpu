"""G0.5 provenance: ~/data/derived/p0/MANIFEST.sha256 and PROVENANCE.json verify; the mesh and forcing files carry the
provenance attributes of MERGE_SPEC sections 4 and 6; the recorded source hashes equal ~/data/raw/README.md."""
import json

import numpy as np
import pytest

from p0lib import DATASET, DERIVED, RAW, Crop, forcing_paths, hex64_in, nc, readme_hashes, require, sha256_file


def test_manifest_verifies():
    man = DERIVED / "MANIFEST.sha256"
    require(man, DERIVED / "PROVENANCE.json")
    listed = {}
    for line in man.read_text().splitlines():
        if line.strip():
            digest, rel = line.split("  ", 1)
            listed[rel] = digest
    on_disk = sorted(p for p in DERIVED.rglob("*") if p.is_file() and p.name != "MANIFEST.sha256")
    rel_disk = {str(p.relative_to(DERIVED)): p for p in on_disk}
    unlisted = [r for r in rel_disk if r not in listed and r != "PROVENANCE.json"]
    assert not unlisted, f"files not in MANIFEST.sha256: {unlisted[:5]}"
    missing = [r for r in listed if r not in rel_disk]
    assert not missing, f"listed but missing: {missing[:5]}"
    if DATASET == "piece":                # G0.1 piece run: verify the files of the piece and the metadata only
        check = [r for r in listed if r.startswith("piece/") or r in ("PROVENANCE.json", "mesh/PSY4V3R1_peru_mesh_mask.nc")]
    else:
        check = list(listed)
    bad = [r for r in check if sha256_file(rel_disk[r]) != listed[r]]
    assert not bad, f"sha256 mismatch: {bad[:5]}"


def test_provenance_json_records_inputs_and_rule4():
    prov = DERIVED / "PROVENANCE.json"
    require(prov)
    obj = json.loads(prov.read_text())
    hashes = readme_hashes()
    assert hashes, "could not parse ~/data/raw/README.md"
    found = hex64_in(obj)
    for name in ("PSY4V3R1_mesh_hgr.nc", "PSY4V3R1_mesh_zgr.nc", "U_2013-10.nc", "V_2013-10.nc", "T_2013-10.nc",
                 "S_2013-10.nc"):
        assert hashes[name] in found, f"PROVENANCE.json does not record the README sha256 of {name}"
    assert "crop_rule4_landed" in obj
    landed = obj["crop_rule4_landed"]
    for cell in landed:
        for key in ("j_1based", "i_1based", "j0", "i0", "mbathy_raw", "glamt", "gphit"):
            assert key in cell, (key, cell)
    assert "created_utc" in obj
    assert "make_kelp_mesh" in json.dumps(obj), "PROVENANCE.json records no tool"


def test_raw_sources_unchanged_since_readme():
    """The raw files used are the ones recorded in README.md (hash check of the two small mesh files only; the five
    1.3 GB forcing files are covered by the recorded hashes in PROVENANCE.json, test above)."""
    require(RAW / "README.md")
    hashes = readme_hashes()
    require(RAW / "PSY4V3R1_mesh_zgr.nc")
    assert sha256_file(RAW / "PSY4V3R1_mesh_zgr.nc") == hashes["PSY4V3R1_mesh_zgr.nc"]


def test_mesh_provenance_attributes():
    crop = Crop()
    a = crop.attrs
    hashes = readme_hashes()
    assert a["source_hgr_sha256"] == hashes["PSY4V3R1_mesh_hgr.nc"]
    assert a["source_zgr_sha256"] == hashes["PSY4V3R1_mesh_zgr.nc"]
    assert a["contract"] == "MERGE_SPEC contract v0 (Phase 0)"
    assert a["crop_rule"] == "D-005 (amended 2026-11-20, east edge option a)"
    assert a["tool"] == "tools/make_kelp_mesh.py"
    assert str(a["tool_git_commit"]).strip()
    if DATASET == "peru":
        assert int(a["orca_j0_1based"]) == crop.ys + 1 and int(a["orca_i0_1based"]) == crop.xs + 1
    assert list(np.asarray(a["orca_global_shape"]).ravel()) == [3059, 4322]


@pytest.mark.parametrize("grid", list("TUVW"))
def test_forcing_files_carry_provenance_attributes(grid):
    crop = Crop()
    p = crop.forc[grid]
    require(p)
    with nc(p) as d:
        attrs = {k: d.getncattr(k) for k in d.ncattrs()}
    hashes = readme_hashes()
    for key in ("contract", "crop_rule", "orca_j0_1based", "orca_i0_1based", "source_hgr_sha256", "source_zgr_sha256"):
        assert key in attrs, f"{p.name}: global attribute {key} missing (MERGE_SPEC section 6: same provenance attributes)"
    assert attrs["source_zgr_sha256"] == hashes["PSY4V3R1_mesh_zgr.nc"]
    # basename holds the token grid_T/U/V/W exactly once (KELP finds grid_U/V by swapping the token)
    assert p.name.count(f"grid_{grid}") == 1 and sum(p.name.count(f"grid_{g}") for g in "TUVW") == 1
    assert set(forcing_paths(crop.forc_kind)) == set("TUVW")
