"""P5 G5.3 writer_error_and_mode (tolerances.yaml P5.G5.3 writer_error_and_mode; MERGE_SPEC v1.72 AO2, AO6, v1.25 C6 as extended by AO2). Boolean: every case holds.

(1) AO6: pyarrow's ParquetWriter.write_table is patched (_asynclib.writer_patch) to raise at its third write (t = 28,800 s of the case (i) run: W10, 1 day, the
    p0 10k set, outputdt 14,400 s, PARCELS_KELP_OUTPUT_MODE = async): execute raises on the main thread, the exception is chained (the injected error is in the
    __cause__ / __context__ chain, reached by `raise ... from`), its message names "t=28800", and the file is closed (it opens as Parquet). The same at the last
    write (t = 86,400 s): a failed final write is not lost (AO6's reason: no silent loss of output; the file is closed after its last write completes, before
    execute returns, AO4).
(2) AO2: resolve_output_mode: unset -> "async" on cuda and "sync" on cpu; "async" / "sync" -> that value; "" or any other value (case-sensitive) -> ValueError naming
    PARCELS_KELP_OUTPUT_MODE and the value; the same read once at the first execute of a KELP-path set (K3 (1)); the C6 INFO line ends with
    `device=<value> output_mode=<value>`; the mode is never an output-file key (AO1).
"""
import os

import pytest

import _asynclib as A
import _gpulib as G
import _streamlib as S
import parcels.gpu.stream.interfaces as si

T = S.tol("P5", "G5.3", "writer_error_and_mode")
VAR = si.OUTPUT_MODE_ENV
BAD = ["", "Async", "ASYNC", "SYNC", "off", "1", " async", "async ", "true"]


def test_the_tolerance_entry_is_boolean():
    assert T["metric"].startswith("boolean") and VAR in T["quantity"]


# ------------------------------------------------------------------------------------------------------------- AO6
@pytest.mark.parametrize("raise_at,t", [(3, 28800), (7, 86400)], ids=["third-write", "last-write"])
def test_ao6_a_writer_error_reaches_the_main_thread_chained_and_names_the_output_time(raise_at, t):
    r = A.run_writer_error(raise_at)
    assert r["device"] == "cuda"
    assert r["raised"], "execute returned normally although the writer raised"
    assert f"t={t}" in r["message"], f"the message does not name t={t}: {r['message']!r}"
    assert r["injected_in_chain"], f"the injected writer error is not in the exception chain (raise ... from): {r['chain']}"
    assert r["cause_is_set"], "the exception was not raised with `from` (its __cause__ is None)"
    assert len(r["calls"]) >= raise_at


@pytest.mark.parametrize("raise_at", [3, 7])
def test_ao6_the_file_is_closed_after_a_writer_error(raise_at):
    r = A.run_writer_error(raise_at)
    assert r["raised"]
    assert r["file_readable"], f"the output file does not open as Parquet after the error: {r.get('file_error')}"
    assert r["file_groups"] >= raise_at - 1, f"{r['file_groups']} row groups for an error at write {raise_at}"


# ------------------------------------------------------------------------------------------------------------- AO2
@pytest.mark.parametrize("device,want", [("cuda", "async"), ("cpu", "sync")])
def test_ao2_unset_is_async_on_cuda_and_sync_on_cpu(device, want):
    assert si.resolve_output_mode({}, device) == want


@pytest.mark.parametrize("device", ["cuda", "cpu"])
@pytest.mark.parametrize("value", ["async", "sync"])
def test_ao2_an_explicit_mode_is_taken_on_either_device(device, value):
    assert si.resolve_output_mode({VAR: value}, device) == value


@pytest.mark.parametrize("value", BAD, ids=[repr(v) for v in BAD])
def test_ao2_any_other_value_raises_value_error_naming_the_variable_and_the_value(value):
    with pytest.raises(ValueError) as ei:
        si.resolve_output_mode({VAR: value}, "cuda")
    assert VAR in str(ei.value), str(ei.value)
    if value.strip():
        assert value in str(ei.value), f"the message does not name the value {value!r}: {ei.value}"


def test_ao2_the_default_environment_is_os_environ():
    with G.env_vars(**{VAR: "sync"}):
        assert si.resolve_output_mode(None, "cuda") == "sync"
    with G.env_vars(**{VAR: None}):
        assert si.resolve_output_mode(None, "cuda") == "async" and si.resolve_output_mode(None, "cpu") == "sync"
    with G.env_vars(**{VAR: "bogus"}):
        with pytest.raises(ValueError):
            si.resolve_output_mode(None, "cpu")


@pytest.mark.parametrize("value", ["bogus", ""], ids=["bogus", "empty"])
def test_ao2_an_invalid_value_stops_the_first_execute_naming_the_variable_and_the_value(value):
    r = A.run_c6("cuda", value)
    assert r["raised"], "execute accepted the invalid value"
    assert r["type"] == "ValueError", (r["type"], r["message"])
    assert VAR in r["message"] and (value == "" or value in r["message"]), r["message"]


@pytest.mark.parametrize("device,value,want", [("cuda", None, "async"), ("cuda", "sync", "sync"), ("cuda", "async", "async"), ("cpu", None, "sync")],
                         ids=["cuda-unset", "cuda-sync", "cuda-async", "cpu-unset"])
def test_ao2_the_c6_info_line_ends_with_device_and_output_mode(device, value, want):
    r = A.run_c6(device, value)
    assert not r["raised"], (r.get("type"), r.get("message"))
    assert len(r["c6"]) == 1, r["c6"]
    assert r["c6"][0].endswith(f"device={device} output_mode={want}"), r["c6"][0]


def test_ao2_the_output_mode_is_not_a_key_of_the_output_file():
    r = A.run("i", "async")
    import pyarrow.parquet as pq
    md = pq.ParquetFile(r["path"]).schema_arrow.metadata or {}
    bad = [k for k in md if b"output_mode" in k.lower() or b"output_mode" in md[k].lower()]
    assert not bad, bad
    assert r["stats"]["mode"] == "async"
