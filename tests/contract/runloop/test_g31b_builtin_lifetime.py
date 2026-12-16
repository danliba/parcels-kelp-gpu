"""P5b G3.1b built-in lifetime, CPU build (tolerances.yaml P5b.G3.1b lifetime_config, retirement_step, cpu_identity, cpu_restart; MERGE_SPEC v1.79 BL1-BL4, BL6-BL8,
BL10; v1.25 C2 / C6; v1.34 CK7 / CK13). Written from the contract and the public interfaces only (P5-T4k).

`lifetime_s` is given ONLY as a key of a run config (a TOML file named by PARCELS_KELP_CONFIG, or `resolve_run_config`'s mapping), never as a `KelpRunConfig`
constructor argument; the field is read with `getattr` so that a build without it fails an assertion (or the refusal of the unknown key, C2), never an import.

  lifetime_config  BL1 / BL7 / BL8: None when absent, 2505600 -> 2505600.0, a TOML file, the refusals naming lifetime_s and the value, the C6 line, the
                   checkpoint meta config, a checkpoint without the key resumes with None, resume keeps the saved value under a config file without it
  retirement_step  BL2: the K_T table (the reference rule written here, a direct loop) and, per particle_id in scenarios A..F, the step after which its slot is
                   RETIRED == r + K_T - 1 and equal to the reference run's; short runs show K_T = 1 (T = 1200, 600, 1e-300 s) and 72 (T = 86400 s)
  cpu_identity     BL10 (1)-(6): X (built-in) against Y (Variable age + LifetimeRef(T) after the KELP kernel), scenarios A, B, C, D, E, F1, F2 (_bl.py); capacity
                   C_min - 1 in A: both runs raise the same SL5 ValueError at the same step
  cpu_restart      BL7, BL10 (7): A, checkpoints at the end of steps 142 and 143, each resumed in a new process (orchestra/bin/run, tests/contract/runloop/
                   scripts/bl_driver.py) to day 6: CK13 (1)-(4) against the unbroken X, and the resumed Y against the resumed X in (1)-(5)

Exact: abs 0, rel 0, NaN by bit pattern. The scenario runs are long (432 steps of 650 particles per run, two runs per scenario).
"""
import json
import math
import subprocess
from pathlib import Path

import numpy as np
import pytest

import _bl
import _rl
import p0lib
import p2lib
import parcels
import parcels.kelp.io.interfaces as kio
import parcels.kelp.run.interfaces as ri

MESH = str(p2lib.PERU_MESH)
CFG_ENV = "PARCELS_KELP_CONFIG"
MISSING = object()
T_LIFE = 86400.0


def lifetime_of(cfg):
    """KelpRunConfig.lifetime_s read without relying on the field existing at import time (BL1: appended, default None)."""
    return getattr(cfg, "lifetime_s", MISSING)


def check_exact_entries():
    import yaml
    t = yaml.safe_load((p2lib.REPO / "orchestra" / "contracts" / "tolerances.yaml").read_text())["P5b"]["G3.1b"]
    bad = []
    for name in ("retirement_step", "cpu_identity", "cpu_restart"):
        e = t[name]
        if e.get("abs") != 0 or e.get("rel") != 0 or e.get("exact_expected") is not True:
            bad.append(f"{name}: abs {e.get('abs')!r}, rel {e.get('rel')!r}, exact_expected {e.get('exact_expected')!r}")
    return bad


# ---------------------------------------------------------------------------------------------- lifetime_config: the resolver (BL1)
def test_lifetime_s_absent_resolves_to_none():
    cfg = ri.resolve_run_config({"mesh_path": MESH})
    got = lifetime_of(cfg)
    assert got is None, f"KelpRunConfig.lifetime_s with the key absent: {'the field does not exist' if got is MISSING else repr(got)} (BL1: None, the built-in lifetime off)"
    cfg2 = ri.resolve_run_config({"mesh_path": MESH, "lifetime_s": None})
    assert lifetime_of(cfg2) is None
    assert cfg2.mesh_path == MESH and (str(cfg2.w_source.value), str(cfg2.w_surface.value), cfg2.on_exhausted) == ("continuity", "fixw", "stop")


@pytest.mark.parametrize("given,expected", [(2505600, 2505600.0), (2505600.0, 2505600.0), (8640000.0, 8640000.0), (1e-300, 1e-300), (172800.5, 172800.5),
                                            (2.0 ** 52, 2.0 ** 52), (2 ** 52, 2.0 ** 52)],
                         ids=["int", "float", "100d", "tiny", "half-second", "2^52-float", "2^52-int"])
def test_lifetime_s_accepted_values_are_floats(given, expected):
    cfg = ri.resolve_run_config({"mesh_path": MESH, "lifetime_s": given})
    got = lifetime_of(cfg)
    assert got is not MISSING and type(got) is float and got == expected, f"lifetime_s {given!r} -> {got!r} (BL1: float(value))"


REFUSED = [(0, "0"), (0.0, "0.0"), (-1.0, "-1.0"), (float("nan"), "nan"), (float("inf"), "inf"), (float("-inf"), "-inf"), (True, "True"), (False, "False"),
           ("29d", "29d"), ([86400.0], "86400.0"), (2.0 ** 52 + 2.0, None), (2 ** 52 + 2, str(2 ** 52 + 2))]


def value_texts(v, hint):
    """Texts under which the message may name the value (str, repr and the hint)."""
    return {str(v), repr(v)} | ({hint} if hint else set())


@pytest.mark.parametrize("value,hint", REFUSED, ids=["0", "0.0", "-1.0", "nan", "inf", "-inf", "True", "False", "29d", "list", "2^52+2.0", "2^52+2-int"])
def test_lifetime_s_refusals_name_the_key_and_the_value(value, hint):
    with pytest.raises(ValueError) as ei:
        ri.resolve_run_config({"mesh_path": MESH, "lifetime_s": value})
    msg = str(ei.value)
    assert "lifetime_s" in msg, f"the refusal must name lifetime_s: {msg}"
    assert "unknown key" not in msg, f"lifetime_s is a known key (C2); it is refused for its VALUE: {msg}"
    assert any(t in msg for t in value_texts(value, hint)), f"the refusal must name the value {value!r}: {msg}"


def test_lifetime_s_boundaries_2_pow_52_accepted_and_the_other_keys_keep_their_refusals():
    ok = ri.resolve_run_config({"mesh_path": MESH, "lifetime_s": 2.0 ** 52})
    assert lifetime_of(ok) == 2.0 ** 52
    with pytest.raises(ValueError) as ei:
        ri.resolve_run_config({"mesh_path": MESH, "lifetime_s": 86400.0, "w_surfce": "fixw"})
    assert "w_surfce" in str(ei.value), "an unknown key is still refused naming it, next to a valid lifetime_s"
    with pytest.raises(ValueError) as ei:
        ri.resolve_run_config({"lifetime_s": 86400.0})
    assert "mesh_path" in str(ei.value)


# ---------------------------------------------------------------------------------------------- lifetime_config: load_run_config from a TOML file (BL1)
def test_lifetime_s_from_a_toml_file(tmp_path):
    f = _bl.write_cfg(tmp_path / "a.toml", lifetime=8640000.0)
    cfg = ri.load_run_config(environ={CFG_ENV: str(f)})
    assert lifetime_of(cfg) == 8640000.0 and type(lifetime_of(cfg)) is float, lifetime_of(cfg)
    assert cfg.mesh_path == MESH
    g = _bl.write_cfg(tmp_path / "b.toml", lifetime=2505600)                       # a TOML integer
    cfg = ri.load_run_config(environ={CFG_ENV: str(g)})
    assert lifetime_of(cfg) == 2505600.0 and type(lifetime_of(cfg)) is float, lifetime_of(cfg)
    h = _bl.write_cfg(tmp_path / "c.toml")                                          # no key
    assert lifetime_of(ri.load_run_config(environ={CFG_ENV: str(h)})) is None


TOML_REFUSED = [("0", "0"), ("-1.0", "-1.0"), ("nan", "nan"), ("inf", "inf"), ("-inf", "inf"), ("true", "True"), ('"29d"', "29d"), ("[86400.0]", "86400.0"),
                ("4503599627370498.0", None)]


@pytest.mark.parametrize("raw,hint", TOML_REFUSED, ids=["0", "-1.0", "nan", "inf", "-inf", "true", "29d", "list", "2^52+2"])
def test_lifetime_s_toml_refusals_name_the_key_and_the_value(tmp_path, raw, hint):
    f = _bl.write_cfg(tmp_path / "bad.toml", raw=raw)
    with pytest.raises(ValueError) as ei:
        ri.load_run_config(environ={CFG_ENV: str(f)})
    msg = str(ei.value)
    assert "lifetime_s" in msg and "unknown key" not in msg, msg
    assert any(t in msg for t in ({hint, raw} if hint else {raw, "4503599627370498", "4.503599627370498e+15"})), f"the value {raw} is not named: {msg}"


# ---------------------------------------------------------------------------------------------- lifetime_config: the C6 line (BL8) and the checkpoint (BL7)
def short_run(cfg_path, steps=3, capacity=None, particles=10):
    """`steps` steps of 1200 s of `particles` particles on W10 (the stock set class), the config file named by PARCELS_KELP_CONFIG; -> (pset, [INFO lines])."""
    rel = p2lib.release_set()[:particles]
    pset = p2lib.make_pset(p2lib.shared_fieldset(), rel[:, 0], rel[:, 1], rel[:, 2])
    with p2lib.kelp_env(config=cfg_path), _rl.capacity_env(capacity), p2lib.capture_logs() as lines:
        p2lib.execute(pset, [ri.AdvectionRK4_3D_KELP], steps)
    return pset, [ln for ln in lines]


def c6(lines):
    cand = [ln.rstrip() for ln in lines if "mesh_path=" in ln and "w_source=" in ln]
    assert cand, f"no C6 INFO line in {lines}"
    return cand[-1]


def test_c6_line_unchanged_without_the_key_and_ending_with_lifetime_s_with_it(tmp_path):
    _, plain = short_run(_bl.write_cfg(tmp_path / "plain.toml"), steps=1)
    base = c6(plain)
    assert "lifetime_s" not in base and base.split()[-1].startswith("output_mode="), f"without the key the line ends with output_mode=: {base}"
    _, with_key = short_run(_bl.write_cfg(tmp_path / "key.toml", lifetime=2505600), steps=1)
    line = c6(with_key)
    tokens = line.split()
    assert tokens[-1].startswith("lifetime_s="), f"with the key the line ends with ' lifetime_s=<value>': {line}"
    assert float(tokens[-1].split("=", 1)[1]) == 2505600.0, line
    assert line.rsplit(" lifetime_s=", 1)[0] == base, f"the fields before lifetime_s must be unchanged:\n{line}\n{base}"


def meta_config(path):
    return kio.read_checkpoint(path).meta["config"]


def test_checkpoint_meta_config_holds_lifetime_s_only_when_set_and_resume_keeps_it(tmp_path):
    key_cfg = _bl.write_cfg(tmp_path / "key.toml", lifetime=T_LIFE)
    no_cfg = _bl.write_cfg(tmp_path / "nokey.toml")
    pset, _ = short_run(key_cfg, steps=3)
    path = Path(kio.write_checkpoint(pset, tmp_path / "with.npz"))
    cfg = meta_config(path)
    assert cfg.get("lifetime_s") == T_LIFE and type(cfg.get("lifetime_s")) is float, f"meta config {cfg}: lifetime_s must be the float {T_LIFE} (CK7 / BL7)"
    plain, _ = short_run(no_cfg, steps=3)
    plain_path = Path(kio.write_checkpoint(plain, tmp_path / "without.npz"))
    assert "lifetime_s" not in meta_config(plain_path), "with the lifetime off the meta config is unchanged (the key absent, BL7 / BL8)"
    # a pre-change checkpoint (without the key) resumes with lifetime_s None, also under a config file that sets it
    with p2lib.kelp_env(config=key_cfg):
        r0 = kio.resume_from_checkpoint(p2lib.shared_fieldset(), parcels.Particle, plain_path)
    assert lifetime_of(ri.kelp_run_config(r0)) is None, "a checkpoint without the key resumes with lifetime_s None (the environment is not read, CK7)"
    # resume under a config file WITHOUT the key keeps the saved value
    with p2lib.kelp_env(config=no_cfg):
        r1 = kio.resume_from_checkpoint(p2lib.shared_fieldset(), parcels.Particle, path)
    assert lifetime_of(ri.kelp_run_config(r1)) == T_LIFE, "resume uses the saved lifetime_s (BL7)"
    with p2lib.kelp_env(config=no_cfg), p2lib.capture_logs() as lines:
        p2lib.execute(r1, [ri.AdvectionRK4_3D_KELP], 1)
    line = c6(lines)
    assert line.split()[-1] == f"lifetime_s={T_LIFE}", f"the resumed set's C6 line carries the saved lifetime_s: {line}"


# ---------------------------------------------------------------------------------------------- the scenario runs (X and Y, in this process)
@_bl.cached
def runs(name: str):
    """(X, Y) of scenario `name`: whole unbroken runs in this process; each {"records", "error"} (the set is not kept)."""
    sc = _bl.scenario(name)
    out = _rl.scratch(f"bl_{name}")
    rx = _bl.run_scenario(p2lib.shared_fieldset(), sc, "builtin", out)
    ry = _bl.run_scenario(p2lib.shared_fieldset(), sc, "reference", out)
    return ({k: v for k, v in rx.items() if k != "pset"}, {k: v for k, v in ry.items() if k != "pset"})


def _synthetic(ulp=False, late=False, row=False, nan_bits=0x7FF8000000000000, warn=None):
    """Two-boundary synthetic run in the records format of _bl.run_plan (6 slots, one output row group per boundary)."""
    n = 6
    recs = []
    for b in (1, 2):
        lon = np.linspace(0.0, 1.0, n)
        x = np.linspace(0.0, 1.0, n)
        x[0] = np.frombuffer(np.uint64(nan_bits).tobytes(), np.float64)[0]
        state = np.full(n, 2, np.uint8)
        if b == 2 or late:
            state[1:3] = 3
        if ulp and b == 1:
            lon[2] = np.nextafter(lon[2], 2.0)
        xr = np.arange(n, dtype=np.float32)
        if row and b == 2:
            xr[4] = np.float32(9.0)
        d = {"soa__particle_id": np.arange(n, dtype=np.int64), "soa__slot_state": state, "soa__t_release": np.zeros(n), "soa__lon": lon,
             "pdata__x": x, "clock_f8": np.array([0.0, 1200.0, 0.0]), "clock_i8": np.array([b, n, n, 72], np.int64), "pdata_order": ["x"]}
        recs.append({"b": b, "dump": d, "ret": None, "rows": [{"x": xr, "particle_id": np.arange(n, dtype=np.int64)}],
                     "schema": [("x", "float"), ("particle_id", "int64")]})
    return {"records": recs, "error": None, "warnings": [("ParticleSetWarning", "w")] if warn is None else warn}


@_bl.cached
def harness_problems():
    """The test of the test: the comparison reports a planted one-ulp change, a changed retirement boundary, a changed output value and a NaN with another
    payload (bit pattern, v1.40 SC6 (3)), and reports nothing for two equal runs (so an empty problem list below means equal, not blind). Pure."""
    problems = []
    if _bl.run_problems(_synthetic(), _synthetic(), "same"):
        problems.append("two equal synthetic runs are reported as different")
    for name, kw in (("ulp", {"ulp": True}), ("retirement boundary", {"late": True}), ("output value", {"row": True}), ("NaN payload", {"nan_bits": 0x7FF8000000000001}),
                     ("warning text", {"warn": [("ParticleSetWarning", "other")]}), ("warning category", {"warn": [("UserWarning", "w")]}),
                     ("missing warning", {"warn": []}), ("extra warning", {"warn": [("ParticleSetWarning", "w")] * 2})):
        if not _bl.run_problems(_synthetic(), _synthetic(**kw), name):
            problems.append(f"a planted {name} change is not reported")
    return problems


def test_the_comparison_is_not_blind_and_the_reference_rule_matches_the_table():
    assert not harness_problems(), harness_problems()
    for (T, a), k in _bl.KT_TABLE:
        assert _bl.first_k(T, a) == k, f"the reference rule gives {_bl.first_k(T, a)} for (T, |dt|) = {(T, a)}, the contract table says {k}"
    s, k = 0.0, 0
    while s < 2505600.5:
        s += 1200.0
        k += 1
    assert k == 2089
    # the whole file asserts on today's stub-free interfaces: the contract's scenarios need the built-in, so the identity and retirement tests below
    # fail where `lifetime_s` is refused as an unknown key (C2)
    X, _ = runs("A")
    assert X["error"] is None


# ---------------------------------------------------------------------------------------------- retirement_step (BL2)
@pytest.mark.parametrize("T,k_t", [(1200.0, 1), (600.0, 1), (1e-300, 1), (86400.0, 72)], ids=["T=1200", "T=600", "T=1e-300", "T=86400"])
def test_retirement_step_short_runs_K_T(tmp_path, T, k_t):
    """Particles released at t = 0 with lifetime_s = T and dt = 1200 s are ACTIVE after step K_T - 2 and RETIRED after step K_T - 1 (BL2: K_T = 1, 1, 1, 72)."""
    assert _bl.first_k(T, 1200.0) == k_t
    cfg = _bl.write_cfg(tmp_path / "t.toml", lifetime=T)
    rel = p2lib.release_set()[:5]
    pset = p2lib.make_pset(p2lib.shared_fieldset(), rel[:, 0], rel[:, 1], rel[:, 2])
    with p2lib.kelp_env(config=cfg), _rl.capacity_env(16):
        if k_t > 1:
            p2lib.execute(pset, [ri.AdvectionRK4_3D_KELP], k_t - 1)
            st = np.asarray(ri.kelp_state(pset).slot_state)
            assert int((st == ri.SlotState.ACTIVE).sum()) == 5 and int((st == ri.SlotState.RETIRED).sum()) == 0, \
                f"T = {T}: after step {k_t - 2} the 5 particles must still be ACTIVE ({np.bincount(st, minlength=4).tolist()})"
            assert len(pset) == 5
        p2lib.execute(pset, [ri.AdvectionRK4_3D_KELP], 1)
        st = np.asarray(ri.kelp_state(pset).slot_state)
    assert int((st == ri.SlotState.RETIRED).sum()) == 5, f"T = {T}: after step {k_t - 1} the 5 particles must be RETIRED ({np.bincount(st, minlength=4).tolist()})"
    assert len(pset) == 0, "the retired particles leave Parcels' set in their retirement step (BL4)"


@pytest.mark.parametrize("name", ["A", "B", "C", "D", "E", "F1", "F2"])
def test_retirement_step_per_particle_id_equals_r_plus_K_T_minus_1_and_the_reference(name):
    sc = _bl.scenario(name)
    X, Y = runs(name)
    assert X["error"] is None and Y["error"] is None
    assert not _bl.expected_retirement_problems(sc, Y["records"]), f"the reference run itself: {_bl.expected_retirement_problems(sc, Y['records'])[:5]}"
    bad = _bl.expected_retirement_problems(sc, X["records"])
    assert not bad, f"scenario {name}: {len(bad)} particles retire at the wrong step, e.g. {bad[:5]}"
    assert _bl.retirement_b(X["records"]) == _bl.retirement_b(Y["records"]), f"scenario {name}: the built-in run retires other ids / steps than the reference"
    seen = _bl.release_by_id(X["records"])
    assert len(seen) == len(_bl.release_steps(sc)), f"{len(seen)} ids seen, {len(_bl.release_steps(sc))} released"
    n_retired = len(_bl.retirement_b(X["records"]))
    assert n_retired > 0, "no particle retired in the run"


# ---------------------------------------------------------------------------------------------- cpu_identity (BL10 (1)-(6))
def facts(name, X):
    """Scenario facts the contract names, read from X's records: -> list of problems."""
    out = []
    recs = X["records"]
    last = recs[-1]["dump"]
    if name in ("A", "B", "E"):
        # id 600 (the F-E S3 particle, leaves the box) and id 601 (the R31 start) are retired at their n_del like ALIVE ones (BL3)
        k_t = _bl.first_k(_bl.scenario(name)["T"], DT_ABS)
        rb = _bl.retirement_b(recs)
        if rb.get(600) != k_t:
            out.append(f"id 600 (OUTSIDE after leaving the box) retires at boundary {rb.get(600)}, expected {k_t}")
        if rb.get(601) != 72 + k_t:
            out.append(f"id 601 (R31 start) retires at boundary {rb.get(601)}, expected {72 + k_t}")
        for r in recs:
            ids = r["dump"]["soa__particle_id"]
            if r["b"] == 72 + 12 and 601 in ids:
                p = int(np.flatnonzero(ids == 601)[0])
                d = r["dump"]
                if not (d["soa__kelp_status"][p] == ri.KelpStatus.OUTSIDE and d["soa__failure_reason"][p] == ri.FailureReason.INTERPOLATION_FAILED
                        and np.isnan(d["soa__lat"][p])):
                    out.append("id 601 is not OUTSIDE (3, 1) with its NaN kept (R31)")
    if name in ("F1",):
        if int((last["soa__slot_state"] == ri.SlotState.ACTIVE).sum()) != 0 or int(last["clock_i8"][0]) != 72:
            out.append(f"F1 must empty the set and stop at step 72: clock {last['clock_i8'].tolist()}")
    return out


DT_ABS = 1200.0


@pytest.mark.parametrize("name", ["A", "B", "C", "D", "E", "F1", "F2"])
def test_cpu_identity_built_in_run_equals_the_reference_run(name, record_property):
    assert not check_exact_entries(), check_exact_entries()
    assert not harness_problems(), harness_problems()
    X, Y = runs(name)
    assert X["error"] is None and Y["error"] is None, (X["error"], Y["error"])
    assert len(X["records"]) == len(_bl.plan(_bl.scenario(name)))
    problems = _bl.run_problems(X, Y, f"scenario {name}")
    record_property("n_boundaries", len(X["records"]))
    assert not problems, "\n".join(problems[:12])
    assert not facts(name, X), facts(name, X)
    # the clocks after the last call are equal and the queue state too (inside run_problems), the set of F1 and the like ended where the reference ended
    assert X["records"][-1]["dump"]["clock_i8"].tolist() == Y["records"][-1]["dump"]["clock_i8"].tolist()


@_bl.cached
def a1_runs():
    sc = _bl.scenario("A1")
    out = _rl.scratch("bl_A1")
    rx = _bl.run_scenario(p2lib.shared_fieldset(), sc, "builtin", out)
    ry = _bl.run_scenario(p2lib.shared_fieldset(), sc, "reference", out)
    return ({k: v for k, v in rx.items() if k != "pset"}, {k: v for k, v in ry.items() if k != "pset"})


def test_cpu_identity_capacity_c_min_minus_one_raises_the_same_sl5_error_at_the_same_step():
    sc = _bl.scenario("A1")
    assert sc["capacity"] == _bl.scenario("A")["capacity"] - 1
    X, Y = runs("A")                                          # control: capacity C_min exactly, neither run raises
    assert X["error"] is None and Y["error"] is None
    rx, ry = a1_runs()
    assert rx["error"] is not None and ry["error"] is not None, "capacity C_min - 1: both runs must raise the SL5 ValueError"
    assert rx["error"]["type"] == "ValueError" and "capacity" in rx["error"]["msg"].lower(), rx["error"]
    problems = _bl.run_problems(rx, ry, "A1")
    assert not problems, "\n".join(problems[:10])


# ---------------------------------------------------------------------------------------------- cpu_restart (BL7, BL10 (7), CK13)
def start_process(args, tag):
    """bl_driver.py through orchestra/bin/run in a new process (never check.py, MP3); PARCELS_KELP_* removed from the environment (the driver sets its own);
    the CPU build. -> (returncode, tail)."""
    p = subprocess.run(_bl.driver_cmd(args), cwd=str(p2lib.REPO), env=_bl.child_env("cpu"), capture_output=True, text=True, timeout=5400)
    last = next((ln.strip() for ln in reversed(p.stderr.splitlines()) if ln.strip()), "")[:300]
    return p.returncode, f"{tag}: rc={p.returncode}, failed with: {last}\n{p.stdout[-1200:]}\n{p.stderr[-2500:]}"


@_bl.cached
def restarted(mode: str, b0: int):
    """BL-A in `mode` (builtin or reference): first segment in a process (to boundary b0, checkpoint), then a NEW process resumes it to day 6.
    -> {"result": the resumed run's {"records", "error"}, "ckpt": path, "meta_config": dict}."""
    out = _rl.scratch(f"bl_restart_{mode}_{b0}")
    ck = out / f"A_{mode}_{b0}.npz"
    rc, tail = start_process(["--out", out / "first", "--mode", mode, "--scenarios", "A", "--to-b", b0, "--ckpt-out", ck], f"first {mode} {b0}")
    assert rc == 0 and ck.exists(), tail
    rc, tail = start_process(["--out", out / "resumed", "--mode", mode, "--scenarios", "A", "--ckpt-in", ck, "--from-b", b0], f"resume {mode} {b0}")
    assert rc == 0, tail
    res = _bl.load_result(out / "resumed" / "result.pkl")
    assert res is not None and "A" in res, tail
    return {"result": res["A"], "ckpt": ck, "meta_config": meta_config(ck)}


@pytest.mark.parametrize("b0", list(_bl.CK_BOUNDARIES), ids=["end-of-step-142", "end-of-step-143"])
def test_cpu_restart_the_built_in_run_continues_bit_identically_in_a_new_process(b0):
    assert not check_exact_entries(), check_exact_entries()
    unbroken, _ = runs("A")
    r = restarted("builtin", b0)
    assert r["meta_config"].get("lifetime_s") == 2 * _bl.DAY, f"the checkpoint's saved config: {r['meta_config']}"
    res = r["result"]
    assert res["error"] is None and res["records"][0]["b"] == b0 and res["records"][-1]["b"] == 432
    problems = _bl.run_problems(unbroken, res, f"CK13 X unbroken vs X resumed at b={b0}", b_min=b0, compare_warnings=False)   # not the same calls
    assert not problems, "\n".join(problems[:12])
    # the resumed run retires the day-0 cohort in step 143 whichever side of the checkpoint it is on (BL7: the schedule is rebuilt from the stored items)
    assert _bl.retirement_b(res["records"])[0] == 144


@pytest.mark.parametrize("b0", list(_bl.CK_BOUNDARIES), ids=["end-of-step-142", "end-of-step-143"])
def test_cpu_restart_the_resumed_reference_run_equals_the_resumed_built_in_run(b0):
    rx = restarted("builtin", b0)["result"]
    ry = restarted("reference", b0)["result"]
    problems = _bl.run_problems(rx, ry, f"BL10 (1)-(5): X resumed vs Y resumed at b={b0}", b_min=b0)
    assert not problems, "\n".join(problems[:12])


# ---------------------------------------------------------------------------------------------- legacy_checkpoint (P5-T4l, D-209 (P3))
FC_CKPT = p0lib.GOLDEN_ROOT / "p5x" / "cpu_ref_fixw" / "resume" / "ck_day5.npz"          # F-C2 (TF9, TF29)
FC_TRAJ = p0lib.GOLDEN_ROOT / "p5x" / "cpu_ref_fixw" / "traj" / "w10_10k.npz"          # F-C2 (TF9, TF29)
N_SEG_AFTER = 30


def _bits(a):
    a = np.ascontiguousarray(a)
    return a.view(f"u{a.dtype.itemsize}") if a.dtype.kind == "f" else a


def test_legacy_checkpoint_f_c_ck_day5_resumes_on_the_cpu_build_equal_to_f_c_and_lifetime_s_is_none(monkeypatch, record_property):
    """P5b.G3.1b legacy_checkpoint: F-C2's ck_day5.npz (written at tag gate-P3, continuity + fixw, before the built-in lifetime) resumed on the CPU build, run to day 10 in segments of
    14400 s, equals F-C2 traj at the 30 four-hour times after day 5, bitwise per particle_id (lon, lat, z, kelp_status, failure_reason; as P5a.G2.1c); then the resumed
    set's lifetime_s is None. The bitwise part is asserted first, the lifetime_s field last."""
    import tempfile
    p2lib.need(FC_CKPT, FC_TRAJ, what="F-C2 resume/ck_day5.npz and traj/w10_10k.npz")
    monkeypatch.delenv("PARCELS_KELP_DEVICE", raising=False)                          # the CPU build
    monkeypatch.delenv("PARCELS_KELP_CAPACITY", raising=False)                        # not read at a resume (CK11)
    assert "lifetime_s" not in kio.read_checkpoint(FC_CKPT).meta["config"], "precondition: the old file's meta config has no lifetime_s"
    with np.load(FC_TRAJ, allow_pickle=False) as z:
        ref = {k: z[k] for k in z.files}
    with tempfile.TemporaryDirectory() as tmp:
        cfg = p2lib.default_config(Path(tmp))
        with p2lib.kelp_env(config=cfg):
            pset = kio.resume_from_checkpoint(p2lib.shared_fieldset(), parcels.Particle, str(FC_CKPT))
            step_next = kio.kelp_run_clock(pset).step_next
            per_seg = int(round(p2lib.SEGMENT_S / p2lib.DT))
            assert step_next % per_seg == 0
            rows = list(range(step_next // per_seg + 1, step_next // per_seg + 1 + N_SEG_AFTER))
            got = {}
            for seg in rows:
                pset.execute([ri.AdvectionRK4_3D_KELP], dt=p2lib.DT, runtime=p2lib.SEGMENT_S, verbose_progress=False)
                soa = ri.kelp_state(pset)
                live = np.nonzero(soa.particle_id >= 0)[0]
                order = live[np.argsort(soa.particle_id[live], kind="stable")]
                got[seg] = {c: np.array(getattr(soa, c)[order]) for c in ("particle_id", "lon", "lat", "z", "kelp_status", "failure_reason")}
            lifetime = lifetime_of(ri.kelp_run_config(pset))
    assert rows[-1] == len(ref["time"]) - 1 and len(rows) == N_SEG_AFTER
    bad, nbit = [], {}
    for seg in rows:
        t = float(ref["time"][seg])
        assert t == (seg) * p2lib.SEGMENT_S, f"F-C2 row {seg} is at t = {t}"
        assert np.array_equal(got[seg]["particle_id"], ref["particle_id"][seg]), f"t = {t}: particle ids differ"
        for c in ("lon", "lat", "z", "kelp_status", "failure_reason"):
            same = _bits(got[seg][c]) == _bits(ref[c][seg])
            nbit[f"{c}@{int(t)}"] = int(same.sum())
            if not same.all():
                bad.append((c, int(t), int((~same).sum())))
    record_property("n_matched_times", len(rows))
    assert not bad, f"{len(bad)} (column, time) pairs differ from F-C2 after the resume (column, time, n_differing): {bad[:6]}"
    # last: the lifetime field (BL1 / BL7: an old checkpoint resumes with lifetime_s None)
    assert lifetime is None, f"the resumed set's lifetime_s: {'the field does not exist' if lifetime is MISSING else repr(lifetime)} (expected None, BL7 / CK7)"
