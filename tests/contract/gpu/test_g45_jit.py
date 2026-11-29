"""G4.5 JIT (tolerances.yaml P4.G4.5 jit_reported; MERGE_SPEC v1.55 SU1-SU3, TM2). Boolean: cache files exist after the cold run; warm total JIT < cold total JIT; both reported.

Two fresh processes (scripts/gpu_g45_jit_child.py, through orchestra/bin/run): W10, 10 particles, 1 step on the GPU build. Cold = an empty NUMBA_CACHE_DIR; warm = the
same directory, a new process after the cold run (SU1: never one process timed twice). The JIT time per kernel signature is kelp_launch_stats(pset).jit_s
(perf_counter around the first launch of the signature). Every test calls require_build() first (class "stub" on a build-less tree); the children start only after it.
"""
import _g44lib as X
import _g45lib as S
import _gpulib as G

T = G.tol("jit_reported", "G4.5")


def _runs():
    X.require_build()
    r = S.jit_pair()
    return r


def _json(r, which):
    run = r[which]
    assert run["rc"] == 0 and run["json"] is not None, f"{which} child failed:\n{run['tail']}"
    return run["json"]


def test_the_tolerance_entry_is_a_boolean_gate_with_reported_times():
    X.require_build()
    assert T["abs"] is None and T["rel"] is None and T["metric"].startswith("boolean")


def test_su1_the_cold_run_starts_from_an_empty_directory_and_creates_cache_files():
    r = _runs()
    cold = _json(r, "cold")
    assert r["files_before"] == 0, "the cold run must start from an empty NUMBA_CACHE_DIR"
    assert r["files_after_cold"] > 0, "the cold run created no cache file (SU2: cache=True)"
    assert cold["device"] == "cuda" and cold["n_launches"] >= 1


def test_su1_the_warm_runs_total_jit_time_is_below_the_cold_runs_and_both_are_reported(record_property):
    r = _runs()
    cold, warm = _json(r, "cold"), _json(r, "warm")
    c, w = S.total_jit(cold), S.total_jit(warm)
    record_property("jit_total_cold_s", c)
    record_property("jit_total_warm_s", w)
    record_property("jit_per_signature_cold_s", cold["jit_s"])
    record_property("jit_per_signature_warm_s", warm["jit_s"])
    assert cold["jit_s"] and warm["jit_s"], "JIT times per kernel signature must be reported by both runs"
    assert S.finite_nonneg(cold["jit_s"].values()) and S.finite_nonneg(warm["jit_s"].values())
    assert w < c, f"warm JIT {w:.3f} s is not below cold {c:.3f} s"


def test_su2_the_warm_run_creates_no_new_cache_file_and_compiles_the_same_signatures():
    r = _runs()
    cold, warm = _json(r, "cold"), _json(r, "warm")
    assert r["files_after_warm"] == r["files_after_cold"], f"the warm run added cache files: {r['files_after_cold']} -> {r['files_after_warm']}"
    assert set(cold["jit_s"]) == set(warm["jit_s"]), "the warm run launched other kernel signatures than the cold run"


def test_su3_the_signature_keys_name_the_kernel_and_the_step_kernel_is_among_them():
    r = _runs()
    cold = _json(r, "cold")
    keys = list(cold["jit_s"])
    assert all(":" in k for k in keys), keys
    assert any(k.startswith(S.STEP_KERNEL + ":") for k in keys), f"no JIT entry for {S.STEP_KERNEL}: {keys}"
    assert any(k.split(":", 1)[0] != S.STEP_KERNEL for k in keys), "the W kernel / transfer kernels' first launches are timed too"


def test_su3_import_parcels_and_execute_times_are_reported_in_each_run(record_property):
    r = _runs()
    for which in ("cold", "warm"):
        j = _json(r, which)
        record_property(f"import_parcels_{which}_s", j["import_parcels_s"])
        record_property(f"execute_{which}_s", j["execute_s"])
        assert j["import_parcels_s"] > 0 and j["execute_s"] > 0


def test_tm2_the_first_launch_of_each_signature_is_a_compiled_launch_in_the_cold_run():
    r = _runs()
    cold = _json(r, "cold")
    assert cold["n_compiled_launches"] >= 1, "the first launch changes the dispatcher's overload count and is excluded from G4.5's maximum"
    assert cold["n_compiled_launches"] <= cold["n_launches"]
