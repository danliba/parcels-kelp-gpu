"""Helpers of the biogpu suite (G6.5 CPU twin vs GPU, G6.7 prototype, G6.10 biology off). DRAFT (P6-T2c), not frozen.
Owner: test-engineer. MERGE_SPEC v1.82 MB1-MB7, v1.83 BS6 / BS10 / BS14, v1.93 VG5 / VG5a / VG7; tolerances.yaml P6 G6.5, G6.7, G6.10.

RULES (tests/contract/conftest.py classify_failure, MERGE_SPEC v1.37 E5): no assert / pytest.fail / pytest.skip in this module
(an AssertionError raised outside a test file is class "other"); helpers return data or lists of problems, the test files assert.
Interfaces are imported with plain imports (v1.27); nothing here imports an implementation module (_bio, _biodev).
Fixtures are READ; nothing is regenerated. Tolerances come from tolerances.yaml group P6 through `tol()` (read only, via
tests/contract/bio/_biolib.py's `tolerance`, which this suite uses read-only; builders of _biolib (mesh, columns, ring_element,
sm_find, BASE_SETTINGS, settings) are used read-only too and are the only names taken from it).

Every biology number below is a TEST INPUT recorded here (the contract holds equation forms only, v1.82).

"CPU = GPU bitwise" (MB3, MB5): float64 compared as uint64 bits, float32 as uint32 bits, integers by value; a pair of NaNs is equal
whatever the payload (the GPU returns a canonical NaN; x86 propagates a payload); a NaN against a number fails.
"""
from __future__ import annotations

import dataclasses
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

import p0lib
import p2lib
import parcels.gpu.bio.interfaces as bi
import _biolib as BL
from p0lib import REPO

# ---------------------------------------------------------------------------------------------- fixture roots (ONE place)
#: Root of the Phase 6 staging fixtures (golden at CP2: one-line switch, as _biolib.P6_FIXTURE_ROOT).
P6_ROOT = BL.P6_FIXTURE_ROOT
#: F-OFF (VG5a (e): REBUILT with the extended starting set; same layout as the old biology_off/, plus coastal-arrival starts with
#: ids from 10108). The old staging build of P6-O2b (09df13ab, groups 1-2 only) is ~/data/staging/p6/biology_off; the rebuild is
#: ~/data/staging/p6/biology_off_r2; the folder's name is changed HERE only.
FOFF_ROOT = P6_ROOT / "biology_off_r2"
#: F-PROTO (G6.7; made at BUILD task 6 after the human defines Exp A/B, OPEN-P6-17): does not exist yet.
PROTO_ROOT = P6_ROOT / "prototype"

CHILD = Path(__file__).resolve().parent / "scripts" / "run_child.py"
DT = 1200.0
ALIVE, BEACHED, OUTSIDE, NOT_RELEASED, DEAD = BL.ALIVE, BL.BEACHED, BL.OUTSIDE, BL.NOT_RELEASED, BL.DEAD
INF = math.inf


def tol(name: str) -> dict:
    return BL.tolerance(name)


# ---------------------------------------------------------------------------------------------- bitwise comparison (MB3)
def _ubits(a: np.ndarray) -> np.ndarray:
    a = np.ascontiguousarray(a)
    return a.view(np.uint64) if a.dtype == np.float64 else a.view(np.uint32)


def mismatch_mask(a, b) -> np.ndarray:
    """True where a and b differ under MB3: floats by bits, except that two NaNs are equal; integers by value."""
    a, b = np.asarray(a), np.asarray(b)
    if a.dtype.kind == "f":
        return (_ubits(a) != _ubits(b)) & ~(np.isnan(a) & np.isnan(b))
    return a != b


def n_mismatch(a, b) -> int:
    """Count of differing elements; shape or dtype differences count every element (+1)."""
    a, b = np.asarray(a), np.asarray(b)
    if a.shape != b.shape or a.dtype != b.dtype:
        return int(max(a.size, b.size)) + 1
    return int(mismatch_mask(a, b).sum())


def nan_rule_problems() -> list[str]:
    """The comparator tested on planted cases (a test of the test): returns the cases it gets wrong."""
    bad = []
    nan_a = np.array([0x7FF8000000000000], np.uint64).view(np.float64)
    nan_b = np.array([0x7FF8000000000001], np.uint64).view(np.float64)
    nan_c = np.array([0xFFF8000000000000], np.uint64).view(np.float64)
    if n_mismatch(nan_a, nan_b) or n_mismatch(nan_a, nan_c):
        bad.append("two NaNs of different payload / sign must be equal (MB3)")
    if n_mismatch(nan_a, np.array([0.0])) != 1 or n_mismatch(np.array([0.0]), nan_a) != 1:
        bad.append("a NaN against a number must differ")
    if n_mismatch(np.array([0.0]), np.array([-0.0])) != 1:
        bad.append("0.0 against -0.0 must differ (bits)")
    if n_mismatch(np.array([1.0]), np.array([np.nextafter(1.0, 2.0)])) != 1:
        bad.append("one ulp must differ")
    f_a = np.array([0x7FC00000], np.uint32).view(np.float32)
    f_b = np.array([0x7FC00001], np.uint32).view(np.float32)
    if n_mismatch(f_a, f_b) or n_mismatch(f_a, np.array([1.0], np.float32)) != 1:
        bad.append("float32 NaN rule")
    if n_mismatch(np.array([1], np.int8), np.array([2], np.int8)) != 1:
        bad.append("integers by value")
    return bad


# ---------------------------------------------------------------------------------------------- larvae (a population)
BIO_COLUMNS = ("bio_stage", "bio_cause", "bio_age_steps", "bio_stage_steps", "bio_length", "bio_out_steps", "bio_temperature")
OUT_COLUMNS = ("z", "kelp_status", "failure_reason") + BIO_COLUMNS
NAN32 = np.array([0x7FC00000], np.uint32).view(np.float32)[0]


@dataclasses.dataclass
class Pop:
    """n larvae, slot = row: positions, KELP codes, ids, end element and the biology columns (BiologySoA built by hand, float32
    bio_temperature, not through the stub allocate_biology_soa)."""
    lon: np.ndarray
    lat: np.ndarray
    z: np.ndarray
    status: np.ndarray
    reason: np.ndarray
    pid: np.ndarray
    elem: np.ndarray
    bsoa: bi.BiologySoA

    def copy(self) -> "Pop":
        b = self.bsoa
        nb = bi.BiologySoA(**{c: np.array(getattr(b, c)) for c in BIO_COLUMNS})
        return Pop(self.lon.copy(), self.lat.copy(), self.z.copy(), self.status.copy(), self.reason.copy(), self.pid.copy(),
                   self.elem.copy(), nb)

    @property
    def n(self) -> int:
        return len(self.lon)


def make_bsoa(stage, length, age, stage_steps, out_steps, cause=None) -> bi.BiologySoA:
    n = len(stage)
    return bi.BiologySoA(bio_stage=np.asarray(stage, np.int8).copy(),
                         bio_cause=np.zeros(n, np.int8) if cause is None else np.asarray(cause, np.int8).copy(),
                         bio_age_steps=np.asarray(age, np.int32).copy(), bio_stage_steps=np.asarray(stage_steps, np.int32).copy(),
                         bio_length=np.asarray(length, np.float64).copy(), bio_out_steps=np.asarray(out_steps, np.uint16).copy(),
                         bio_temperature=np.full(n, NAN32, np.float32))


def _element_arrays():
    sm, m = BL.smesh(), BL.mesh()
    ej = np.asarray(sm.elem_ji)
    return sm, m, ej, m.nlev[ej[:, 0], ej[:, 1]]


def draw_positions(n: int, rng: np.random.Generator, ring_fraction: float = 0.05, z_mode: str = "mixed"):
    """n points: (1 - ring_fraction) in wet elements (uniform over the wet elements, a point on the segment from the element
    centre to a random corner), ring_fraction at the centre of a dry-ring element that finds itself (no water cell, TS4).
    z in [0, H_e]: 5 % exactly 0, 5 % exactly H_e, 5 % exactly the top of the bottom level, the rest uniform (z_mode "mixed");
    "surface" z = 0 for all. Returns lon, lat, z, elem_end (the CPU find_elements' element, passed to both twins, MB5 "identical inputs")."""
    sm, m, ej, nlev_e = _element_arrays()
    n_wet = int(sm.n_wet)
    n_ring = int(round(n * ring_fraction))
    e = np.empty(n, np.int64)
    e[: n - n_ring] = rng.integers(0, n_wet, n - n_ring)
    ring_pool = np.arange(n_wet, len(ej))
    ring_pool = ring_pool[: min(len(ring_pool), 4000)]
    e[n - n_ring:] = rng.choice(ring_pool, n_ring) if n_ring else e[:0]
    cl, cb = np.asarray(sm.corner_lon)[e], np.asarray(sm.corner_lat)[e]
    c_lon, c_lat = cl.mean(axis=1), cb.mean(axis=1)
    v = rng.integers(0, cl.shape[1], n)
    w = rng.random(n) * 0.9
    w[n - n_ring:] = 0.0
    lon = c_lon + w * (cl[np.arange(n), v] - c_lon)
    lat = c_lat + w * (cb[np.arange(n), v] - c_lat)
    j, i = ej[e, 0], ej[e, 1]
    H = np.asarray(BL.column_depth(j, i), np.float64)
    nl = nlev_e[e]
    u = rng.random(n)
    z = u * H
    if z_mode == "mixed":
        cat = rng.random(n)
        z = np.where(cat < 0.05, 0.0, z)
        z = np.where((cat >= 0.05) & (cat < 0.10), H, z)
        z = np.where((cat >= 0.10) & (cat < 0.15), m.zw[np.maximum(nl - 1, 0)], z)
        z = np.minimum(z, H)
    elif z_mode == "surface":
        z = np.zeros(n)
    elem = np.asarray(BL.sm_find(lon, lat), np.int64)
    return lon, lat, np.asarray(z, np.float64), elem


def make_pop(n: int, seed: int, st: bi.BiologySettings, ring_fraction: float = 0.05, z_mode: str = "mixed",
             stage_weights=(0.03, 0.30, 0.30, 0.37), d_steps: int = 0, age_max: int = 400) -> Pop:
    """n larvae, ALIVE, ids drawn from a seeded permutation of 0..2n (so ids are not slots), stage 0 (dead, still ALIVE: the BS2
    early exit) / 1 / 2 / 3 with the given weights, length consistent with the stage (a third of the larvae within 1e-9 mm of a
    threshold; an egg's column is minus F, GR9: F = 0.0 for 5 %, uniform in [0.9, 1) for a third, else in [0, 0.9)), ages and stage steps random, out_steps random in 0..d_steps."""
    rng = np.random.default_rng(seed)
    lon, lat, z, elem = draw_positions(n, rng, ring_fraction, z_mode)
    stage = rng.choice(np.array([0, 1, 2, 3], np.int8), n, p=np.asarray(stage_weights) / sum(stage_weights))
    lo = np.where(stage == 3, st.length_feeding_mm, np.where(stage == 2, st.length_hatch_mm, 0.0))
    hi = np.where(stage == 3, st.length_feeding_mm + 5.0, np.where(stage == 2, st.length_feeding_mm, st.length_hatch_mm))
    length = lo + rng.random(n) * (hi - lo) * 0.999
    near = rng.random(n) < 0.33
    thr = np.where(stage == 1, st.length_hatch_mm, np.where(stage == 2, st.length_feeding_mm, st.length_feeding_mm))
    length = np.where(near & (stage > 0), thr - rng.integers(1, 5, n) * 1e-4, length)
    length = np.where(stage == 3, np.maximum(length, st.length_feeding_mm), length)
    age = rng.integers(0, age_max, n)
    sst = rng.integers(0, 60, n)
    outs = rng.integers(0, d_steps + 1, n) if d_steps > 0 else np.zeros(n, np.int64)
    u = rng.random(n)
    F = np.where(near, 0.9 + 0.1 * rng.random(n), 0.9 * rng.random(n))
    length = np.where(stage <= 1, -np.where(u < 0.05, 0.0, F), length)        # eggs (and dead eggs): the column is -F
    cause = np.where(stage == 0, 1, 0)
    pid = rng.permutation(2 * n)[:n].astype(np.int64)
    return Pop(lon, lat, z, np.full(n, ALIVE, np.int8), np.zeros(n, np.int8), pid, elem,
               make_bsoa(stage, length, age, sst, outs, cause))


# ---------------------------------------------------------------------------------------------- forcing inputs
def synthetic_tracer(record: int, shift: float = 0.0) -> bi.RecordTracer:
    """A float32 (K, ny, nx) temperature record (degC) from a smooth analytic profile, land NaN at every k >= nlev (so a land value
    can never be read as a number): T = 28 - 0.5 k + 3 sin(0.05 j) cos(0.07 i) + shift; range about 3.5 .. 31."""
    m = BL.mesh()
    K, ny, nx = m.e3t.shape
    k = np.arange(K, dtype=np.float64)[:, None, None]
    j = np.arange(ny, dtype=np.float64)[None, :, None]
    i = np.arange(nx, dtype=np.float64)[None, None, :]
    t = 28.0 - 0.5 * k + 3.0 * np.sin(0.05 * j) * np.cos(0.07 * i) + shift
    t = np.where(k < m.nlev[None].astype(np.float64), t, np.nan)
    return bi.RecordTracer(record=int(record), temp=t.astype(np.float32))


def scalars_for(n: int, dt: float, t0: float = 0.0, step0: int = 1000, day_flag: int | None = None) -> bi.BioStepScalars:
    """Step n's scalars: records 0 / 1; step 0 mode A (alpha 0), step 1 mode B (alpha 1), the others BLEND with alpha 0.3125 (exact
    in binary); astronomical mode (day_flag None) passes -1; clock mode alternates day / night every 3 steps."""
    mode = {0: 0, 1: 1}.get(n, 2)
    alpha = {0: 0.0, 1: 1.0}.get(n, 0.3125)
    flag = -1 if day_flag is None else (day_flag if day_flag in (0, 1) else int((n // 3) % 2 == 0))
    return bi.BioStepScalars(t_end=t0 + (n + 1) * dt, idx_a=0, idx_b=1, alpha_end=alpha, beta_end=1.0 - alpha, mode_end=mode,
                             step_i=step0 + n, day_flag=flag)


@dataclasses.dataclass
class TwinResult:
    mismatches: dict            # column -> total count over (larva, step)
    per_step: list              # total mismatches per step
    larva_steps: int            # number of (larva, step) pairs evaluated
    first: dict | None          # first mismatch {step, column, row, cpu, gpu} for the message
    final: Pop                  # the population after the last step (CPU outputs)
    initial: Pop
    gpu_bits_final: dict        # the GPU's own output columns at the last step (for bit checks of constants)
    n_alive_by_step: list
    ts4_bad: int = 0            # no-water larvae (nlev_e = 0 or no element) whose GPU bio_temperature is not exactly 0x7FC00000
    n_no_water: int = 0         # (larva, step) pairs without a water cell

    @property
    def total(self) -> int:
        return int(sum(self.mismatches.values()))


def twin_run(st: bi.BiologySettings, pop: Pop, steps: int, dt: float = DT, *, kz=None, nsub=None, sun=None, t0: float = 0.0,
             day_mode: str = "clock", shift_a: float = 0.0, shift_b: float = 2.0) -> TwinResult:
    """Advance `pop` for `steps` steps through the CPU twin and the GPU twin on IDENTICAL inputs (MB5): at each step both get a copy
    of the same population (CPU outputs of the previous step), the same two tracers (records 0 / 1), Kz records (`kz` = (KzRecord_0,
    KzRecord_1) in file mode, else `nsub` the constant-mode sub-step array), the same sun table, constants and scalars, and the
    same end element. Only the ALIVE larvae are listed (BS7). Mismatches are counted per (larva, step, column) over z, kelp_status,
    failure_reason and the seven biology columns. NOTE: the GPU twin module raises NotImplementedError on the stubs."""
    import parcels.gpu.cuda.bio.interfaces as gbi
    constants = bi.biology_constants(st, dt)
    ta0, tb0 = synthetic_tracer(0, shift_a), synthetic_tracer(1, shift_b)
    sm = BL.smesh()
    mism = {c: 0 for c in OUT_COLUMNS}
    per_step, alive, first = [], [], None
    last_gpu = {}
    cur, initial = pop.copy(), pop.copy()
    larva_steps = ts4_bad = n_no_water = 0
    for n in range(steps):
        sc = scalars_for(n, dt, t0=t0, day_flag=(None if day_mode == "astronomical" else 2))
        ta, tb = (ta0, tb0) if sc.idx_a != sc.idx_b else (ta0, ta0)
        sel = np.nonzero(cur.status == ALIVE)[0].astype(np.int64)
        alive.append(int(len(sel)))
        larva_steps += len(sel)
        ka, kb = (kz if kz is not None else (None, None))
        outs = []
        for twin in (bi, gbi):
            p = cur.copy()
            z, s, r = twin.bio_apply(sm, p.bsoa, sel, p.pid[sel], p.lon[sel], p.lat[sel], p.z[sel], p.status[sel], p.reason[sel],
                                     ta, tb, ka, kb, nsub, sun, constants, sc, elem_end=p.elem[sel])
            outs.append((p, np.asarray(z), np.asarray(s), np.asarray(r)))
        (pc, zc, sc_c, rc), (pg, zg, sg, rg) = outs
        step_total = 0
        cols = {"z": (zc, zg), "kelp_status": (sc_c, sg), "failure_reason": (rc, rg)}
        for c in BIO_COLUMNS:
            cols[c] = (np.asarray(getattr(pc.bsoa, c))[sel], np.asarray(getattr(pg.bsoa, c))[sel])
        for c, (a, b) in cols.items():
            k = n_mismatch(a, b)
            mism[c] += k
            step_total += k
            if k and first is None:
                row = int(np.nonzero(mismatch_mask(a, b))[0][0]) if a.shape == b.shape and a.dtype == b.dtype else -1
                first = {"step": n, "column": c, "row": row, "cpu": (a[row] if row >= 0 else None), "gpu": (b[row] if row >= 0 else None)}
        nw = no_water_rows(cur, sel)
        n_no_water += int(nw.sum())
        ts4_bad += ts4_constant_bad(np.asarray(pg.bsoa.bio_temperature), nw, sel)
        per_step.append(step_total)
        last_gpu ={c: np.array(v[1]) for c, v in cols.items()}
        nxt = cur.copy()                                           # the next step starts from the CPU outputs
        nxt.z[sel], nxt.status[sel], nxt.reason[sel] = zc, sc_c, rc
        for c in BIO_COLUMNS:
            getattr(nxt.bsoa, c)[:] = getattr(pc.bsoa, c)
        cur = nxt
    return TwinResult(mism, per_step, larva_steps, first, cur, initial, last_gpu, alive, ts4_bad, n_no_water)


def result_message(r: TwinResult) -> str:
    return f"{r.total} mismatching (larva, step, column): {r.mismatches}; first {r.first}; per step {r.per_step}"


# ---------------------------------------------------------------------------------------------- Kz inputs
def kz_records(name: str, st: bi.BiologySettings, constants: bi.BiologyConstants) -> tuple:
    """The two cleaned F-KZ records (0 and 1) of kz_<name>.nc as KzRecord objects through the CPU build function (the same objects
    go to both twins; the F-KZ files hold 2 records)."""
    cm = BL.mesh()
    path = BL.KZ_DIR / f"kz_{name}.nc"
    return tuple(bi.build_kz_record(str(path), BL.KZ_VARIABLE, r, cm, constants, st) for r in (0, 1))


def constant_nsub(kc: float, st: bi.BiologySettings, dt: float) -> np.ndarray:
    return bi.kz_substeps(float(kc), BL.mesh(), abs(dt), st.kz_substep_c_curv, st.kz_substep_c_jump, st.kz_substep_max)[0]


# ---------------------------------------------------------------------------------------------- children (G6.10, G6.7)
def child_env() -> dict:
    return {k: v for k, v in os.environ.items() if not k.startswith("PARCELS_KELP_")}


def run_child(args: list, timeout: float = 5400.0) -> subprocess.CompletedProcess:
    """scripts/run_child.py through orchestra/bin/run (never check.py, MP3); PARCELS_KELP_* removed from its environment."""
    return subprocess.run([str(REPO / "orchestra" / "bin" / "run"), "python", str(CHILD), *[str(a) for a in args]],
                          cwd=str(REPO), env=child_env(), capture_output=True, text=True, timeout=timeout)


def child_tail(p: subprocess.CompletedProcess) -> str:
    return f"rc={p.returncode}\n{p.stdout[-1200:]}\n{p.stderr[-2500:]}"


def segments(device: str, out: Path, release: Path, biology_json: Path | None = None, permutation: int | None = None,
             total: int = 72, only: str = "ABC", scenario: Path | None = None,
             timeout: float = 5400.0) -> list[tuple[str, subprocess.CompletedProcess]]:
    """The segments of F-OFF's scripts (A: steps 0-total straight; B: 0-total/2 with a checkpoint; C: a new process resumes
    total/2-total), one process each, in this order (`only` selects, e.g. "A")."""
    half = total // 2
    common = ["--device", device, "--out", out, "--release", release]
    if biology_json is not None:
        common += ["--biology-json", biology_json]
    if permutation is not None:
        common += ["--release-permutation", permutation]
    if scenario is not None:
        common += ["--scenario", scenario]
    runs = [("A", ["--tag", "A", "--from-step", 0, "--to-step", total]),
            ("B", ["--tag", "B", "--from-step", 0, "--to-step", half, "--ckpt-out", out / "B_ckpt.npz"]),
            ("C", ["--tag", "C", "--from-step", half, "--to-step", total, "--ckpt-in", out / "B_ckpt.npz"])]
    res = []
    for tag, extra in [r for r in runs if r[0] in only]:
        res.append((tag, run_child(list(common) + extra, timeout)))   # C resumes from B's checkpoint; --release is then not read
        if res[-1][1].returncode != 0:
            break
    return res


def resume_segment(device: str, out: Path, ckpt_in: Path, biology_json: Path | None = None, total: int = 72,
                   from_step: int | None = None, scenario: Path | None = None,
                   timeout: float = 5400.0) -> subprocess.CompletedProcess:
    """One resume segment (tag C: steps from_step (default total/2) -> total) in a NEW process from the checkpoint file `ckpt_in` (any path; VG7 G-2's
    original and permuted copies), outputs in `out`."""
    args = ["--device", device, "--out", out, "--tag", "C", "--from-step", total // 2 if from_step is None else from_step, "--to-step", total,
            "--ckpt-in", ckpt_in]
    if biology_json is not None:
        args += ["--biology-json", biology_json]
    if scenario is not None:
        args += ["--scenario", scenario]
    return run_child(args, timeout)


def permute_checkpoint(src: Path, dst: Path, seed: int) -> np.ndarray:
    """VG7 G-2 (v1.97): copy the checkpoint `src` to `dst` with ONE seeded permutation pi of the slot index applied to every `soa__<field>`
    member and every `bio__<column>` member alike (FREE and RETIRED slots included): copy[member] = original[member][pi], so slot p of the
    copy holds the particle of slot pi[p] of the original with its id. Every other member (queue, Parcels' data, `_pos64`, clock,
    next_id, meta) is unchanged. Returns pi (int64)."""
    d = load_npz(src)
    slot_members = [k for k in d if k.startswith("soa__") or k.startswith("bio__")]
    n = {len(d[k]) for k in slot_members}
    pi = np.random.default_rng(seed).permutation(max(n)).astype(np.int64) if len(n) == 1 else np.arange(0)
    out = dict(d)
    if len(n) == 1:
        for k in slot_members:
            out[k] = d[k][pi]
    np.savez(str(dst), **out)
    return pi


# ---------------------------------------------------------------------------------------------- F-OFF (G6.10)
KELP_ID_FILES = ("A_call0.parquet", "A_s72.npz", "A_info.json", "B_call0.parquet", "B_s36.npz", "B_ckpt.npz", "B_info.json",
                 "C_call0.parquet", "C_s72.npz", "C_info.json")


def foff_problems() -> list[str]:
    """What is missing of the REBUILT F-OFF (VG5a (c), (e), (f)); [] when complete. Layout (f): the P6-O2b layout
    (<device>_run1/{A,B,C}_*) plus release.npz (the keys of RELEASE_KEYS, in id order) and PROVENANCE.json (the keys of
    PROV_KEYS, and per device PROV_DEVICE_KEYS)."""
    out = []
    for f in ("release.npz", "PROVENANCE.json"):
        if not (FOFF_ROOT / f).is_file():
            out.append(f"{FOFF_ROOT / f} missing (F-OFF not rebuilt with the VG5a (c) starting set)")
    for dev in ("cpu", "cuda"):
        for f in KELP_ID_FILES:
            if not (FOFF_ROOT / f"{dev}_run1" / f).is_file():
                out.append(f"{FOFF_ROOT / f'{dev}_run1' / f} missing")
    if out:
        return out
    try:
        rel, prov = foff_release(), foff_provenance()
    except Exception as exc:                                       # unreadable fixture: reported, not raised
        return [f"F-OFF release.npz / PROVENANCE.json unreadable: {exc!r}"]
    out += [f"release.npz lacks {k}" for k in RELEASE_KEYS if k not in rel]
    out += [f"PROVENANCE.json lacks {k}" for k in PROV_KEYS if k not in prov]
    for dev in ("cpu", "cuda"):
        out += [f"PROVENANCE.json[{dev}] lacks {k}" for k in PROV_DEVICE_KEYS if k not in prov.get(dev, {})]
        if not ring_count_method(prov, dev):
            out.append(f"PROVENANCE.json lacks ring_count_method (top level or [{dev}])")
    return out


#: VG5a (f) layout (v1.97): release.npz members and their dtypes; PROVENANCE.json keys.
RELEASE_KEYS = {"particle_id": "int64", "lon": "float64", "lat": "float64", "z": "float64", "t_release_s": "float64", "group": "int8",
                "subgroup": "unicode", "elem_start": "int64", "ring_start": "bool"}
PROV_KEYS = ("n_total", "n_w10", "n_fe", "n_coastal_adjacent", "n_coastal_adjacent_elements", "n_dry_ring_starts",
             "n_dry_ring_elements", "id_ranges")
PROV_DEVICE_KEYS = ("n_dry_ring_starts_in_ring_t0", "n_dry_ring_starts_in_ring_s72", "n_s7_in_dry_ring_s72",
                    "n_coastal_adjacent_in_ring_any", "n_outside_by_edge", "n_out_of_bounds", "n_beached", "n_dead")


def ring_count_method(prov: dict, device: str):
    """`ring_count_method` (VG5a (f)): the text is ambiguous whether it sits per build or at the top level; the fixture holds it at the top
    level, so either place is read (reported as a question)."""
    return prov.get("ring_count_method") or prov.get(device, {}).get("ring_count_method")
GROUP_W10, GROUP_FE, GROUP_COASTAL, GROUP_RING = 1, 2, 3, 4


def find_in_ring(lon, lat) -> tuple[np.ndarray, np.ndarray]:
    """VG5a (d): the CPU `find_elements` (TS6) on float64 lon / lat, NEVER soa__elem (which is -1 for occupied slots on both builds).
    Returns (element, in_dry_ring); a dry-ring element is an element of KELP's ring, index >= n_wet (nlev = 0 at its T point, S7)."""
    sm = BL.smesh()
    e = np.asarray(BL.sm_find(np.asarray(lon, np.float64), np.asarray(lat, np.float64)), np.int64)
    return e, e >= int(sm.n_wet)


def release_layout_problems(rel: dict, prov: dict) -> list[str]:
    """VG5a (c), (d), (f) on the fixture itself (device independent): dtypes, id order, group counts and ranges, release times,
    elem_start / ring_start by CPU find_elements, the group-(4) rule (>= 50, in the ring at t = 0, S7's elements excluded)."""
    out = []
    n = int(prov["n_total"])
    for k, dt in RELEASE_KEYS.items():
        a = rel[k]
        if len(a) != n:
            out.append(f"release.npz[{k}] has {len(a)} rows, n_total {n}")
        if (dt == "unicode" and a.dtype.kind != "U") or (dt != "unicode" and a.dtype != np.dtype(dt)):
            out.append(f"release.npz[{k}] dtype {a.dtype}, expected {dt}")
    if out:
        return out
    if not np.array_equal(rel["particle_id"], np.arange(n)):
        out.append("particle_id is not arange(n_total)")
    grp = rel["group"]
    counts = {g: int((grp == g).sum()) for g in (1, 2, 3, 4)}
    want = {1: prov["n_w10"], 2: prov["n_fe"], 3: prov["n_coastal_adjacent"], 4: prov["n_dry_ring_starts"]}
    if counts != {g: int(v) for g, v in want.items()} or sum(counts.values()) != n:
        out.append(f"group counts {counts} != provenance {want} (n_total {n})")
    rng = prov["id_ranges"]
    for g, name in ((1, "w10"), (2, "fe"), (3, "coastal_adjacent"), (4, "dry_ring")):
        ids = np.nonzero(grp == g)[0]
        if len(ids) and [int(ids[0]), int(ids[-1])] != list(rng[name]):
            out.append(f"id_ranges[{name}] {rng[name]} != [{ids[0]}, {ids[-1]}]")
        if len(ids) and len(ids) != ids[-1] - ids[0] + 1:
            out.append(f"group {g} ids are not contiguous")
    if prov["n_w10"] != 10000 or prov["n_fe"] != 108:
        out.append(f"n_w10 {prov['n_w10']} / n_fe {prov['n_fe']} must be 10000 / 108")
    if not (rel["t_release_s"][grp >= 3] == 0.0).all():
        out.append("group 3 / 4 starts must be released at t = 0")
    if not (set(rel["subgroup"][grp == 3].tolist()) <= {"tpoint", "edge"} and set(rel["subgroup"][grp == 4].tolist()) == {"ring"}
            and set(rel["subgroup"][grp == 1].tolist()) <= {""}):
        out.append("subgroup labels do not follow VG5a (f)")
    e, ring = find_in_ring(rel["lon"], rel["lat"])
    if not np.array_equal(e, rel["elem_start"]):
        out.append(f"elem_start differs from find_elements at {int((e != rel['elem_start']).sum())} starts")
    if not np.array_equal(ring, rel["ring_start"]):
        out.append("ring_start is not (elem_start is a dry-ring element)")
    g4 = grp == 4
    if int(g4.sum()) < 50 or not ring[g4].all():
        out.append(f"group 4: {int(g4.sum())} starts, {int(ring[g4].sum())} in a dry-ring element at t = 0 (need all, >= 50)")
    if not np.allclose(rel["z"][g4], 5.0, rtol=0.0, atol=0.0):
        out.append("group 4 starts must be at z = 5 m")
    s7 = (grp == 2) & (rel["subgroup"] == "S7") & ring
    if int(s7.sum()) < 3:
        out.append(f"S7 ring starts {int(s7.sum())} < 3")
    if set(e[g4].tolist()) & set(e[s7].tolist()):
        out.append("group 4 holds an element of S7's ring starts (the list excludes them, D-281 F2)")
    if len(set(e[g4].tolist())) != int(g4.sum()):
        out.append("group 4 starts do not sit in distinct elements")
    n_ring_all = len(BL.smesh().elem_ji) - int(BL.smesh().n_wet)
    if int(prov["n_dry_ring_elements"]) != n_ring_all - len(set(e[s7].tolist())):
        out.append(f"n_dry_ring_elements {prov['n_dry_ring_elements']} != {n_ring_all} ring elements - {len(set(e[s7].tolist()))} S7 elements")
    g3 = grp == 3
    if not ((rel["elem_start"][g3] >= 0) & (rel["elem_start"][g3] < int(BL.smesh().n_wet))).all():
        out.append("a group 3 start is not in a wet element at t = 0")
    return out


def ring_report(dump: dict, rel: dict) -> dict:
    """VG5a (d) counts at one dump of a run (ring membership by find_elements on the dumped float64 lon / lat): over the occupied slots, by
    particle_id (rows of the release table)."""
    occ = occupied(dump)
    pid = dump["soa__particle_id"][occ]
    lon, lat = dump["soa__lon"][occ], dump["soa__lat"][occ]
    status, reason = dump["soa__kelp_status"][occ], dump["soa__failure_reason"][occ]
    _, ring = find_in_ring(lon, lat)
    grp = rel["group"][pid]
    s7 = (rel["subgroup"][pid] == "S7") & rel["ring_start"][pid]
    return {"n_occupied": int(len(pid)),
            "n_dry_ring_starts_in_ring_alive": int(((grp == GROUP_RING) & ring & (status == ALIVE)).sum()),
            "n_s7_in_ring_alive": int((s7 & ring & (status == ALIVE)).sum()),
            "n_coastal_adjacent_in_ring": int(((grp == GROUP_COASTAL) & ring).sum()),
            "n_outside_fe": int(((grp == GROUP_FE) & (status == OUTSIDE)).sum()),
            "n_out_of_bounds": int((reason == 2).sum()),
            "n_beached": int((status == BEACHED).sum()), "n_dead": int((status == DEAD).sum())}


def foff_provenance() -> dict:
    return json.loads((FOFF_ROOT / "PROVENANCE.json").read_text())


def foff_release() -> dict:
    with np.load(FOFF_ROOT / "release.npz") as r:
        return {k: np.array(r[k]) for k in r.files}


def id_ranges(n_total: int, prov: dict) -> dict:
    """Subsets of ids from PROVENANCE id_ranges (VG5a (f)): all, edges (group 2, the F-E starts), coast (group 3, the coastal-adjacent
    starts) and ring (group 4, the dry-ring starts)."""
    r = prov["id_ranges"]
    ids = np.arange(n_total)
    sub = lambda k: ids[(ids >= r[k][0]) & (ids <= r[k][1])]       # noqa: E731
    return {"all": ids, "edges": sub("fe"), "coast": sub("coastal_adjacent"), "ring": sub("dry_ring")}


def load_npz(path) -> dict:
    with np.load(str(path), allow_pickle=False) as z:
        return {k: np.array(z[k]) for k in z.files}


def same_bytes(a, b) -> bool:
    a, b = np.asarray(a), np.asarray(b)
    return a.dtype == b.dtype and a.shape == b.shape and a.tobytes() == b.tobytes()


PER_ID_COLUMNS = ("soa__lon", "soa__lat", "soa__z", "soa__elem", "soa__kelp_status", "soa__failure_reason", "soa__state")
SLOT_FREE = 0


def occupied(d: dict) -> np.ndarray:
    return np.nonzero(d["soa__slot_state"] != SLOT_FREE)[0]


def dump_problems(got: dict, ref: dict, subsets: dict | None = None) -> tuple[list[str], dict]:
    """Per particle_id comparison of the SoA columns over the occupied slots (counts per subset and column), then every member of the
    dump bit for bit (slot order included). Returns (problems, counts {subset: {column: n}})."""
    problems, counts = [], {}
    if sorted(got) != sorted(ref):
        problems.append(f"dump members differ: only got {sorted(set(got) - set(ref))}, only ref {sorted(set(ref) - set(got))}")
    og, orf = occupied(got), occupied(ref)
    ig, ir = got["soa__particle_id"][og], ref["soa__particle_id"][orf]
    sg, sr = np.argsort(ig, kind="stable"), np.argsort(ir, kind="stable")
    if len(ig) != len(ir) or not np.array_equal(ig[sg], ir[sr]):
        problems.append(f"occupied particle ids differ ({len(ig)} vs {len(ir)})")
    else:
        ids = ig[sg]
        for name, sel in (subsets or {"all": ids}).items():
            pos = np.searchsorted(ids, sel)
            ok = (pos < len(ids))
            pos = pos[ok]
            counts[name] = {}
            for c in PER_ID_COLUMNS:
                counts[name][c] = n_bits(got[c][og][sg][pos], ref[c][orf][sr][pos])
    for k in sorted(set(got) & set(ref)):
        if k in DIAGNOSTIC_MEMBERS:                  # the `builds` member is held to the lookahead rule, see builds_problems (D-281 F1)
            continue
        if not same_bytes(got[k], ref[k]):
            problems.append(f"member {k} differs")
    return problems, counts


#: Diagnostic members of the step dumps, out of the bit-identity of reruns and of the comparison with F-OFF (VG5a (b), D-281 F1).
DIAGNOSTIC_MEMBERS = ("builds",)


def builds_problems(got: dict, ref: dict) -> list[str]:
    """VG5a (b) / D-281 F1: the diagnostic `builds` member (a JSON string, record -> build count) is held to RT8's rule: the two dumps
    carry the same records with the same counts, except that ONE trailing lookahead record (the highest record number, RT3) may be
    present in one and absent in the other."""
    if ("builds" in got) != ("builds" in ref):
        return ["builds member present in only one of the dumps"]
    if "builds" not in got:
        return []
    g, r = json.loads(str(got["builds"])), json.loads(str(ref["builds"]))
    union = set(g) | set(r)
    diff = set(g) ^ set(r)
    out = []
    if len(diff) > 1 or (diff and max(union, key=int) not in diff):
        out.append(f"builds records differ by more than one trailing lookahead record: {sorted(diff, key=int)}")
    out += [f"builds[{k}] {g[k]} vs {r[k]}" for k in sorted(set(g) & set(r), key=int) if g[k] != r[k]]
    return out


def f1_rule_problems() -> list[str]:
    """The F1 comparators tested on planted cases (a test of the test): returns the cases they get wrong."""
    bad = []
    base = {"launch_kernel_names_in_order_of_first_launch": ["a", "_w_record_kernel", "_kelp_step_kernel"],
            "launch_counts_by_kernel": {"a": 3, "_w_record_kernel": 3, "_kelp_step_kernel": 72}}

    def variant(**counts):
        v = json.loads(json.dumps(base))
        v["launch_counts_by_kernel"].update(counts)
        return v

    for counts, ok in (({}, True), ({"_w_record_kernel": 2}, True), ({"_w_record_kernel": 4}, True), ({"_w_record_kernel": 1}, False),
                       ({"_w_record_kernel": 5}, False), ({"_kelp_step_kernel": 71}, False), ({"a": 4}, False)):
        if bool(not launch_problems(variant(**counts), base)) != ok:
            bad.append(f"launch counts {counts}: expected {'accepted' if ok else 'refused'}")
    names = variant()
    names["launch_kernel_names_in_order_of_first_launch"] = ["_w_record_kernel", "a", "_kelp_step_kernel"]
    if not launch_problems(names, base):
        bad.append("a different kernel order must be refused")
    mk = lambda d: {"builds": json.dumps(d)}                       # noqa: E731
    for g, r, ok in (({"0": 1, "1": 1, "2": 1}, {"0": 1, "1": 1, "2": 1}, True), ({"0": 1, "1": 1}, {"0": 1, "1": 1, "2": 1}, True),
                     ({"0": 1, "1": 1, "2": 1}, {"0": 1, "1": 1}, True), ({"0": 1, "2": 1}, {"0": 1, "1": 1, "2": 1}, False),
                     ({"0": 1}, {"0": 1, "1": 1, "2": 1}, False), ({"0": 1, "1": 2}, {"0": 1, "1": 1}, False)):
        if bool(not builds_problems(mk(g), mk(r))) != ok:
            bad.append(f"builds {g} vs {r}: expected {'accepted' if ok else 'refused'}")
    a = {"builds": np.array("{}"), "x": np.array([1, 2])}
    b = {"builds": np.array('{"0": 1}'), "x": np.array([1, 2])}
    if dump_bits_only_builds_differ(a, b):
        bad.append("a differing builds member must not count in the bitwise dump comparison")
    return bad


def dump_bits_only_builds_differ(a: dict, b: dict) -> list[str]:
    """Members other than the diagnostic ones that differ bit for bit (helper of the test of the test)."""
    return [k for k in sorted(set(a) & set(b)) if k not in DIAGNOSTIC_MEMBERS and not same_bytes(a[k], b[k])]


def launch_problems(got: dict, ref: dict) -> list[str]:
    """VG5a (b) / D-281 F1 on one segment's info record (GPU): kernel names (in order of first launch) exact; the launch counts of
    `_kelp_step_kernel` and `_soa_scatter_kernel` exact; `_w_record_kernel` equal to F-OFF's or differing by exactly 1 (RT8's
    trailing lookahead record)."""
    out = []
    gn, rn = got.get("launch_kernel_names_in_order_of_first_launch"), ref.get("launch_kernel_names_in_order_of_first_launch")
    if gn != rn:
        out.append(f"kernel names {gn} vs F-OFF {rn}")
    gc, rc = got.get("launch_counts_by_kernel") or {}, ref.get("launch_counts_by_kernel") or {}
    if sorted(gc) != sorted(rc):
        out.append(f"launched kernels {sorted(gc)} vs F-OFF {sorted(rc)}")
    for k in sorted(set(gc) & set(rc)):
        if k == "_w_record_kernel":
            if abs(int(gc[k]) - int(rc[k])) > 1:
                out.append(f"{k}: {gc[k]} launches vs F-OFF {rc[k]} (allowed: equal or one trailing lookahead record)")
        elif gc[k] != rc[k]:
            out.append(f"{k}: {gc[k]} launches vs F-OFF {rc[k]} (exact)")
    return out


def n_bits(a, b) -> int:
    """Bit-pattern comparison (NaN payloads included: same build vs same build, nan_rule of biology_off_identity)."""
    a, b = np.asarray(a), np.asarray(b)
    if a.shape != b.shape or a.dtype != b.dtype:
        return max(a.size, b.size) + 1
    return int((np.ascontiguousarray(a).view(np.uint8).reshape(len(a), -1) != np.ascontiguousarray(b).view(np.uint8).reshape(len(b), -1)).any(axis=1).sum()) if a.size else 0


def parquet_problems(got: Path, ref: Path) -> list[str]:
    """Output schema (names, types, field metadata, schema metadata except parcels_fork_commit), row order and every value."""
    import pyarrow.parquet as pq
    tg, tr = pq.read_table(str(got)), pq.read_table(str(ref))
    out = []
    if tg.schema.names != tr.schema.names or [str(t) for t in tg.schema.types] != [str(t) for t in tr.schema.types]:
        out.append(f"schema names / types differ: {tg.schema.names} {tg.schema.types} vs {tr.schema.names} {tr.schema.types}")
    for f in tr.schema:
        if f.name in tg.schema.names and tg.schema.field(f.name).metadata != f.metadata:
            out.append(f"field metadata of {f.name} differs")
    mg = {k: v for k, v in (tg.schema.metadata or {}).items() if k != b"parcels_fork_commit"}
    mr = {k: v for k, v in (tr.schema.metadata or {}).items() if k != b"parcels_fork_commit"}
    if mg != mr:
        out.append(f"schema metadata differs (except parcels_fork_commit): keys {sorted(set(mg) ^ set(mr))}, "
                   f"values {[k for k in mr if k in mg and mg[k] != mr[k]]}")
    if b"kelp_biology" in (tg.schema.metadata or {}):
        out.append("schema metadata holds a kelp_biology key (BS14 (3))")
    if any(n.startswith("bio_") for n in tg.schema.names):
        out.append("an output column bio_* exists (BS14 (3))")
    if tg.num_rows != tr.num_rows:
        out.append(f"rows {tg.num_rows} vs {tr.num_rows}")
    else:
        for name in tr.schema.names:
            if name in tg.schema.names and not same_bytes(tg[name].to_numpy(), tr[name].to_numpy()):
                out.append(f"column {name} differs")
    return out


def status_values_in_output(path: Path) -> set:
    import pyarrow.parquet as pq
    return set(int(v) for v in np.unique(pq.read_table(str(path))["kelp_status"].to_numpy()))


def checkpoint_problems(got: Path, ref: Path) -> list[str]:
    """Member names and values; `meta` compared as parsed JSON without created_utc and parcels_fork_commit when it parses."""
    g, r = load_npz(got), load_npz(ref)
    out = []
    if sorted(g) != sorted(r):
        out.append(f"checkpoint members differ: only got {sorted(set(g) - set(r))}, only ref {sorted(set(r) - set(g))}")
    if any(k.startswith("bio__") for k in g):
        out.append("a bio__ checkpoint member exists (BS14 (4))")
    for k in sorted(set(g) & set(r)):
        if k == "meta":
            try:
                mg, mr = json.loads(str(g[k])), json.loads(str(r[k]))
                for d in (mg, mr):
                    d.pop("created_utc", None)
                    d.pop("parcels_fork_commit", None)
                if mg != mr:
                    out.append("meta differs (except created_utc, parcels_fork_commit)")
            except ValueError:
                out.append("meta is not JSON: not compared")
        elif not same_bytes(g[k], r[k]):
            out.append(f"member {k} differs")
    return out


_RESUMED_RE = re.compile(r"^(KELP path: resumed from checkpoint ).+?( at step \d+ device=.*)$")


def norm_info_line(line: str) -> str:
    """D-291 P6 (MERGE_SPEC v1.99 BS14, P6.G6.10): only the checkpoint <path> of
    'KELP path: resumed from checkpoint <path> at step <step_next> device=<d>' is ignored; all else exact."""
    m = _RESUMED_RE.match(line)
    return f"{m.group(1)}<path>{m.group(2)}" if m else line


def info_problems(got: dict, ref: dict, device: str) -> list[str]:
    out = []
    for key in ("KELP path:", "KELP device plan:"):
        lg = [norm_info_line(x) for x in got["log_lines"] if x.startswith(key)]
        lr = [norm_info_line(x) for x in ref["log_lines"] if x.startswith(key)]
        if (key == "KELP path:" or device == "cuda") and lg != lr:
            out.append(f"INFO line '{key}' differs: {lg} vs {lr}")
    if any("KELP biology" in x for x in got["log_lines"]):
        out.append("an INFO line 'KELP biology' appears in a biology-off run")
    if device == "cuda":
        for k, v in got["plan"].items():
            if ref["plan"].get(k) != v and k != "device_free_bytes":
                out.append(f"plan[{k}]: {v} vs F-OFF {ref['plan'].get(k)}")
        out += launch_problems(got, ref)             # D-281 F1: `_w_record_kernel` up to one trailing lookahead record, the rest exact
    if not got.get("biology_state_is_none", False) or not got.get("biology_settings_is_none", False):
        out.append("a biology object exists in a biology-off set (BS14 (3))")
    return out


# ---------------------------------------------------------------------------------------------- TS4 constant check helper
def no_water_rows(pop: Pop, sel: np.ndarray) -> np.ndarray:
    """Boolean over `sel`: the larva's end element has no water cell (nlev_e = 0, a dry-ring element) or there is no element (-1)."""
    sm, m, ej, nlev_e = _element_arrays()
    e = pop.elem[sel]
    return np.where(e >= 0, nlev_e[np.maximum(e, 0)] == 0, True)


def ts4_constant_bad(p_bsoa_temperature: np.ndarray, rows_no_water: np.ndarray, sel: np.ndarray) -> int:
    """Count of no-water larvae whose stored float32 bio_temperature is not exactly the constant 0x7FC00000 (TS4, BS8 (4))."""
    v = np.ascontiguousarray(p_bsoa_temperature[sel][rows_no_water]).view(np.uint32)
    return int((v != 0x7FC00000).sum())


# ---------------------------------------------------------------------------------------------- F-PROTO (G6.7)
def proto_problems() -> list[str]:
    """What is missing of F-PROTO (made at BUILD task 6 after the human defines Exp A/B, OPEN-P6-17); [] when complete. Assumed layout
    (to be matched or amended by that task): <PROTO_ROOT>/release.npz (lon, lat, z, t_release_s in id order, M31), scenario.json
    (steps, dt, biology: the [biology] table as BC1 keys, file_times_s of the M31 records, date_utc of the clock origin; and, read
    by the children and the capture driver (P6-T2x): forcing_stem, mesh_path, lifetime_s, output_interval_s), PROVENANCE.json."""
    out = []
    for f in ("release.npz", "scenario.json", "PROVENANCE.json"):
        if not (PROTO_ROOT / f).is_file():
            out.append(f"{PROTO_ROOT / f} missing")
    return out


def proto_scenario() -> dict:
    return json.loads((PROTO_ROOT / "scenario.json").read_text())


def proto_biology_json(dst: Path) -> Path:
    sc = proto_scenario()
    dst.write_text(json.dumps(sc["biology"]))
    return dst


# ---------------------------------------------------------------------------------------------- run path (P6-T2q)
# Added by P6-T2q: the GPU RUN PATH (ParticleSet.execute, PARCELS_KELP_DEVICE=cuda) for the sun table (SN2) and for Kz
# (RW4, KZ7). No assert here. Observation: `device_step` of parcels.gpu.cuda.interfaces is wrapped for the length of one
# run so that the step's BiologyLaunch (IF3, IF5 (2): its tables, scalars, Kz slots) is read and its test capture field
# `BiologyLaunch.capture` (VG7) is set; the run path's own arguments are otherwise passed on unchanged.
import contextlib                                                    # noqa: E402

RUN_PATH_N = 300
WC = {"w_source": "continuity", "w_surface": "fixw"}                 # Wc (WB1, WB2, WD5): written explicitly by every run


def host(a) -> np.ndarray:
    """A host copy of a device array (the caller synchronises the context first)."""
    return np.array(a.copy_to_host())


def run_path_release(n: int = RUN_PATH_N) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(lon, lat, z) of the first n rows of the G2.1 release set, z replaced by a seeded uniform depth in [0, 40] m."""
    rel = p2lib.release_set()[:n]
    z = np.random.default_rng(20131001).uniform(0.0, 40.0, len(rel))
    return np.array(rel[:, 0], np.float64), np.array(rel[:, 1], np.float64), z


def write_release(path: Path) -> Path:
    lon, lat, z = run_path_release()
    np.savez(str(path), lon=lon, lat=lat, z=z, t_release_s=np.zeros(len(lon)))
    return path


@contextlib.contextmanager
def captured_steps(inspect_step=None):
    """Yields a list that receives one dict per biology step launched while the block is active: the captured pre-B state of
    the evaluated slots (VG7), the GPU's post-step columns of the same slots, the launch's scalars and constants, and what
    `inspect_step(launch, scalars)` returns (read after the step)."""
    import parcels.gpu.cuda.bio.interfaces as gbi
    import parcels.gpu.cuda.interfaces as ci
    from numba import cuda

    real = ci.device_step
    records, cache = [], {}

    def wrapped(dsoa, *args, **kwargs):
        launch = kwargs.get("bio_hook")
        if not isinstance(launch, gbi.BiologyLaunch):
            return real(dsoa, *args, **kwargs)
        capacity = int(dsoa.z.shape[0])
        if "cap" not in cache:
            cache["cap"] = gbi.allocate_bio_capture(capacity, np.float32)
        cap = cache["cap"]
        cap.status_before.copy_to_device(np.zeros(capacity, np.int8))
        previous, launch.capture = launch.capture, cap
        try:
            out = real(dsoa, *args, **kwargs)
        finally:
            launch.capture = previous
        cuda.synchronize()
        rows = np.nonzero(host(cap.status_before) == ALIVE)[0]
        c = {"scalars": launch.scalars, "constants": launch.constants, "particle_id": host(dsoa.particle_id)[rows]}
        for k in ("lon", "lat", "z", "status_before", "status_after", "reason_after", "elem_end"):
            c[k] = host(getattr(cap, k))[rows]
        for k in BIO_COLUMNS:
            c[f"pre_{k}"] = host(getattr(cap.biology, k))[rows]
            c[f"post_{k}"] = host(getattr(launch.biology, k))[rows]
        c["post_z"], c["post_status"], c["post_reason"] = (host(dsoa.z)[rows], host(dsoa.kelp_status)[rows],
                                                           host(dsoa.failure_reason)[rows])
        if inspect_step is not None:
            c.update(inspect_step(launch, launch.scalars))
        records.append(c)
        return out

    ci.device_step = wrapped
    try:
        yield records
    finally:
        ci.device_step = real


def execute_gpu(fieldset, config: Path, steps: int) -> None:
    """`steps` steps of DT of a new set of the run-path release on the GPU build (ParticleSet.execute)."""
    import parcels
    import parcels.kelp.run.interfaces as ri

    lon, lat, z = run_path_release()
    saved = {k: os.environ.get(k) for k in ("PARCELS_KELP_DEVICE", "PARCELS_KELP_CAPACITY")}
    os.environ["PARCELS_KELP_DEVICE"] = "cuda"
    os.environ.pop("PARCELS_KELP_CAPACITY", None)
    try:
        pset = parcels.ParticleSet(fieldset=fieldset, x=lon, y=lat, z=z, t=np.zeros(len(lon), "timedelta64[s]"))
        with p2lib.kelp_env(config=config):
            pset.execute([ri.AdvectionRK4_3D_KELP], dt=DT, runtime=steps * DT, verbose_progress=False)
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def replay_step(c: dict, tracer_a, tracer_b, kz_a, kz_b, nsub, sun) -> tuple[dict, int]:
    """The CPU twin on one captured step (VG7's replay rule): ({column: mismatching rows}, number of rows)."""
    bsoa = bi.BiologySoA(**{k: np.array(c[f"pre_{k}"]) for k in BIO_COLUMNS})
    every = np.arange(len(c["particle_id"]), dtype=np.int64)
    al = every[(c["status_before"] == ALIVE) & (c["status_after"] == ALIVE)]
    zc, sc, rc = bi.bio_apply(BL.smesh(), bsoa, al, c["particle_id"][al], c["lon"][al], c["lat"][al], c["z"][al],
                              c["status_after"][al], c["reason_after"][al], tracer_a, tracer_b, kz_a, kz_b, nsub, sun,
                              c["constants"], c["scalars"], elem_end=c["elem_end"][al])
    bi.bio_record_exit(bsoa, every, c["status_before"], c["status_after"])
    z, st, rs = c["z"].copy(), c["status_after"].copy(), c["reason_after"].copy()
    z[al], st[al], rs[al] = zc, sc, rc
    cols = {"z": (z, c["post_z"]), "kelp_status": (st, c["post_status"]), "failure_reason": (rs, c["post_reason"])}
    for k in BIO_COLUMNS:
        cols[k] = (np.asarray(getattr(bsoa, k)), c[f"post_{k}"])
    return {k: n_mismatch(a, b) for k, (a, b) in cols.items()}, len(every)


RESUME_COLUMNS = ("soa__lon", "soa__lat", "soa__z", "soa__elem", "soa__kelp_status", "soa__failure_reason", "soa__state",
                  "bio__bio_stage", "bio__bio_cause", "bio__bio_age_steps", "bio__bio_stage_steps", "bio__bio_length",
                  "bio__bio_out_steps", "bio__bio_temperature")


def by_id(d: dict) -> dict:
    occ = occupied(d)
    pid = d["soa__particle_id"][occ]
    order = np.argsort(pid, kind="stable")
    out = {c: d[c][occ][order] for c in RESUME_COLUMNS}
    out["particle_id"] = pid[order]
    return out


def run_path_children(out: Path, table: dict, total: int, checkpoint: int) -> dict:
    """GPU run path in child processes (scripts/run_child.py: Wc config plus the [biology] table): A = steps 0 - total,
    B = 0 - checkpoint with a checkpoint, C = a new process resumes checkpoint - total. {tag: CompletedProcess}."""
    bj = out / "biology.json"
    bj.write_text(json.dumps(table))
    common = ["--device", "cuda", "--out", out, "--biology-json", bj, "--release", write_release(out / "release.npz")]
    runs = {"A": ["--from-step", 0, "--to-step", total],
            "B": ["--from-step", 0, "--to-step", checkpoint, "--ckpt-out", out / "B_ckpt.npz"],
            "C": ["--from-step", checkpoint, "--to-step", total, "--ckpt-in", out / "B_ckpt.npz"]}
    res = {}
    for tag, extra in runs.items():
        res[tag] = run_child(common + ["--tag", tag] + extra)
        if res[tag].returncode != 0:
            break
    return res


def children_problems(res: dict) -> str:
    """'' if every segment A, B, C ran; else the tail of the first that failed."""
    for tag, p in res.items():
        if p.returncode != 0:
            return f"segment {tag}: {child_tail(p)}"
    return "" if list(res) == ["A", "B", "C"] else f"segments run: {list(res)}"


def child_info(out: Path, tag: str) -> dict:
    return json.loads((out / f"{tag}_info.json").read_text())
