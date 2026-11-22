"""G2.2 status_mapping (tolerances.yaml P2.G2.2 status_mapping; MERGE_SPEC v1.12 S1-S11 and "R-007 edge point", v1.28 F-E,
v1.16 "Payload indices and the step velocity"). Codes exact, positions max h, v <= 1e-6 m, ErrorGridSearching 52 and
ErrorThroughSurface 61 never occur.

Per designed case of ~/data/golden/p2/kelp_edge/cases.npz (cases are labelled by KELP's outcome; read from the file, the
only counts asserted are the contract's ">= 1 per row S1-S10" and ">= 1 S3 case"): kelp_rk4_step three times from the
fixture start state with the fixture payload (idx_vel 0, idx_vel_next 1, dt_to_next of the fixture), then
derive_parcels_state per step. Step velocity: at t = 0 (alpha 0) vel is record 0; at t = 1200 and 2400 s vel is KELP's blend
of records 0 and 1 at alpha = t / 86400, (1.0 - alpha) * a + alpha * b per element of u, v, w, passed as a RecordVelocity
with record = 0; vel_next is record 1. S10 (release_step 2, OPEN-27 (a)): the slot is NOT_RELEASED and unchanged until its
release step, then ALIVE and moving (the activation before the step is done here, as K5 (1) does, so this test does not
depend on the SoA functions). The Parcels state is compared with the v1.12 table (rebuilt here from the fixture's KELP codes).
F-E as built (P2-T2d, D-061): 108 cases, arrays (108, 4) per step incl. t = 0, S4 stored as twin cases ("s4_" + name, start
of an S2/S3 original, row "S4"), row S7 also holds 2 inland points (elem0 -1) whatever their outcome, S5 rows end at z == 0.0,
rows S1/S8 may hold S5 / sweep candidates, info["skipped_edges"] lists (edge, depth) without outflow. Every test here FAILS on a
missing fixture (need() is a FAIL, never a skip) and on the stubs (NotImplementedError).
"""
import functools

import numpy as np
import pytest

import p2lib
import parcels.gpu.step.interfaces as si
import parcels.kelp.run.interfaces as ri

N_STEPS = 3
ROWS = tuple(f"S{i}" for i in range(1, 11))
ERR_SURFACE, ERR_GRID = 61, 52


def expected_state(before, after, reason):
    """The v1.12 table as a function of one step's KELP codes (independent of the fork): Success 0 for (1, 1, 0),
    (3, 3) sticky, (4, 4), (4, 1) release, (2, 2, 0); 51 for (1, 3, reason 1); 60 for (1, 3, reason 2)."""
    out = np.full(before.shape, -1, np.int32)
    out[(before == 1) & (after == 1) & (reason == 0)] = 0
    out[(before == 1) & (after == 3) & (reason == 1)] = 51
    out[(before == 1) & (after == 3) & (reason == 2)] = 60
    out[(before == 3) & (after == 3)] = 0
    out[(before == 4) & ((after == 4) | (after == 1))] = 0
    out[(before == 2) & (after == 2) & (reason == 0)] = 0
    return out


@functools.cache
def fork_cases():
    """Run the three steps for all cases at once (particles are independent) -> dict of (C, 4) arrays + (C, 3) states."""
    ec = p2lib.edge_cases()
    mesh = p2lib.step_mesh()
    rec0, rec1 = p2lib.record_velocity(0), p2lib.record_velocity(1)
    C = len(ec["case"])
    lon, lat, z, st, fr, el = p2lib.step_args(ec["lon"][:, 0], ec["lat"][:, 0], ec["z"][:, 0], ec["status"][:, 0],
                                              ec["failure_reason"][:, 0], ec["elem0"])
    rs = ec["release_step"]
    res = {k: np.zeros((C, N_STEPS + 1), v) for k, v in (("lon", np.float64), ("lat", np.float64), ("z", np.float64),
                                                       ("status", np.int8), ("failure_reason", np.int8))}
    res["state"] = np.zeros((C, N_STEPS), np.int32)
    for k, a in (("lon", lon), ("lat", lat), ("z", z), ("status", st), ("failure_reason", fr)):
        res[k][:, 0] = a
    for n in range(N_STEPS):
        t = float(ec["t"][n])
        alpha = t / 86400.0
        vel = p2lib.blend_velocity(rec0, rec1, alpha)
        # K5 (1): a PENDING slot whose release step has come is ALIVE before the step (KELP NOT_RELEASED -> ALIVE)
        st[(st == ri.KelpStatus.NOT_RELEASED) & (rs >= 0) & (rs <= n)] = ri.KelpStatus.ALIVE
        before = st.copy()
        si.kelp_rk4_step(lon, lat, z, st, fr, el, mesh, vel, rec1, float(ec["dt_to_next"][n]), p2lib.DT, 1.0)
        after_reason = fr.copy()
        res["state"][:, n] = ri.derive_parcels_state(before, st, after_reason)
        for k, a in (("lon", lon), ("lat", lat), ("z", z), ("status", st), ("failure_reason", fr)):
            res[k][:, n + 1] = a
        res.setdefault("before", np.zeros((C, N_STEPS), np.int8))[:, n] = before
    return res


def test_fixture_covers_every_row_and_has_an_s3_case(record_property):
    """v1.28 F-E self-checks as a test: every row S1-S10 has >= 1 case, >= 1 S3 outcome case exists; payload (0, 1) per step."""
    ec = p2lib.edge_cases()
    rows = [str(r) for r in ec["row"]]
    missing = [r for r in ROWS if r not in rows]
    assert not missing, f"rows without a case: {missing}"
    assert ec["lon"].shape[1] == N_STEPS + 1 and ec["status"].shape == ec["lon"].shape
    assert np.array_equal(ec["idx_vel"], [0, 0, 0]) and np.array_equal(ec["idx_vel_next"], [1, 1, 1])
    assert np.array_equal(ec["t"], [0.0, 1200.0, 2400.0, 3600.0])
    s3 = (ec["status"][:, 1:] == 3) & (ec["failure_reason"][:, 1:] == 2) & (ec["status"][:, :-1] == 1)
    assert s3.any(), "no S3 (OUTSIDE, OUT_OF_BOUNDS) case in the fixture (v1.28: the conductor decides)"
    assert fork_cases()["status"].shape == ec["status"].shape, "the fork's three steps must cover every case"
    record_property("n_cases", len(rows))
    record_property("rows", {r: rows.count(r) for r in ROWS})


def test_codes_and_state_equal_kelp_and_the_v112_table_at_every_step(record_property):
    """Per case and step: (kelp_status, failure_reason) equal KELP's, the derived Parcels state equals the v1.12 table, and
    neither 52 nor 61 occurs."""
    ec = p2lib.edge_cases()
    f = fork_cases()
    rows = np.array([str(r) for r in ec["row"]])
    bad = []
    for n in range(1, N_STEPS + 1):
        ok = (f["status"][:, n] == ec["status"][:, n]) & (f["failure_reason"][:, n] == ec["failure_reason"][:, n])
        for c in np.nonzero(~ok)[0]:
            bad.append((str(ec["case"][c]), rows[c], n, (int(f["status"][c, n]), int(f["failure_reason"][c, n])),
                        (int(ec["status"][c, n]), int(ec["failure_reason"][c, n]))))
        want = expected_state(ec["status"][:, n - 1], ec["status"][:, n], ec["failure_reason"][:, n])
        assert (want >= 0).all(), "the fixture holds a KELP code pair the KELP path never writes (v1.12 rules)"
        got = f["state"][:, n - 1]
        for c in np.nonzero(got != want)[0]:
            bad.append((str(ec["case"][c]), rows[c], n, f"state {int(got[c])}", f"v1.12 table {int(want[c])}"))
    assert not bad, f"{len(bad)} mismatches (case, row, step, fork, expected), first: {bad[:4]}"
    assert not np.isin(f["state"], (ERR_GRID, ERR_SURFACE)).any(), "ErrorGridSearching 52 / ErrorThroughSurface 61 occurred"
    record_property("n_cases", int(len(rows)))


def test_positions_equal_kelp_within_1e6_m_at_every_step(record_property):
    ec = p2lib.edge_cases()
    f = fork_cases()
    worst_h = worst_v = 0.0
    bad = []
    rows = [str(r) for r in ec["row"]]
    for n in range(1, N_STEPS + 1):
        h, v = p2lib.separation(f["lon"][:, n], f["lat"][:, n], f["z"][:, n], ec["lon"][:, n], ec["lat"][:, n], ec["z"][:, n])
        worst_h, worst_v = max(worst_h, float(h.max())), max(worst_v, float(v.max()))
        for c in np.nonzero((h > p2lib.ABS_STEP) | (v > p2lib.ABS_STEP))[0]:
            bad.append((str(ec["case"][c]), rows[c], n, float(h[c]), float(v[c])))
    record_property("max_h_m", worst_h)
    record_property("max_v_m", worst_v)
    assert not bad, f"{len(bad)} case-steps beyond 1e-6 m (case, row, step, h, v), first: {bad[:4]}"


def test_row_behaviour_of_the_v112_table(record_property):
    """Row-specific facts of v1.12, checked on the fork's result for the fixture's cases of each row."""
    ec = p2lib.edge_cases()
    f = fork_cases()
    rows = np.array([str(r) for r in ec["row"]])
    pos = np.stack([f["lon"], f["lat"], f["z"]])          # (3, C, 4)
    start_of = lambda c, n: pos[:, c, n]                  # noqa: E731  position at the start of step n+1
    problems = []
    for c in range(len(rows)):
        r = rows[c]
        st, fr = f["status"][c], f["failure_reason"][c]
        if r == "S1" or r == "S9":
            if not ((st[1:] == 1).all() and (fr[1:] == 0).all()):
                problems.append((r, c, "S1/S9 must stay (ALIVE, NONE)"))
        elif r in ("S2", "S3"):
            want_reason = 1 if r == "S2" else 2
            n_t = [n for n in range(1, N_STEPS + 1) if st[n] == 3 and st[n - 1] == 1]
            if len(n_t) != 1 or fr[n_t[0]] != want_reason:
                problems.append((r, c, "no single ALIVE->OUTSIDE transition with the row's reason"))
                continue
            n = n_t[0]
            if not np.array_equal(p2lib.bits(start_of(c, n)), p2lib.bits(start_of(c, n - 1))):
                problems.append((r, c, "position not reverted to the step start bit for bit"))
            if f["state"][c, n - 1] != (51 if r == "S2" else 60):
                problems.append((r, c, "state not 51 / 60 in the step of the transition"))
        elif r == "S4":
            fs = np.nonzero(st == 3)[0]
            if len(fs) == 0 or (st[fs[0]:] != 3).any() or (fr[fs[0]:] != fr[fs[0]]).any():
                problems.append((r, c, "OUTSIDE is not sticky with an unchanged reason"))
            for n in range(fs[0] + 1, N_STEPS + 1):
                if not np.array_equal(p2lib.bits(start_of(c, n)), p2lib.bits(start_of(c, fs[0]))):
                    problems.append((r, c, "OUTSIDE particle moved"))
                if f["state"][c, n - 1] != 0:
                    problems.append((r, c, "state of a frozen OUTSIDE particle is not Success"))
        elif r == "S5":
            if not (f["z"][c, N_STEPS] == 0.0 and (st[1:] == 1).all() and (fr[1:] == 0).all()):
                problems.append((r, c, "surface clamp: z must end at exactly 0.0 with (ALIVE, NONE)"))
        elif r == "S6":
            if not ((st[1:] == 1).all() and (fr[1:] == 0).all()):
                problems.append((r, c, "bottom: codes must stay (ALIVE, NONE)"))
        elif r == "S7":
            # v1.28 F-E (D-061 (5)): the row holds ring points (element index >= n_wet) and 2 inland points (no element, -1)
            # whatever their outcome; only the ring points are held to "unchanged"; the codes of both are compared with
            # KELP's by the other tests.
            if int(ec["elem0"][c]) >= 0 and not (
                    np.array_equal(p2lib.bits(start_of(c, N_STEPS)), p2lib.bits(start_of(c, 0)))
                    and (st[1:] == 1).all() and (fr[1:] == 0).all()):
                problems.append((r, c, "dry-ring particle must stay unchanged bit for bit with (ALIVE, NONE)"))
        elif r == "S10":
            rs = int(ec["release_step"][c])
            if rs < 0:
                problems.append((r, c, "S10 case without a release_step"))
                continue
            for n in range(1, N_STEPS + 1):
                if n - 1 < rs:
                    if not (st[n] == 4 and fr[n] == 0 and np.array_equal(p2lib.bits(start_of(c, n)),
                                                                          p2lib.bits(start_of(c, 0)))):
                        problems.append((r, c, f"step {n}: must be NOT_RELEASED and frozen"))
                else:
                    if st[n] != 1:
                        problems.append((r, c, f"step {n}: must be ALIVE"))
            if not np.any(p2lib.bits(start_of(c, N_STEPS)) != p2lib.bits(start_of(c, 0))):
                problems.append((r, c, "released particle did not move"))
    assert not problems, f"{len(problems)} problems, first: {problems[:4]}"
    record_property("n_cases", int(len(rows)))


def test_s4_twins_start_like_their_s2_s3_originals(record_property):
    """D-061 (2): each S4 case is "s4_" + the name of an S2 or S3 case with the same start (bit for bit) and the same codes."""
    ec = p2lib.edge_cases()
    names = [str(x) for x in ec["case"]]
    rows = [str(x) for x in ec["row"]]
    n_tw = 0
    for c, r in enumerate(rows):
        if r != "S4":
            continue
        n_tw += 1
        assert names[c].startswith("s4_") and names[c][3:] in names, f"S4 case {names[c]} has no original"
        o = names.index(names[c][3:])
        assert rows[o] in ("S2", "S3"), (names[c], rows[o])
        for k in ("lon", "lat", "z", "status", "failure_reason"):
            assert np.array_equal(p2lib.bits(ec[k][c]), p2lib.bits(ec[k][o])), (names[c], k)
        assert int(ec["elem0"][c]) == int(ec["elem0"][o])
        f = fork_cases()                                   # the fork treats the twin like its original (same start, same step)
        assert np.array_equal(f["status"][c], f["status"][o]) and np.array_equal(f["failure_reason"][c], f["failure_reason"][o])
        assert np.array_equal(p2lib.bits(f["lon"][c]), p2lib.bits(f["lon"][o])), names[c]
    assert n_tw == sum(1 for r in rows if r in ("S2", "S3")), "every S2 / S3 case has exactly one S4 twin"
    record_property("n_twins", n_tw)


def test_open_edges_have_s2_cases_and_skips_are_recorded(record_property):
    """v1.12 S8 / v1.28 F-E (P2-T1e): >= 1 S2 case per open edge (S, N, W); every (edge, depth) with no outflow is listed in
    info["skipped_edges"] with n_outflow 0 and has no designed case; the east wall cases stay ALIVE."""
    import json
    ec = p2lib.edge_cases()
    info = json.loads(str(ec["info"]))
    names = [str(x) for x in ec["case"]]
    rows = [str(x) for x in ec["row"]]
    for edge in "SNW":
        n = sum(1 for nm, r in zip(names, rows) if r == "S2" and (nm.startswith(f"ed_{edge}") or nm.startswith(f"sw_{edge}_")))
        assert n >= 1, f"no S2 case on the {edge} edge"
    skipped = info["skipped_edges"]
    for sk in skipped:
        assert sk["edge"] in ("S", "N", "W") and sk["n_outflow"] == 0, sk
        tag = f"ed_{sk['edge']}{int(sk['z_m'])}_"
        assert not any(nm.startswith(tag) for nm in names), f"a case exists at the skipped edge/depth {tag}"
    walls = [c for c, nm in enumerate(names) if nm.startswith("s8_wall_")]
    assert walls, "no east-wall case"
    f = fork_cases()
    for c in walls:
        assert (ec["status"][c, 1:] == 1).all() and (ec["failure_reason"][c, 1:] == 0).all(), names[c]
        assert (f["status"][c, 1:] == 1).all() and (f["failure_reason"][c, 1:] == 0).all(), f"fork: {names[c]} left the wall"
    for edge in "SNW":
        cs = [c for c, (nm, r) in enumerate(zip(names, rows)) if r == "S2" and (nm.startswith(f"ed_{edge}") or nm.startswith(f"sw_{edge}_"))]
        assert all(f["status"][c, -1] == 3 and f["failure_reason"][c, -1] == 1 for c in cs), f"fork: an S2 case on edge {edge} did not leave through the open edge"
    record_property("skipped_edges", [(sk["edge"], sk["z_m"]) for sk in skipped])
