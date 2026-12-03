"""P5a G3.3b forcing_identity (tolerances.yaml P5a.G3.3b; MERGE_SPEC v1.77 AC12, v1.34 CK9 / CK11 extensions; OPEN-96 (a); D-163,
D-165). CPU, boolean.

A CPU checkpoint holds the meta key `forcing`: a list of {path (realpath), size (int, B), sha256 (hex of the whole file)} of the
forcing files the run reads, in the run's order. `resume_from_checkpoint` compares, after the mesh and file-time checks, per
forcing file in order, size and whole-file sha256 ONLY (the realpath is recorded for information and never compared):
  * a scratch copy of a forcing file changed in one byte -> ValueError naming the file and the item (sha256);
  * a copy with another size -> ValueError naming the file and the item (size);
  * an unchanged copy under another path resumes (D-163);
  * a checkpoint without the key resumes with the WARNING "no forcing identity in checkpoint";
  * (D-165, order of the forcing checks: (i) no key -> the WARNING above; (ii) lists of different length -> ValueError naming
    `forcing` with both lengths in the message, the per-file comparison does not run; (iii) the per-file comparison in order).

Every case is a scratch copy of the checkpoint of _rl.ck_pset() (member `meta` edited through _rl.rewrite_npz) and/or a resuming
fieldset built over scratch copies of the W10 forcing files (hard links for unchanged copies; real copies for changed ones; the
golden and derived data are never written). No test passes on a build whose checkpoints lack the `forcing` key: each starts
from the assertion that the key is there.
"""
import functools
import gc
import json
import logging
import re
import tempfile
import warnings
from pathlib import Path

import numpy as np
import pytest

import _forcing as F
import _rl
import p2lib
import parcels.kelp.io.interfaces as kio

WARNING_TEXT = "no forcing identity in checkpoint"


# ------------------------------------------------------------------------------------------------- fixtures and helpers
@pytest.fixture(scope="module")
def w10_fieldset():
    """The W10 fieldset of _forcing.fieldset_from_files: it keeps each file's path as encoding["source"] (AC12 (i); OPEN-106 (b),
    D-185), unlike p2lib.shared_fieldset(), whose fillna drops it."""
    p2lib.need(*p2lib.W10.values(), what="derived W10 forcing")
    return F.fieldset_from_files(p2lib.W10)


@pytest.fixture(scope="module")
def ck_path(tmp_path_factory, w10_fieldset):
    """The checkpoint of a set built and run as _rl.ck_pset() builds and runs it (ck_fresh_set, capacity 30, ck_kernels, 360
    steps), on the module's W10 fieldset."""
    pset = _rl.ck_fresh_set(w10_fieldset)
    with tempfile.TemporaryDirectory() as tmp, _rl.run_env(tmp, 30):
        _rl.run_steps(pset, _rl.ck_kernels(), 360)
    return Path(kio.write_checkpoint(pset, tmp_path_factory.mktemp("g33b") / "ck.npz"))


@functools.cache
def original_shas():
    p2lib.need(*p2lib.W10.values(), what="derived W10 forcing")
    return {k: F.sha256_file(p2lib.W10[k]) for k in F.KINDS}


def saved_forcing(path) -> list:
    meta = json.loads(str(_rl.npz_members(path)["meta"]))
    assert "forcing" in meta, f"the checkpoint meta has no key forcing (keys: {sorted(meta)}) (CK9, AC12)"
    return meta["forcing"]


def kind_of(entry) -> str:
    inv = {v: k for k, v in original_shas().items()}
    return inv.get(entry["sha256"], "?")


def resume(fieldset, path):
    with p2lib.kelp_env():
        return kio.resume_from_checkpoint(fieldset, _rl.CK_CLASS, path)


class _Records(logging.Handler):
    def __init__(self):
        super().__init__(level=logging.DEBUG)
        self.records = []

    def emit(self, record):
        self.records.append(record)


def resume_logged(fieldset, path):
    """(resumed set, [(levelname, message)] of the logging records, [str(warning)] of warnings.warn) of one resume."""
    h, root = _Records(), logging.getLogger()
    old = root.level
    root.addHandler(h)
    root.setLevel(logging.DEBUG)
    try:
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            r = resume(fieldset, path)
    finally:
        root.removeHandler(h)
        root.setLevel(old)
    return r, [(x.levelname, x.getMessage()) for x in h.records], [str(x.message) for x in w]


def edited(ck_path, tmp_path, name, edit):
    out = tmp_path / f"{name}.npz"
    _rl.rewrite_npz(ck_path, out, meta_edit=edit)
    return out


def whole_number(n):
    return re.compile(rf"(?<![0-9]){n}(?![0-9])")


# ------------------------------------------------------------------------------------------------- the recorded key
def test_the_checkpoint_records_the_identity_of_every_forcing_file_in_the_runs_order(ck_path):
    fl = saved_forcing(ck_path)
    assert isinstance(fl, list) and len(fl) >= 2, fl
    shas = original_shas()
    for e in fl:
        assert sorted(e) == ["path", "sha256", "size"], f"entry keys {sorted(e)}"
        assert isinstance(e["size"], int) and not isinstance(e["size"], bool)
        assert re.fullmatch(r"[0-9a-f]{64}", e["sha256"]), e["sha256"]
        assert Path(e["path"]).is_absolute() and e["path"] == str(Path(e["path"]).resolve()), e["path"]
        assert Path(e["path"]).stat().st_size == e["size"]
        assert e["sha256"] in shas.values(), f"{e['path']}: not one of the W10 forcing files"
    assert [kind_of(e) for e in fl[:2]] == ["U", "V"], "the run reads U then V first"
    assert len({e["sha256"] for e in fl}) == len(fl), "one entry per file"
    for e in fl:
        k = kind_of(e)
        assert e["path"] == str(Path(p2lib.W10[k]).resolve()) and e["size"] == Path(p2lib.W10[k]).stat().st_size


# ------------------------------------------------------------------------------------------------- compared items
def test_an_unchanged_copy_under_another_path_resumes(ck_path, tmp_path):
    fl = saved_forcing(ck_path)
    d = tmp_path / "copies"
    files = {k: F.link_or_copy(p2lib.W10[k], d / p2lib.W10[k].name) for k in ("U", "V")}
    files["W"] = p2lib.W10["W"]
    assert all(str(Path(files[k]).resolve()) != str(Path(p2lib.W10[k]).resolve()) for k in ("U", "V")), \
        "the copies must have other realpaths"
    assert fl[0]["path"] != str(Path(files["U"]).resolve())
    r = resume(F.fieldset_from_files(files), ck_path)
    assert kio.kelp_run_clock(r) == kio.kelp_run_clock(_rl.ck_pset())
    del r
    gc.collect()


@pytest.mark.parametrize("kind", F.KINDS)
def test_a_copy_changed_in_one_byte_is_refused_naming_the_file_and_sha256(ck_path, tmp_path, kind):
    fl = saved_forcing(ck_path)
    if kind not in {kind_of(e) for e in fl}:
        pytest.skip(f"{kind} is not a forcing file of this run (not in the recorded list)")
    bad = F.changed_copy(p2lib.W10[kind], tmp_path / "bad" / p2lib.W10[kind].name, "flip")
    assert bad.stat().st_size == p2lib.W10[kind].stat().st_size
    files = {k: p2lib.W10[k] for k in F.KINDS}
    files[kind] = bad
    with pytest.raises(ValueError) as e:
        resume(F.fieldset_from_files(files), ck_path)
    msg = str(e.value)
    assert bad.name in msg, f"the file is not named: {msg}"
    assert "sha256" in msg.lower(), f"the item (sha256) is not named: {msg}"
    gc.collect()


def test_a_copy_of_another_size_is_refused_naming_the_file_and_size(ck_path, tmp_path):
    saved_forcing(ck_path)
    bad = F.changed_copy(p2lib.W10["U"], tmp_path / "bad" / p2lib.W10["U"].name, "append")
    assert bad.stat().st_size == p2lib.W10["U"].stat().st_size + 1
    files = {k: p2lib.W10[k] for k in F.KINDS}
    files["U"] = bad
    with pytest.raises(ValueError) as e:
        resume(F.fieldset_from_files(files), ck_path)
    msg = str(e.value)
    assert bad.name in msg, f"the file is not named: {msg}"
    assert "size" in msg.lower(), f"the item (size) is not named: {msg}"
    gc.collect()


def test_the_recorded_path_is_not_compared(ck_path, tmp_path, w10_fieldset):
    fl = saved_forcing(ck_path)

    def other_paths(meta):
        meta["forcing"] = [dict(e, path=f"/nonexistent/other/{i}/{Path(e['path']).name}") for i, e in enumerate(fl)]
        return meta

    bad_path = edited(ck_path, tmp_path, "other_paths", other_paths)
    r = resume(w10_fieldset, bad_path)
    assert kio.kelp_run_clock(r) == kio.kelp_run_clock(_rl.ck_pset())


def test_the_files_are_compared_in_order(ck_path, tmp_path, w10_fieldset):
    fl = saved_forcing(ck_path)

    def swap(meta):
        meta["forcing"][0], meta["forcing"][1] = fl[1], fl[0]
        return meta

    with pytest.raises(ValueError) as e:
        resume(w10_fieldset, edited(ck_path, tmp_path, "swapped", swap))
    assert "sha256" in str(e.value).lower(), str(e.value)


# ------------------------------------------------------------------------------------------------- the old-checkpoint case
def test_a_checkpoint_without_the_key_resumes_with_the_warning(ck_path, tmp_path, w10_fieldset):
    saved_forcing(ck_path)                                 # the unedited checkpoint has the key

    def drop(meta):
        meta.pop("forcing")
        return meta

    old = edited(ck_path, tmp_path, "no_key", drop)
    assert "forcing" not in json.loads(str(_rl.npz_members(old)["meta"]))
    r, records, warned = resume_logged(w10_fieldset, old)
    assert kio.kelp_run_clock(r) == kio.kelp_run_clock(_rl.ck_pset())
    hits = [lv for lv, m in records if WARNING_TEXT in m] + ["warnings.warn" for m in warned if WARNING_TEXT in m]
    assert hits, f'no WARNING "{WARNING_TEXT}" (log records: {[m for _, m in records][:8]}, warnings: {warned[:3]})'
    assert all(h in ("WARNING", "warnings.warn") for h in hits), f"the message is not at WARNING level: {hits}"


# ------------------------------------------------------------------------------------------------- D-165: lists of other length
def test_a_saved_list_with_one_entry_more_raises_naming_forcing_with_both_lengths(ck_path, tmp_path, w10_fieldset):
    fl = saved_forcing(ck_path)
    n = len(fl)

    def longer(meta):
        meta["forcing"] = fl + [dict(fl[-1])]
        return meta

    with pytest.raises(ValueError) as e:
        resume(w10_fieldset, edited(ck_path, tmp_path, "longer", longer))
    msg = str(e.value)
    assert "forcing" in msg, f"the item `forcing` is not named: {msg}"
    assert whole_number(n + 1).search(msg) and whole_number(n).search(msg), \
        f"both lengths (saved {n + 1}, resuming {n}) must be in the message: {msg}"


def test_a_saved_list_with_one_entry_fewer_raises_naming_forcing_with_both_lengths_before_any_per_file_check(ck_path, tmp_path, w10_fieldset):
    fl = saved_forcing(ck_path)
    n = len(fl)

    def shorter(meta):
        first = dict(fl[0], sha256="0" * 64)               # a per-file comparison that ran first would name sha256 here
        meta["forcing"] = [first] + fl[1:n - 1]
        return meta

    with pytest.raises(ValueError) as e:
        resume(w10_fieldset, edited(ck_path, tmp_path, "shorter", shorter))
    msg = str(e.value)
    assert "forcing" in msg, f"the item `forcing` is not named: {msg}"
    assert whole_number(n - 1).search(msg) and whole_number(n).search(msg), \
        f"both lengths (saved {n - 1}, resuming {n}) must be in the message: {msg}"
    assert "sha256" not in msg.lower(), f"the per-file comparison ran before the length check: {msg}"


def test_the_length_check_does_not_fire_for_a_list_of_the_resuming_length(ck_path, tmp_path, w10_fieldset):
    fl = saved_forcing(ck_path)
    same = edited(ck_path, tmp_path, "same_length", lambda meta: dict(meta, forcing=[dict(e) for e in fl]))
    r = resume(w10_fieldset, same)
    assert kio.kelp_run_clock(r) == kio.kelp_run_clock(_rl.ck_pset())


# ------------------------------------------------------------------------------------------------- AC12 (iv): write-time WARNING
def test_a_checkpoint_written_from_a_fieldset_without_source_files_logs_a_warning_naming_each_field(tmp_path):
    """_rl.ck_pset() runs on p2lib.shared_fieldset(), whose fillna drops every encoding["source"] (AC12 (iv), D-183): U, V, W
    have no source file. write_checkpoint logs one WARNING per such field on the `parcels` logger, and writes no key."""
    import parcels._logger as plog

    pset = _rl.ck_pset()
    h = _Records()
    plog.logger.addHandler(h)
    old = plog.logger.level
    plog.logger.setLevel(logging.DEBUG)
    try:
        path = Path(kio.write_checkpoint(pset, tmp_path / "nosrc.npz"))
    finally:
        plog.logger.removeHandler(h)
        plog.logger.setLevel(old)
    warned = [r.getMessage() for r in h.records if r.levelname == "WARNING"]
    for name in ("U", "V", "W"):
        hits = [m for m in warned if f"no forcing identity for field {name}" in m]
        assert len(hits) == 1, f"field {name}: expected one WARNING, got {hits} (all WARNINGs: {warned})"
    meta = json.loads(str(_rl.npz_members(path)["meta"]))
    assert "forcing" not in meta, f"no field has a source: the key is omitted (AC12 (iii)), got {meta.get('forcing')}"
