"""G6.5 bio_kernel_scan, bytes_per_slot, bio_neutral_identity (tolerances.yaml P6.G6.5; MERGE_SPEC v1.82 MB1-MB4, v1.83 BS6, BS10, BS14,
v1.48 FK9, FK11; D-273 M2, M3). DRAFT (P6-T2c), not frozen.

(1) bio_kernel_scan: the hooked biology kernel variant is listed by `device_kernels()` (its name contains "bio" or "hook"; the production
    `_kelp_step_kernel` stays listed), and for every (kernel, signature): the scan-twin PTX has no finding of FK9 / FK11 (1) except
    the ONE allowed form `cvt.rn.f32.f64` (the store bio_temperature = float32(T), MB3's exception, T1'; no `.ftz`, no `.sat`, no other
    rounding modifier, no other f32 arithmetic: any other form is a finding) and at least one such conversion exists (the store is
    there); the production LLVM IR has no fast / contract / afn / reassoc flag, no llvm.fma / fmuladd, and its libdevice calls are within
    FK11 (2)'s set (the scan's ALLOWED_LIBDEVICE; MB4: no new transcendental); every `fptrunc` in it is double -> float. The biology device
    module and the CPU twin module are scanned as sources (FK11 (3): cuda.jit with literal fastmath=False, lto=False, cache=True; no
    math.<f> outside the wrapper; no float atomics; a float32 cast only on a line that mentions the temperature store). A test of the
    test: a scratch float32 store is reported as exactly `cvt.rn.f32.f64`, a scratch float32 math kernel still has findings.
    Added by P6-T2i (MERGE_SPEC v1.99 MB3, BS8 (4); D-291 P3; D-293, human 2026-12-26): (1b) the device NaN-bits probe: a probe kernel
    with B's bio_temperature store expression float32(x) and the biology kernel's options (literal fastmath=False, lto=False) stores
    float32(NAN64) (float64 bits 0x7FF8000000000000) on the card, as the constant and as a run-time operand (which forces the
    cvt.rn.f32.f64); both bit patterns read back must be 0x7FC00000 = np.float32(NAN64)'s. Other bits fail the test; fallback (ii) is not
    implemented here. (1c) The scope of G4.3's exception (../gpu/test_g43_ptx_scan.py `scoped_findings`): none for a kernel defined
    outside parcels.gpu.cuda.bio.*, whatever its name; a biology kernel still has every other f64 -> f32 form reported.
(2) bytes_per_slot: dry plan (Peru, capacity 2.5 M) with and without biology; the plan of the neutral biology run on the GPU; the ledger
    equals the plan. Host staging bytes (30 B per row, 120 B per slot double-buffered as MERGE_SPEC BS10 states them) are RECORDED
    (record_property, printed) and NOT checked against 140 / 150 (D-273 M3).
(3) bio_neutral_identity: W10 10k set plus the 27 F-E "S2" starts (BS6 test idea; D-296 M2), 72 steps of 1200 s, biology on with every process neutral vs the production kernel (biology off):
    lon, lat, z, kelp_status, failure_reason, state per particle_id bitwise; the biology columns as predicted (alive: stage 1, cause 0,
    age 72, column minus F in (-1, 0] (eggs, D-308), out_steps 0; outside: stage 0 cause 3, column minus F). The test FAILS if no larva is OUTSIDE
    at step 72.

TEST INPUTS (recorded): neutral settings C1 = C2 = 0 (T_thres 10 degC), lethal none, limits -inf / +inf, D 0 h, beaching false, vmax 0, fixed
depths 10 / 30 m, clock 06 / 18 UTC, Kz constant 0.0, seed 20131001, length 1.0 / 2.5 / 4.5 mm; temperature file the W10 T crop (votemper);
release the W10 10k set (ids 0..9999) followed by the 27 F-E starts with row == "S2" (ids 10000..10026; golden p2
kelp_edge/cases.npz, in fixture order, column 0 of lon, lat, z), all at t = 0, the same set in both runs; continuity + fixw (p2lib default config).
"""
import importlib
import inspect
import json
import re

import numpy as np
import pytest

import p0lib
import p2lib
import parcels.gpu.cuda.interfaces as ci
import _g43lib as S
import _biolib as BL
import _bglib as G

HOOK = re.compile(r"bio|hook", re.I)
ALLOWED_CVT = re.compile(r"^cvt\.rn\.f32\.f64 \(line \d+\)$")
STEPS = 72
N_EDGE_S2 = 27          # F-E starts with row == "S2" (v1.28 F-E), BS6's test idea


# ------------------------------------------------------------------------------------------------- (1) bio_kernel_scan
def _pairs():
    return [(k, s) for k in ci.device_kernels() if HOOK.search(k.name) for s in k.signatures]


def fk9_findings(ptx: str) -> tuple[list[str], int]:
    """FK9 findings of a PTX text with MB3's one exception removed: (findings, number of cvt.rn.f32.f64)."""
    bad = S.ptx_forbidden(ptx)
    allowed = [b for b in bad if ALLOWED_CVT.match(b)]
    return [b for b in bad if not ALLOWED_CVT.match(b)], len(allowed)


def _dispatcher(info):
    f = info.py_func
    if hasattr(f, "inspect_llvm"):
        return f
    mod = importlib.import_module(getattr(f, "__module__", "parcels.gpu.cuda.bio._biodev"))
    d = getattr(mod, info.name, None)
    return d if hasattr(d, "inspect_llvm") else None


def _ir(disp, sig):
    def get():
        r = disp.inspect_llvm(sig)
        return "\n".join(r.values()) if isinstance(r, dict) else r
    try:
        return get()
    except (KeyError, ValueError, TypeError):
        disp.compile(sig)
        return get()


def test_hooked_kernel_is_listed_and_its_ptx_ir_have_no_findings_but_the_one_cvt(record_property):
    names = {k.name for k in ci.device_kernels()}
    assert "_kelp_step_kernel" in names, "the production kernel stays listed"
    pairs = _pairs()
    assert pairs, f"no hooked biology kernel among device_kernels() {sorted(names)} (MB1, MB2: its name contains 'bio' or 'hook')"
    findings, n_cvt, n_fp = {}, 0, 0
    for k, sig in pairs:
        ptx = ci.compile_scan_twin(k.name, sig)
        assert isinstance(ptx, str) and len(ptx) > 100, f"{k.name}: no PTX text"
        n_fp += len(S.ptx_fp_mnemonics(ptx))
        bad, n = fk9_findings(ptx)
        n_cvt += n
        if bad:
            findings[f"{k.name} {sig}"] = bad[:8]
        ir_bad = []
        d = _dispatcher(next(i for i in ci.device_kernels() if i.name == k.name))
        if d is not None:
            ir = _ir(d, sig)
            ir_bad = S.ir_findings(ir)
            for line in ir.splitlines():
                if "fptrunc" in line and not re.search(r"fptrunc double .* to float\b", line):
                    ir_bad.append(f"fptrunc other than double -> float: {line.strip()[:100]}")
        if ir_bad:
            findings[f"{k.name} {sig} IR"] = ir_bad[:8]
    record_property("hooked_kernels", sorted({k.name for k, _ in pairs}))
    record_property("n_fp_instructions", n_fp)
    record_property("n_cvt_rn_f32_f64", n_cvt)
    assert not findings, findings
    assert n_cvt >= 1, "the store bio_temperature = float32(T) must appear as cvt.rn.f32.f64 (MB3's exception, T1')"


def test_biology_sources_pass_the_source_scan_with_the_one_float32_cast():
    """FK11 (3) on the biology device module and the CPU twin module (the implementation modules named by the binding blocks): the only
    allowed finding is a float32 cast on a line that mentions the temperature store."""
    mods = {"parcels.gpu.cuda.bio._biodev": False, "parcels.gpu.bio._bio": False}
    problems = []
    for name in mods:
        try:
            path = S.module_file(name)
        except ModuleNotFoundError as e:
            pytest.fail(f"implementation module {name} does not exist yet: {e}")
        assert path is not None and path.is_file(), f"implementation module {name} does not exist yet"
        src = path.read_text()
        lines = src.splitlines()
        for f in S.source_findings(src, name):
            if "float32 cast in device code" in f:
                ln = int(f.split(":")[1])
                if "temperature" in lines[ln - 1].lower():
                    continue
            problems.append(f)
        problems += S.import_findings(src, name)
    assert not problems, problems


def test_the_scan_with_the_exception_can_still_fail():
    """Test of the test (MB3): a scratch float32 store is exactly one `cvt.rn.f32.f64` and nothing else; a scratch float32 math kernel
    keeps findings after the exception is applied. Read together with the hooked kernel's own scan (it needs the build)."""
    assert _pairs(), "read together with the build's hooked kernel (MB1)"
    import math
    from numba import cuda, float32, float64

    def narrow(out32, a):
        i = cuda.grid(1)
        if i < out32.size:
            out32[i] = np.float32(a[i])

    def cos32(out32, a):
        i = cuda.grid(1)
        if i < out32.size:
            out32[i] = math.cos(np.float32(a[i]))

    ptx_n, _ = cuda.compile_ptx(narrow, (float32[:], float64[:]), fastmath=False)
    ptx_c, _ = cuda.compile_ptx(cos32, (float32[:], float64[:]), fastmath=False)
    bad_n, n_n = fk9_findings(ptx_n)
    bad_c, _ = fk9_findings(ptx_c)
    assert n_n >= 1 and not bad_n, f"a plain float32 store must be the allowed form only: {bad_n}, {n_n}"
    assert bad_c, "float32 math must remain a finding after the exception"


# ------------------------------------------------------------------------------------------------- the runs of (2) and (3)
NEUTRAL = dict(BL.BASE_SETTINGS)
NEUTRAL.update(temperature_file=str(p0lib.forcing_paths("w10")["T"]), temperature_variable="votemper",
               growth_c1_mm_per_day=0.0, growth_c2_mm_per_day_per_degc=0.0, kz_constant_m2_per_s=0.0)


def _table() -> dict:
    out = {}
    for k, v in NEUTRAL.items():
        # D-296 M2; MERGE_SPEC v1.84 BC3 (a key the mode does not use is refused): empty lists are omitted, as _biolib.bio_table()
        if v is None or (isinstance(v, tuple) and len(v) == 0):
            continue
        out[k] = list(v) if isinstance(v, tuple) else v
    return out


def _release() -> np.ndarray:
    """(n, 3) float64 lon, lat, z (D-296 M2; MERGE_SPEC v1.83 BS6 test idea): the W10 10k set (ids 0..9999) followed by the 27 F-E starts
    with row == "S2" (fixture order, column 0 of lon, lat, z; ids 10000..10026); all released at t = 0."""
    w10 = np.asarray(p2lib.release_set(), np.float64)
    fe = p2lib.edge_cases()
    s2 = fe["row"] == "S2"
    edge = np.stack([np.asarray(fe[c], np.float64)[s2, 0] for c in ("lon", "lat", "z")], axis=1)
    assert edge.shape == (N_EDGE_S2, 3), f"F-E S2 starts: {edge.shape}"
    return np.concatenate([w10, edge])


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    """Two GPU runs of the W10 10k set plus the 27 F-E "S2" starts, 72 steps, one process each: biology off (production kernel) and biology on, neutral. Returns
    {name: (dir, CompletedProcess)}. The parent holds no context of its own while they run (GS2); nothing asserts here."""
    d = tmp_path_factory.mktemp("g65_kernel_runs")
    rel = _release()
    np.savez(d / "release.npz", lon=rel[:, 0], lat=rel[:, 1], z=rel[:, 2], t_release_s=np.zeros(len(rel)))
    (d / "neutral.json").write_text(json.dumps(_table()))
    out = {}
    for tag, bio in (("off", False), ("neutral", True)):
        o = d / tag
        args = ["--device", "cuda", "--tag", "A", "--from-step", 0, "--to-step", STEPS, "--out", o, "--release", d / "release.npz"]
        if bio:
            args += ["--biology-json", d / "neutral.json"]
        out[tag] = (o, G.run_child(args))
    return out


def _dump(runs, tag):
    o, p = runs[tag]
    assert p.returncode == 0, G.child_tail(p)
    return G.load_npz(o / f"A_s{STEPS}.npz"), json.loads((o / "A_info.json").read_text())


# ------------------------------------------------------------------------------------------------- (2) bytes_per_slot
BIO_BYTES = {"bio_stage": 1, "bio_cause": 1, "bio_age_steps": 4, "bio_stage_steps": 4, "bio_length": 8, "bio_out_steps": 2,
             "bio_temperature": 4}
TODAY_BYTES = {"particle_id": 8, "lon": 8, "lat": 8, "z": 8, "kelp_status": 1, "failure_reason": 1, "slot_state": 1, "elem": 4,
               "state": 4, "launch_list": 4}
B2, CAP_D085 = 140, 150                      # the contract's bounds (B2, D-085), stated in the entry's quantity
HOST_STAGING_PER_ROW, HOST_STAGING_PER_SLOT = 30, 120     # BS10 as stated; recorded, never checked against B2 / D-085 (D-273 M3)


def _dry_plan(biology: bool | None):
    import parcels.gpu.device.interfaces as di
    K, ny, nx = BL.mesh().e3t.shape
    kw = {"tracers": ("temp",)}
    if biology is not None:
        assert "biology" in inspect.signature(di.plan_device_memory).parameters, \
            "plan_device_memory has no `biology` keyword (the pending amendment of MERGE_SPEC v1.83 BS10 is not applied)"
        kw["biology"] = biology
    from parcels.gpu import interfaces as gi
    return di.plan_device_memory(2_500_000, (K, ny, nx), {}, gi.WSource.CONTINUITY, **kw)


def test_bytes_per_slot_dry_plan_with_and_without_biology(record_property):
    """BS10: with biology the plan lists the seven fields (bio_temperature float32 4 B), the biology reservation is 0, 47 + 24 + 68 = 139 B
    <= 140 and <= 150; without biology it equals today's (47 B allocated, reservations output_staging 68 and biology 24, 139 B, BS14)."""
    with_bio, without = _dry_plan(True), _dry_plan(False)
    default = _dry_plan(None)
    assert dict(with_bio.bytes_per_slot) == {**TODAY_BYTES, **BIO_BYTES}, dict(with_bio.bytes_per_slot)
    assert dict(with_bio.reserved_per_slot) == {"output_staging": 68, "biology": 0}, dict(with_bio.reserved_per_slot)
    total = sum(with_bio.bytes_per_slot.values()) + sum(with_bio.reserved_per_slot.values())
    assert sum(BIO_BYTES.values()) == 24 and total == 139 and total <= B2 and total <= CAP_D085
    for p in (without, default):
        assert dict(p.bytes_per_slot) == TODAY_BYTES and sum(p.bytes_per_slot.values()) == 47
        assert dict(p.reserved_per_slot) == {"output_staging": 68, "biology": 24}
        assert sum(p.bytes_per_slot.values()) + sum(p.reserved_per_slot.values()) == 139
    assert default == without, "the default call (no biology keyword) must equal biology=False (BS14)"
    record_property("host_staging_bytes_per_row_stated", HOST_STAGING_PER_ROW)
    record_property("host_staging_bytes_per_slot_stated", HOST_STAGING_PER_SLOT)
    print(f"[G6.5 bytes_per_slot] device {total} B per slot (<= {B2}, <= {CAP_D085}); host output staging of the biology columns, "
          f"recorded separately and not checked against the device cap: {HOST_STAGING_PER_ROW} B per row, "
          f"{HOST_STAGING_PER_SLOT} B per slot double-buffered (D-273 M3)")


def test_bytes_per_slot_of_the_biology_run_and_ledger_equals_plan(runs, record_property):
    """The plan of the neutral biology run (GPU, Peru, default capacity) lists the seven fields and 139 B; the plan of the biology-off run
    is today's; for each the allocation ledger peak equals the plan's total (AS4 ledger_equals_plan) and the biology columns hold
    24 B per slot under the ledger tag "biology"."""
    for tag in ("off", "neutral"):
        _, info = _dump(runs, tag)
        plan, led = info["plan"], info["ledger"]
        per = sum(plan["bytes_per_slot"].values()) + sum(plan["reserved_per_slot"].values())
        assert per == 139 <= B2 and per <= CAP_D085, (tag, plan["bytes_per_slot"], plan["reserved_per_slot"])
        assert led["peak_bytes"] == plan["total_bytes"], f"{tag}: ledger peak {led['peak_bytes']} != plan total {plan['total_bytes']}"
        if tag == "neutral":
            assert {k: v for k, v in plan["bytes_per_slot"].items() if k.startswith("bio_")} == BIO_BYTES
            assert plan["reserved_per_slot"]["biology"] == 0 and "temp" in plan["tracers"]
            assert led["by_tag"].get("biology", 0) >= 24 * plan["capacity"]
        else:
            assert plan["bytes_per_slot"] == TODAY_BYTES and plan["reserved_per_slot"] == {"output_staging": 68, "biology": 24}
            assert led["by_tag"].get("biology", 0) == 0
    record_property("host_staging_bytes_per_slot_stated", HOST_STAGING_PER_SLOT)


# ------------------------------------------------------------------------------------------------- (3) bio_neutral_identity
def test_neutral_biology_leaves_the_kinematics_bitwise_equal_to_the_production_kernel(runs):
    off, _ = _dump(runs, "off")
    neu, info = _dump(runs, "neutral")
    assert G.tol("bio_neutral_identity")["abs"] == 0
    ro, rn = G.occupied(off), G.occupied(neu)
    io, inn = off["soa__particle_id"][ro], neu["soa__particle_id"][rn]
    so, sn = np.argsort(io, kind="stable"), np.argsort(inn, kind="stable")
    # D-296 M2; BS6 test idea: the bitwise identity covers every particle_id of the enlarged release set
    assert len(io) == len(inn) == len(_release()) == len(p2lib.release_set()) + N_EDGE_S2 and np.array_equal(io[so], inn[sn])
    bad = {c: G.n_bits(off[c][ro][so], neu[c][rn][sn]) for c in G.PER_ID_COLUMNS}
    assert not any(bad.values()), f"per-particle_id mismatches vs the production kernel: {bad}"
    assert set(np.unique(neu["soa__kelp_status"][rn]).tolist()) <= {G.ALIVE, G.OUTSIDE}


def test_neutral_biology_columns_are_as_predicted(runs, record_property):
    """Release set: the W10 10k set plus the 27 F-E "S2" starts (BS6 test idea). FAILS if no larva is OUTSIDE at step 72. Alive at the end: stage 1, cause 0, age == 72 steps (every step lived), length == length_init_mm, out_steps 0; left the domain: stage 0
    and cause 3 (BS6 (3)), column minus F, age <= 72. bio_temperature is float32."""
    neu, _ = _dump(runs, "neutral")
    occ = G.occupied(neu)
    status = neu["soa__kelp_status"][occ]
    alive, out = status == G.ALIVE, status == G.OUTSIDE
    n_out = int(out.sum())
    record_property("n_outside_step72", n_out)
    print(f"[G6.5 bio_neutral_identity] larvae OUTSIDE at step {STEPS}: {n_out}")
    # D-296 M2 (the human's condition); MERGE_SPEC v1.83 BS6 (3) and test idea: with no larva OUTSIDE the (3) prediction is untested
    assert n_out > 0, f"no larva is OUTSIDE at step {STEPS} (count {n_out}): the left-domain prediction is not exercised"
    assert alive.sum() > 0, "no larva is alive at step 72"
    g = lambda c: neu[f"bio__{c}"][occ]          # noqa: E731
    assert (g("bio_stage")[alive] == 1).all() and (g("bio_cause")[alive] == 0).all()
    assert (g("bio_age_steps")[alive] == STEPS).all() and (g("bio_out_steps")[alive] == 0).all()
    column = g("bio_length")                      # every larva is still an egg: minus F (GR9, D-308)
    assert ((column <= 0.0) & (column > -1.0)).all() and (column[alive] < 0.0).any()
    assert (g("bio_stage")[out] == 0).all() and (g("bio_cause")[out] == 3).all() and (g("bio_age_steps")[out] <= STEPS).all()
    assert neu["bio__bio_temperature"].dtype == np.float32


# ------------------------------------------------------------------------------------------------- (1b) device NaN-bits probe (MB3, D-291 P3, D-293)
# (1b) and (1c) stay at the end of the file: the probe opens a context in this process, after the module's child runs (GS2).
NAN64_BITS, NAN32_BITS = 0x7FF8000000000000, 0x7FC00000
NAN64 = float(np.array([NAN64_BITS], np.uint64).view(np.float64)[0])


def test_device_nan_bits_probe_float32_of_nan64_is_0x7fc00000(record_property):
    assert _pairs(), "read together with the build's hooked kernel (MB1): no biology kernel is listed"
    from numba import cuda, float32, float64

    def nan_store(out32, x):
        i = cuda.grid(1)
        if i == 0:
            out32[0] = float32(NAN64)       # BS8 (4), TS4's failure state: float32 of the float64 NaN constant
        elif i == 1:
            out32[1] = float32(x[0])        # the same store expression with a run-time operand: the card converts

    sig = (float32[:], float64[:])
    assert int(np.array([NAN64]).view(np.uint64)[0]) == NAN64_BITS
    ptx, _ = cuda.compile_ptx(nan_store, sig, fastmath=False)
    f32_ins = [m for _, m in S.ptx_instructions(ptx) if ".f32" in m]
    record_property("probe_ptx_f32_instructions", f32_ins)
    assert "cvt.rn.f32.f64" in f32_ins, f"the run-time store must convert on the card: {f32_ins}"
    kernel = cuda.jit(sig, fastmath=False, lto=False)(nan_store)
    out = cuda.to_device(np.ones(2, np.float32))        # 1.0: a store that did not happen is visible
    kernel[1, 2](out, cuda.to_device(np.array([NAN64], np.float64)))
    cuda.synchronize()
    gpu = [int(b) for b in out.copy_to_host().view(np.uint32)]
    host = int(np.array([np.float32(np.float64(NAN64))]).view(np.uint32)[0])
    seen = {"gpu_constant": f"0x{gpu[0]:08X}", "gpu_runtime_cvt": f"0x{gpu[1]:08X}", "host_np_float32": f"0x{host:08X}"}
    record_property("nan_bits_seen", seen)
    card = str(cuda.get_current_device().name)
    record_property("gpu_name", card)
    print(f"[G6.5 NaN-bits probe] {seen} on {card}")
    assert gpu == [NAN32_BITS, NAN32_BITS] and host == NAN32_BITS, \
        f"float32(NAN64) bits differ from 0x{NAN32_BITS:08X}: {seen} (MB3: stop and report; fallback (ii) is a separate decision)"


# ------------------------------------------------------------------------------------------------- (1c) scope of G4.3's exception (D-293)
def test_the_g43_cvt_exception_is_scoped_to_the_biology_kernels_and_to_the_one_form(record_property):
    import test_g43_ptx_scan as G43                     # tests/contract/gpu on sys.path (conftest): the scan's own scoping
    from numba import cuda, float32, float64

    infos = ci.device_kernels()
    bio = [k for k in infos if G43.is_biology_kernel(k)]
    other = [k for k in infos if not G43.is_biology_kernel(k)]
    assert bio, "no kernel defined in parcels.gpu.cuda.bio.* is listed by device_kernels()"
    assert "_kelp_step_kernel" in {k.name for k in other}, "the production step kernel is not a biology kernel"

    def narrow(out32, a):
        i = cuda.grid(1)
        if i < out32.size:
            out32[i] = float32(a[i])

    sig = (float32[:], float64[:])
    ptx_rn, _ = cuda.compile_ptx(narrow, sig, fastmath=False)
    ptx_ftz, _ = cuda.compile_ptx(narrow, sig, fastmath=True)       # flush to zero: another f64 -> f32 form
    assert [b.split()[0] for b in S.ptx_forbidden(ptx_rn)] == ["cvt.rn.f32.f64"], S.ptx_forbidden(ptx_rn)

    # not for a non-biology kernel: the listed ones, and a scratch kernel whose NAME looks like biology
    scratch = ci.KernelInfo(name="_kelp_bio_hook_scratch_kernel", py_func=narrow, signatures=(sig,))
    for k in [*other, scratch]:
        assert G43.scoped_findings(k, ptx_rn) == S.ptx_forbidden(ptx_rn) != [], f"{k.name}: the exception must not apply"

    # for a biology kernel: the one form only
    planted = [f"cvt.{m}.f32.f64" for m in ("rn.ftz", "rn.sat", "rz", "rm", "rp")]
    for k in bio:
        assert G43.scoped_findings(k, ptx_rn) == [], f"{k.name}: MB3's one form is allowed"
        got = G43.scoped_findings(k, ptx_ftz)
        assert [b.split()[0] for b in got] == ["cvt.rn.ftz.f32.f64"], f"{k.name}: {got}"
        for m in [*planted, "add.rn.f32", "mov.f32"]:
            assert G43.scoped_findings(k, f"\t{m} \t%f1, %fd1;"), f"{k.name}: {m} must stay a finding"
    record_property("biology_kernels", sorted(k.name for k in bio))
    record_property("n_other_kernels", len(other))
