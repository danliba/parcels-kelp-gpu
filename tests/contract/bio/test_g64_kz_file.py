"""G6.4 Kz from a file: reading, cleaning, interpolation (tolerances.yaml P6.G6.4 kz_cleaning, kz_interpolation; MERGE_SPEC
v1.89 KZ2-KZ6, KZ8, RW1, RW2, RW4). DRAFT (P6-T2a2), not frozen.

Fixture F-KZ (oracle-keeper): ~/data/staging/p6/kz (root constant `P6_FIXTURE_ROOT` in _biolib.py): kz_constant.nc,
kz_linear.nc, kz_curved.nc (votkeavt float32 (2, 50, 390, 373), _FillValue 1.0e20, fill at land and below the floor,
150 negatives per record, one all-fill wet column (195, 100), 10 NaN in curved record 1) and kz_expected_<name>.npy (the
cleaned arrays, built by the oracle-keeper by a separate code path). Raw values are re-read here with netCDF4, masking
off, never through the fork.

Interpolation tests observe K(z), K'(z) only through the walk: with one sub-step (kz_substep_max = 1) the new z after one
step equals the NumPy reference of RW1 / RW2 with KZ4 / KZ5 / KZ6 (K_nlev = 0.0 at the floor, layer by searchsorted,
K'_l, blend rn(rn(beta xA) + rn(alpha xB))) and the draw of RW5, bitwise for one fold reading (gap G-1, _biolib.py).

TEST INPUTS (recorded): dt 1200 s; seed 20131001; step_i 11; ids 0..9999; z uniform in [0, H] plus every level interface
zw[k] exactly and H exactly; columns deep, shelf, partial; blend alpha_end 0.5 (BLEND, records 0 and 1), mode A (record 0)
and mode B (record 1); kz_substep_max 1; c_curv 1.0, c_jump 0.5 for the record-object test with kz_substep_max 16.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
from pathlib import Path

import numpy as np
import pytest

import p2lib
import parcels
import parcels.gpu.bio.interfaces as bi
import parcels.kelp.io.interfaces as kio
import _biolib as B

DT = 1200.0
NAMES = ("constant", "linear", "curved")


def _need():
    p2lib.need(*[B.KZ_DIR / f"kz_{n}.nc" for n in NAMES], *[B.KZ_DIR / f"kz_expected_{n}.npy" for n in NAMES],
               B.KZ_DIR / "kz_injected_curved.npz", what="F-KZ fixture")


def _st_file(name, nmax=1, c_curv=1.0, c_jump=0.5):
    return B.settings(kz_source="file", kz_constant_m2_per_s=None, kz_file=str(B.KZ_DIR / f"kz_{name}.nc"),
                      kz_variable=B.KZ_VARIABLE, kz_substep_c_curv=c_curv, kz_substep_c_jump=c_jump,
                      kz_substep_max=nmax, growth_c1_mm_per_day=0.0, growth_c2_mm_per_day_per_degc=0.0,
                      length_init_mm=1.0, length_hatch_mm=2.0, length_feeding_mm=3.0)


@pytest.mark.parametrize("name", NAMES)
def test_kz3_cleaning_bitwise_and_exact_counts(name, record_property):
    """P6.G6.4 kz_cleaning (bitwise arrays, exact counts): read_kz_raw returns the stored float32 values (masking off) and
    the variable's attributes; clean_kz: fill / NaN -> 0.0 (land, counted), finite < 0 -> 0.0 (counted), every other value
    unchanged bit for bit, valid_* not applied; equals the oracle-keeper's expected array AND an independent cleaning of
    the netCDF4 raw values; counts equal the independent counts; the input is not modified; a new float32 array."""
    assert B.entry_is_exact("kz_cleaning")
    _need()
    m = B.mesh()
    for rec in (0, 1):
        raw_ref, attrs_ref = B.raw_kz(name, rec)
        raw, attrs = bi.read_kz_raw(B.KZ_DIR / f"kz_{name}.nc", B.KZ_VARIABLE, rec, m)
        assert raw.dtype == np.float32 and raw.shape == m.e3t.shape
        assert B.same_bits(raw.view(np.uint32), raw_ref.view(np.uint32)), "raw values differ from the stored ones"
        assert float(attrs["_FillValue"]) == float(attrs_ref["_FillValue"])
        raw_copy = raw.copy()
        cleaned, counts = bi.clean_kz(raw, attrs)
        assert np.array_equal(raw.view(np.uint32), raw_copy.view(np.uint32)), "clean_kz modified its input"
        assert cleaned.dtype == np.float32 and cleaned is not raw
        exp = np.asarray(B.expected_clean(name, rec))
        assert np.array_equal(cleaned.view(np.uint32), exp.view(np.uint32)), f"{name} record {rec}: differs from F-KZ expected"
        ind, (n_land, n_neg, n_out) = B.clean_reference(raw_ref, attrs_ref)
        assert np.array_equal(cleaned.view(np.uint32), ind.view(np.uint32))
        assert (counts.n_land, counts.n_negative, counts.n_outside_valid) == (n_land, n_neg, n_out)
        assert counts.n_negative >= 150 and counts.n_land > 1_000_000 and counts.n_outside_valid == 0
        record_property(f"{name}_rec{rec}_counts", [counts.n_land, counts.n_negative, counts.n_outside_valid])


def test_kz3_valid_range_attributes_are_counted_not_applied_and_missing_value_is_land():
    """KZ3: valid_min / valid_max / valid_range are NOT applied (values outside stay unchanged) but counted; `missing_value`
    counts as land like `_FillValue`; NaN is land; a finite negative becomes 0.0 and is counted as negative. Three
    unambiguous cases (no value is both outside a valid bound and land / negative)."""
    def run(vals, attrs):
        raw = np.array([[vals]], np.float32)
        out, counts = bi.clean_kz(raw, attrs)
        return raw, out, counts
    fill = np.float32(1.0e20)
    # (a) valid_min / valid_max: 5.0 and 9e9 are outside [0, 1], kept unchanged and counted
    raw, out, cnt = run([1.0e-3, 5.0, 7.0e-2, 9.0e9], {"_FillValue": fill, "valid_min": np.float32(0.0),
                                                        "valid_max": np.float32(1.0)})
    assert np.array_equal(out.view(np.uint32), raw.view(np.uint32))
    assert (cnt.n_land, cnt.n_negative, cnt.n_outside_valid) == (0, 0, 2)
    # (b) valid_range as a pair
    raw, out, cnt = run([1.0e-3, 5.0, 0.5], {"_FillValue": fill, "valid_range": np.array([0.0, 1.0], np.float32)})
    assert np.array_equal(out.view(np.uint32), raw.view(np.uint32)) and cnt.n_outside_valid == 1
    # (c) land by _FillValue, missing_value and NaN; a negative; every other value unchanged
    raw, out, cnt = run([1.0e-3, -9.0e9, np.nan, 1.0e20, -1.0e-3, 2.0e-3],
                        {"_FillValue": fill, "missing_value": np.float32(-9.0e9)})
    want = np.array([[[1.0e-3, 0.0, 0.0, 0.0, 0.0, 2.0e-3]]], np.float32)
    assert np.array_equal(out.view(np.uint32), want.view(np.uint32))
    assert (cnt.n_land, cnt.n_negative, cnt.n_outside_valid) == (3, 1, 0)


def test_kz2_refusals_name_kz_file(tmp_path):
    """KZ2: a packed variable (scale_factor / int storage), other dimension names or order, or a (K, ny, nx) different from
    the mesh's raise ValueError naming `kz_file`. (Time-axis equality with the fieldset is K3's, not this function's.)"""
    import netCDF4
    m = B.mesh()
    K, ny, nx = m.e3t.shape

    def write(path, shape, dims, packed=False):
        with netCDF4.Dataset(str(path), "w") as ds:
            for nme, ln in zip(dims, shape):
                ds.createDimension(nme, ln)
            v = ds.createVariable(B.KZ_VARIABLE, "i2" if packed else "f4", dims)
            if packed:
                v.scale_factor = np.float32(1.0e-6)
                v.add_offset = np.float32(0.0)
            v[:] = np.zeros(shape, v.dtype)

    cases = {"packed": ((1, K, ny, nx), ("time_counter", "depthw", "y", "x"), True),
             "wrong_shape": ((1, K, ny - 1, nx), ("time_counter", "depthw", "y", "x"), False),
             "wrong_dims": ((1, ny, K, nx), ("time_counter", "y", "depthw", "x"), False)}
    for key, (shape, dims, packed) in cases.items():
        path = tmp_path / f"{key}.nc"
        write(path, shape, dims, packed)
        with pytest.raises(ValueError) as ei:
            bi.read_kz_raw(path, B.KZ_VARIABLE, 0, m)
        assert "kz_file" in str(ei.value), f"{key}: message does not name kz_file: {ei.value}"


def test_kz3_the_three_counts_are_disjoint():
    """KZ3 (precision 2026-12-17, P6-T1g, D-276 Q5): each raw value is classified once, in the order land (fill / missing_value
    compared as float32, or NaN) -> negative -> outside valid_*; a land or negative value never counts in n_outside_valid whatever
    its relation to the valid attributes. Values: 1e20 (fill, above valid_max), NaN, -5.0 (below valid_min, negative), -1e-3
    (negative), 0.5 (kept, inside), 7.0 (kept, above valid_max) -> (2, 2, 1); a fill equal to a value that is also below valid_min
    counts as land only."""
    fill = np.float32(1.0e20)
    raw = np.array([[[1.0e20, np.nan, -5.0, -1.0e-3, 0.5, 7.0]]], np.float32)
    out, cnt = bi.clean_kz(raw, {"_FillValue": fill, "valid_min": np.float32(0.0), "valid_max": np.float32(1.0)})
    assert (cnt.n_land, cnt.n_negative, cnt.n_outside_valid) == (2, 2, 1)
    want = np.array([[[0.0, 0.0, 0.0, 0.0, 0.5, 7.0]]], np.float32)
    assert np.array_equal(out.view(np.uint32), want.view(np.uint32))
    out2, cnt2 = bi.clean_kz(np.array([[[-9.0e9, 2.0]]], np.float32),
                             {"_FillValue": fill, "missing_value": np.float32(-9.0e9), "valid_min": np.float32(0.0)})
    assert (cnt2.n_land, cnt2.n_negative, cnt2.n_outside_valid) == (1, 0, 0), "missing_value below valid_min is land only"
    assert float(out2[0, 0, 0]) == 0.0 and float(out2[0, 0, 1]) == 2.0


def test_kz2_fkz_fixture_facts():
    """KZ2 F-KZ facts (recorded 2026-12-17, P6-T1g, D-276 Q5, P6-O1; facts of the fixture, not rules): the three files hold the variable
    `votkeavt` as float32 with dimensions named (time_counter, depthw, y, x) of sizes (2, 50, 390, 373), `_FillValue` float32 1.0e20,
    no floor W point (50 = the mesh's K), and the reader accepts them (KZ2's "(time, depthw, y, x)" is the dimension ORDER: a file
    with other dimension names in the same order is read too)."""
    import netCDF4
    _need()
    m = B.mesh()
    for name in NAMES:
        with netCDF4.Dataset(str(B.KZ_DIR / f"kz_{name}.nc")) as ds:
            v = ds[B.KZ_VARIABLE]
            assert B.KZ_VARIABLE == "votkeavt" and v.dtype == np.float32
            assert tuple(v.dimensions) == ("time_counter", "depthw", "y", "x") and tuple(v.shape) == (2, 50, 390, 373)
            assert np.float32(v.getncattr("_FillValue")) == np.float32(1.0e20)
            assert v.shape[1] == m.e3t.shape[0]
    import tempfile
    import pathlib
    K, ny, nx = m.e3t.shape
    with tempfile.TemporaryDirectory() as d:
        path = pathlib.Path(d) / "renamed.nc"
        with netCDF4.Dataset(str(path), "w") as ds:
            for nme, ln in zip(("t", "lev", "a", "b"), (1, K, ny, nx)):
                ds.createDimension(nme, ln)
            ds.createVariable(B.KZ_VARIABLE, "f4", ("t", "lev", "a", "b"))[:] = np.zeros((1, K, ny, nx), np.float32)
        raw, _ = bi.read_kz_raw(path, B.KZ_VARIABLE, 0, m)
        assert raw.shape == (K, ny, nx) and raw.dtype == np.float32


def test_kz3_a_larva_in_an_all_fill_wet_column_is_not_mixed():
    """KZ3 / KZ4 test idea: a larva in the all-fill wet column (195, 100) of every F-KZ file: the cleaned K is 0.0 at every
    W point, so K' = 0, K* = 0, s = 0 and z is bitwise unchanged for ANY in-range z (RW6 fold = identity in range, D-276 Q3; off-grid
    values included), for a step in file mode with the cleaned records."""
    _need()
    m = B.mesh()
    with np.load(B.KZ_DIR / "kz_injected_curved.npz") as zz:
        j, i = (int(x) for x in zz["allfill_col"])
    assert m.nlev[j, i] > 0
    z = np.array([0.25, 3.5, 10.0, 30.5, 60.0, 0.1, 1.0 / 3.0, 17.123456789, 41.7, 0.0])
    z = z[z < float(B.column_depth(j, i))]
    for name in NAMES:
        st = _st_file(name)
        c = bi.biology_constants(st, DT)
        recs = [bi.build_kz_record(B.KZ_DIR / f"kz_{name}.nc", B.KZ_VARIABLE, r, m, c, st) for r in (0, 1)]
        assert (recs[0].kz[:, j, i] == 0.0).all()
        lv = B.Larvae.in_column(j, i, z, B.make_bsoa(len(z), stage=1))
        field = B.empty_temp_field()
        B.set_column_temp(field, j, i, np.full(field.shape[0], 15.0))
        run = B.Run(st, DT, lv, tracer=bi.RecordTracer(0, field), kz=(recs[0], recs[1]))
        z0 = lv.z.copy()
        run.step(0)
        assert B.same_bits(lv.z, z0), f"{name}: z moved in an all-fill column"


def test_kz8_cpu_record_object_equals_the_separate_host_calls():
    """KZ8 / KZ2-KZ4 / RW4: build_kz_record = read_kz_raw + clean_kz + kz_substeps: record index, cleaned float32 array
    (bitwise the F-KZ expected array), int32 sub-step counts, KzCleaningCounts and n_capped (wet columns with n ==
    kz_substep_max)."""
    _need()
    m = B.mesh()
    st = _st_file("curved", nmax=3, c_curv=0.5, c_jump=0.5)
    c = bi.biology_constants(st, DT)
    for rec in (0, 1):
        r = bi.build_kz_record(B.KZ_DIR / "kz_curved.nc", B.KZ_VARIABLE, rec, m, c, st)
        raw, attrs = bi.read_kz_raw(B.KZ_DIR / "kz_curved.nc", B.KZ_VARIABLE, rec, m)
        cleaned, counts = bi.clean_kz(raw, attrs)
        n, capped = bi.kz_substeps(cleaned, m, DT, 0.5, 0.5, 3)
        assert r.record == rec and r.kz.dtype == np.float32 and r.kz_nsub.dtype == np.int32
        exp = np.asarray(B.expected_clean("curved", rec))
        assert np.array_equal(r.kz.view(np.uint32), exp.view(np.uint32))
        assert np.array_equal(r.kz.view(np.uint32), cleaned.view(np.uint32))
        assert np.array_equal(r.kz_nsub, n) and r.n_capped == capped and capped > 0
        assert r.counts == counts


def test_kz5_kz6_interpolation_in_z_and_time_via_the_walk(record_property):
    """P6.G6.4 kz_interpolation (bitwise): F-KZ constant / linear / curved, columns deep, shelf, partial, 10^4 depths each
    (uniform in [0, H], every level interface exactly, z = H), one sub-step, modes A (record 0), B (record 1) and BLEND
    (alpha_end 0.5 between records 0 and 1): z after one step vs the reference of RW1 / RW2 with KZ4 (K_nlev = 0), KZ5
    (layer clip(searchsorted(z_w, z, right) - 1, 0, nlev - 1), K'_l, K(z) = K_l + (z - z_w[l]) K'_l) and KZ6 (blend before
    KZ5); one fold reading per case."""
    assert B.entry_is_exact("kz_interpolation")
    _need()
    m = B.mesh()
    rng = np.random.default_rng(6213)
    worst = 0
    for name in NAMES:
        st = _st_file(name, nmax=1)
        c = bi.biology_constants(st, DT)
        recs = [bi.build_kz_record(B.KZ_DIR / f"kz_{name}.nc", B.KZ_VARIABLE, r, m, c, st) for r in (0, 1)]
        assert (recs[0].kz_nsub == 1).all()
        ka, kb = (np.asarray(B.expected_clean(name, r), np.float32) for r in (0, 1))
        for cname in ("deep", "shelf", "partial"):
            j, i = B.columns()[cname]
            prof_modes = {"A": (0, 0.0), "B": (1, 1.0), "BLEND": (2, 0.5)}
            for label, (mode, alpha) in prof_modes.items():
                prof = B.Profile(j, i, ka, kb, mode, alpha)
                H = prof.H
                z = np.concatenate([rng.uniform(0.0, H, 10000 - prof.nlev - 1), prof.zw[:-1], [H]])
                n = len(z)
                lv = B.Larvae.in_column(j, i, z, B.make_bsoa(n, stage=1))
                field = B.empty_temp_field()
                B.set_column_temp(field, j, i, np.full(field.shape[0], 15.0))
                run = B.Run(st, DT, lv, tracer=bi.RecordTracer(0, field), kz=(recs[0], recs[1]))
                run.step(11, ia=0, ib=1, alpha=alpha, mode=mode)
                ok, res = B.matches_any_variant(
                    lv.z, lambda v: B.walk_step(z, lv.pid, st.seed, 11, H, DT, 1, v, profile=prof))
                worst = max(worst, min(res.values()))
                assert ok, f"{name} {cname} mode {label}: mismatches by fold reading {res}"
    record_property("worst_mismatches", worst)


# ------------------------------------------------------------------ the Kz file at resume (D-298 Q3; AC12 (v) "Kz file", BS12)
FORCING_VARS = {"U": "vozocrtx", "V": "vomecrty", "W": "vovecrtz"}     # the fieldset of the resume tests (no T)
KZ_SCRATCH = 1.0e-4                                                    # test input: the scratch files' uniform Kz, m2/s
KZ_CHANGED = 2.0e-4                                                    # test input: the one changed stored value, m2/s


def _fieldset(files: dict):
    """p2lib.make_fieldset's construction over `files` {kind: path}, keeping each field's encoding["source"] (AC12 (i); fillna
    drops it), so the checkpoint lists the files."""
    import xarray as xr

    def load(kind):
        da = xr.open_dataset(files[kind], decode_cf=True, mask_and_scale=True)[FORCING_VARS[kind]]
        filled = da.fillna(0.0)
        filled.encoding["source"] = da.encoding["source"]
        return filled

    coords = xr.open_dataset(p2lib.PERU_MESH)[["glamf", "gphif"]]
    ds = parcels.convert.nemo_to_sgrid(fields={k: load(k) for k in FORCING_VARS}, coords=coords)
    return parcels.FieldSet.from_sgrid_conventions(ds)


def _entry(path) -> dict:
    real = os.path.realpath(path)
    h = hashlib.sha256()
    with open(real, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return {"path": real, "size": os.path.getsize(real), "sha256": h.hexdigest()}


def _write_scratch_kz(path: Path) -> None:
    """A scratch Kz file (KZ2): votkeavt float32 (time_counter, depthw, y, x), uniform KZ_SCRATCH, the mesh's (K, ny, nx),
    and the time values and attributes of the fieldset's U file."""
    import netCDF4
    K, ny, nx = B.mesh().e3t.shape
    with netCDF4.Dataset(str(p2lib.W10["U"])) as s:
        t = s["time_counter"]
        t.set_auto_maskandscale(False)
        times = np.asarray(t[:])
        attrs = {a: t.getncattr(a) for a in t.ncattrs() if a != "_FillValue"}
    path.parent.mkdir(parents=True, exist_ok=True)
    with netCDF4.Dataset(str(path), "w", format="NETCDF4") as d:
        for name, size in (("time_counter", len(times)), ("depthw", K), ("y", ny), ("x", nx)):
            d.createDimension(name, size)
        tv = d.createVariable("time_counter", times.dtype, ("time_counter",))
        tv.setncatts(attrs)
        tv[:] = times
        v = d.createVariable(B.KZ_VARIABLE, "f4", ("time_counter", "depthw", "y", "x"), fill_value=np.float32(1.0e20),
                             zlib=True, complevel=1)
        block = np.full((K, ny, nx), KZ_SCRATCH, np.float32)
        for r in range(len(times)):
            v[r] = block


def _check_scratch_kz(path: Path, fieldset) -> None:
    """The scratch file's construction, checked before any fork call: dimensions, dtype and a time axis equal to the
    fieldset's (decoded)."""
    import xarray as xr
    with xr.open_dataset(path) as ds:
        v = ds[B.KZ_VARIABLE]
        assert v.dims == ("time_counter", "depthw", "y", "x") and v.encoding["dtype"] == np.float32
        want = fieldset.U.data["time"].values
        assert v.shape == (len(want), *B.mesh().e3t.shape), v.shape
        assert np.array_equal(ds["time_counter"].values, want), (ds["time_counter"].values, want)


def _point(link: Path, target: Path) -> None:
    if link.is_symlink():
        link.unlink()
    link.symlink_to(target)


def _checkpointed(d: Path, name: str, fieldset, biology) -> tuple[Path, list]:
    """One step of 3 particles (biology: the [biology] table or None), then a checkpoint: (its path, meta["forcing"])."""
    cfg = B.write_run_config(d / f"{name}.toml", biology=biology)
    pset = B.bio_pset(3, fieldset=fieldset)
    B.run_kelp(pset, cfg, steps=1)
    ck = Path(kio.write_checkpoint(pset, d / f"{name}.npz"))
    with np.load(ck, allow_pickle=False) as z:
        return ck, json.loads(str(z["meta"])).get("forcing", [])


def _resume(fieldset, ck: Path):
    with p2lib.kelp_env():
        return kio.resume_from_checkpoint(fieldset, parcels.Particle, ck)


@pytest.fixture(scope="module")
def kz_linked(tmp_path_factory):
    """A scratch Kz file, a link to it, the fieldset (U, V, W) and the forcing list of a run without [biology]. No file-mode
    run here, so a failure of that run is a test failure, not a fixture error."""
    p2lib.need(p2lib.PERU_MESH, *p2lib.W10.values(), what="derived mesh / W10 forcing")
    d = tmp_path_factory.mktemp("g64_identity")
    fs = _fieldset({k: p2lib.W10[k] for k in FORCING_VARS})
    first = d / "a" / "kz_a.nc"
    _write_scratch_kz(first)
    _check_scratch_kz(first, fs)
    link = d / "kz_link.nc"
    _point(link, first)
    _, forcing_off = _checkpointed(d, "off", fs, None)
    return {"dir": d, "first": first, "link": link, "fieldset": fs, "forcing_off": forcing_off}


def _checkpoint_file_mode(kz_linked, name: str) -> tuple[Path, list]:
    """The link pointed at the first scratch file, then a checkpointed run with kz_source = "file" through the link."""
    _point(kz_linked["link"], kz_linked["first"])
    table = B.bio_table(kz_source="file", kz_constant_m2_per_s=None, kz_file=str(kz_linked["link"]),
                        kz_variable=B.KZ_VARIABLE)
    return _checkpointed(kz_linked["dir"], name, kz_linked["fieldset"], table)


def test_ac12v_kz_file_is_the_last_forcing_entry_after_temperature_file(kz_linked):
    """AC12 (v) "Kz file": the last entry of the meta's `forcing` has the realpath, size and sha256 of the Kz file behind the
    link, the one before it is temperature_file's, and the entries before those equal the run without [biology]."""
    _, forcing = _checkpoint_file_mode(kz_linked, "file_listed")
    assert kz_linked["forcing_off"], "precondition: the fieldset's files are listed without biology"
    want = kz_linked["forcing_off"] + [_entry(B.w10_temperature_file()), _entry(kz_linked["first"])]
    assert forcing == want, (forcing, want)


def test_ac12v_resume_with_one_kz_value_changed_is_refused_naming_the_file_and_sha256(kz_linked):
    """AC12 (v) / BS12: the link pointed at a second copy with one stored Kz value changed (equal shape and time axis) -> the
    resume raises ValueError naming that file and "sha256"."""
    import netCDF4
    ck, _ = _checkpoint_file_mode(kz_linked, "file_changed")
    changed = kz_linked["dir"] / "b" / "kz_b_changed.nc"
    changed.parent.mkdir(exist_ok=True)
    shutil.copyfile(kz_linked["first"], changed)
    j, i = (int(x) for x in np.argwhere(np.asarray(B.mesh().nlev) > 0)[0])
    with netCDF4.Dataset(str(changed), "a") as d:
        v = d[B.KZ_VARIABLE]
        v.set_auto_maskandscale(False)
        v[0, 0, j, i] = np.float32(KZ_CHANGED)
        assert v[0, 0, j, i] == np.float32(KZ_CHANGED) != np.float32(KZ_SCRATCH), "the scratch copy was not changed"
    _check_scratch_kz(changed, kz_linked["fieldset"])
    assert _entry(changed)["sha256"] != _entry(kz_linked["first"])["sha256"]
    _point(kz_linked["link"], changed)
    with pytest.raises(ValueError) as ei:
        _resume(kz_linked["fieldset"], ck)
    msg = str(ei.value)
    assert changed.name in msg or kz_linked["link"].name in msg, f"the file is not named: {msg}"
    assert "sha256" in msg.lower(), f"the item (sha256) is not named: {msg}"


def test_ac12v_resume_with_an_unchanged_kz_copy_under_another_path_resumes(kz_linked):
    """AC12 (v) "Kz file": the link pointed at an unchanged copy under another path -> it resumes (the realpath is not
    compared)."""
    ck, _ = _checkpoint_file_mode(kz_linked, "file_copy")
    other = kz_linked["dir"] / "c" / "kz_c.nc"
    other.parent.mkdir(exist_ok=True)
    shutil.copyfile(kz_linked["first"], other)
    _point(kz_linked["link"], other)
    assert os.path.realpath(kz_linked["link"]) != os.path.realpath(kz_linked["first"])
    pset = _resume(kz_linked["fieldset"], ck)
    assert kio.kelp_run_clock(pset).step_next == 1


def test_ac12v_constant_kz_lists_no_kz_file_and_the_other_entries_are_equal(kz_linked):
    """AC12 (v) "Kz file": the same run with kz_source = "constant" has no entry for a Kz file; its list is the run without
    [biology] plus temperature_file, i.e. the file-mode list without its last entry."""
    _, forcing = _checkpointed(kz_linked["dir"], "constant", kz_linked["fieldset"],
                               B.bio_table(kz_source="constant", kz_constant_m2_per_s=0.0))
    assert kz_linked["forcing_off"], "precondition: the fieldset's files are listed without biology"
    assert os.path.realpath(kz_linked["first"]) not in [e["path"] for e in forcing], forcing
    want = kz_linked["forcing_off"] + [_entry(B.w10_temperature_file())]
    assert forcing == want, (forcing, want)
