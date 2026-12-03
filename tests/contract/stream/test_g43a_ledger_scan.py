"""P5a G4.3a ledger_scan (tolerances.yaml P5a.G4.3a ledger_scan; MERGE_SPEC v1.77 AC7 (1), P4-AUDIT I5-2). Exact: count of findings 0.

Static scan (ast) of every module of src/parcels/gpu/**: references to the allocation functions `device_array`, `device_array_like`, `to_device`,
`pinned_array`, `mapped_array` (any base) and `cuda.pinned` / `cuda.mapped` occur only inside parcels.gpu.cuda._ledger (`device_alloc`) and in the allow-listed
callers' pinned host buffers (the allow-list is _streamlib.PINNED_ALLOW: the reader's two page-locked staging buffers of RT4, parcels.gpu.device._device,
`pinned_array` only). A planted scratch module (a copy under a scratch directory; src is never edited) is reported; the scanner itself is exercised on plantings.
The ledger's own call is a non-vacuity check: the scan must see `device_array` in parcels.gpu.cuda._ledger.
"""
import hashlib

import parcels.gpu.cuda.interfaces as ci
import _streamlib as S


def test_the_tolerance_entry_is_exact_and_counts_findings():
    e = S.tol("P5a", "G4.3a", "ledger_scan")
    assert not S.exact_entry_problems(e), S.exact_entry_problems(e)


def test_ac7_1_no_allocation_call_outside_the_ledger_and_the_allow_listed_pinned_buffers(record_property):
    files = S.gpu_source_files()
    assert len(files) > 10, f"the scan found only {len(files)} modules of src/parcels/gpu"
    assert S.LEDGER_MODULE in files, "parcels.gpu.cuda._ledger is missing (AS4: the one allocation function device_alloc)"
    ledger_sites = S.alloc_sites(files[S.LEDGER_MODULE].read_text())
    assert any(n == "device_array" for _, n in ledger_sites), f"the ledger's own cuda.device_array call is not seen by the scan: {ledger_sites}"
    findings = S.ledger_findings(files)
    record_property("n_modules_scanned", len(files))
    record_property("n_findings", len(findings))
    assert not findings, findings[:10]
    assert ci.device_alloc is not None, "the ledger's allocation function is a contract name"


def test_the_allow_list_is_the_pinned_staging_of_the_reader_only():
    assert S.PINNED_ALLOW == {"parcels.gpu.device._device": {"pinned_array"}}


PLANTS = {
    "device_array": "from numba import cuda\n\ndef f():\n    return cuda.device_array(10)\n",
    "to_device": "from numba import cuda\nimport numpy as np\n\ndef f():\n    return cuda.to_device(np.zeros(3))\n",
    "device_array_like": "from numba import cuda\n\ndef f(a):\n    return cuda.device_array_like(a)\n",
    "mapped_array": "from numba import cuda\n\ndef f():\n    return cuda.mapped_array(4)\n",
    "pinned_array": "from numba import cuda\n\ndef f():\n    return cuda.pinned_array(4)\n",
    "cuda.pinned": "from numba import cuda\n\ndef f(a):\n    with cuda.pinned(a):\n        pass\n",
    "cuda.mapped": "from numba import cuda\n\ndef f(a):\n    with cuda.mapped(a):\n        pass\n",
    "alias import": "from numba.cuda import device_array as da\n\ndef f():\n    return da(4)\n",
    "self.cuda attribute": "class C:\n    def f(self):\n        return self.cuda.device_array(4)\n",
}
CLEAN = ("from numba import cuda\n\nclass P:\n    pinned = True\n\n\ndef f(p):\n    '''cuda.device_array is only named in this docstring'''\n"
         "    return p.pinned, cuda.current_context()\n")


def test_the_scanner_reports_each_scratch_planting_and_passes_a_clean_module(tmp_path):
    assert S.alloc_sites(CLEAN) == [], S.alloc_sites(CLEAN)
    missed = []
    for name, src in PLANTS.items():
        p = tmp_path / f"plant_{hashlib.sha1(name.encode()).hexdigest()[:8]}.py"
        p.write_text(src)
        found = S.ledger_findings({"parcels.gpu.scratch_plant": p})
        if not found or "parcels.gpu.scratch_plant" not in found[0]:
            missed.append(name)
    assert not missed, f"plantings not reported: {missed}"


def test_a_pinned_array_in_the_allow_listed_module_passes_and_a_device_array_there_or_a_pinned_array_elsewhere_is_reported(tmp_path):
    p = tmp_path / "m.py"
    p.write_text(PLANTS["pinned_array"])
    assert not S.ledger_findings({"parcels.gpu.device._device": p}), "the reader's pinned staging buffers are allow-listed"
    assert S.ledger_findings({"parcels.gpu.stream._stream": p}), "a pinned_array in another module is not allow-listed"
    p.write_text(PLANTS["device_array"])
    assert S.ledger_findings({"parcels.gpu.device._device": p}), "the allow-list covers pinned_array only, not device_array"
    assert not S.ledger_findings({S.LEDGER_MODULE: p}), "the ledger module is where allocations belong"


def test_a_scratch_module_added_to_the_real_tree_listing_is_found_by_the_tree_scan(tmp_path):
    files = dict(S.gpu_source_files())
    before = S.ledger_findings(files)
    p = tmp_path / "planted.py"
    p.write_text(PLANTS["device_array"])
    files["parcels.gpu.cuda._planted"] = p
    found = S.ledger_findings(files)
    assert any("parcels.gpu.cuda._planted" in f for f in found), found
    assert len(found) == len(before) + 1, (before, found)
