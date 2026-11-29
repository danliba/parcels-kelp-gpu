# Phase 3 — frozen-test changes after the P3-T4c freeze (conductor's classification, for the gate summary)

Freeze point: cbda5286 (P3-T4c / P3-T4c2, 96 files). Changes are listed with
`git log cbda5286..HEAD -- tests/` and `git diff cbda5286 HEAD -- tests/`.
As of 874363b8 there are exactly 2 changes, both in the runloop suite. tests/contract/expected_ids/*.json and
tests/golden/MANIFEST.sha256 are unchanged. tests/MANIFEST.sha256 was re-frozen twice; it still covers 96 files.
Update this file if any later test change lands before the gate.

## 1. D-093 — test_g31_step_grid.py::test_record_times_with_spacing_86401_refused_for_dt_above_1 (P3-T4d, a5fa9f78)

Before:

    msg = refused([0.0, 86400.0, 172801.0], 0.0, dt)
    assert "R30" in msg and "86401" in msg, msg

After:

    times = [0.0, 86400.0, 172801.0]
    msg = refused(times, 0.0, dt)
    offending = [int(b - a) for a, b in zip(times[:-1], times[1:]) if int(b - a) % int(abs(dt)) != 0]
    assert offending, "test premise: every dt > 1 has at least one offending spacing"
    assert "R30" in msg, msg
    for delta in offending:
        assert str(delta) in msg, (delta, msg)

The parametrisation is unchanged: dt in [2, 7, 1200, -1200]. The node ids are unchanged.

Why: R30 (v1.35) requires the message to name the offending k and Δ_k. For dt = 7, Δ_1 = 86401 = 7·12343 is a whole
multiple, so only Δ_0 = 86400 offends. A conforming message therefore names 86400, and the old assert on "86401" could
not be met by any conforming implementation.

Classification: equivalent for dt = 2, 1200 and -1200. For each of them the offending set is [86401], so the asserts are
the same as before. For dt = 7 it is corrected:
- the old requirement could not be met and contradicted R30;
- the new one requires exactly R30's Δ_0 = 86400;
- an implementation that names the wrong spacing still fails.

The refusal itself is still required for every dt: `refused()` expects a ValueError, and the premise assert rules out an
empty offending set. Not looser.

Both versions share two limits:
- neither checks the index k;
- both use substring matching.

## 2. D-094 — test_g33_restart_keys.py::test_two_releases_of_three_then_restart_then_add_three_gives_ids_6_7_8 (P3-T4e, 874363b8)

Before: `with _rl.run_env(tmp_path):` (first segment, no capacity -> SL5 default N0 = 6)
After:  `with _rl.run_env(tmp_path, 10):` (capacity 10, as in the sibling test_the_high_water_mark_survives_a_restart)

All asserts are unchanged:
- ids [0..5];
- next_id 6 after the resume;
- ids [0..8], next_id 9 and queue [6, 7, 8] after the add;
- all 9 ids present after one more step.

Why: SL5 fixes capacity for the life of the set, and CK11 restores it from the checkpoint without reading
PARCELS_KELP_CAPACITY. Adding 3 particles while 6 of 6 slots are ACTIVE must therefore raise at the release write (SL5,
"never a silent drop"). The old final execute expected success, which no conforming implementation can give.

Classification: equivalent. Only the setup changed; every assert is the same.
- The test still fails if the resume loses the saved capacity: a capacity recomputed as N0 = 6, or the default, raises at
  the step-3 release write of the added particles (corrected after P3-AUD1; the first version said "at the add").
- So the test now also checks, implicitly, that a saved capacity >= 9 is carried across the resume.
- The SL5 overflow refusal itself is covered by the SL5 capacity tests; this test never covered it.

Not looser.

## Independent confirmation

Requested from the gate-auditor in the Phase 3 AUDIT brief:
- it gets the diffs and the contract rows, not this file;
- it must find and classify every test change from cbda5286 to the audited head, including any not listed here.

## Auditor's result (P3-AUD1, orchestra/reports/P3-AUDIT.md item 4)
The auditor found the same two changes, and no change to contracts, orchestra/bin or expected ids. It confirms that
neither change loosened a check.

Its labels differ from the conductor's, in the stricter direction:

| change | conductor | auditor |
|---|---|---|
| D-093 | equivalent | equivalent for dt 2 / 1200 / -1200, stricter for dt 7 |
| D-094 | equivalent | equivalent on the ids, stricter on capacity-from-file; confirmed by mutation M2 (a resume that recomputes capacity fails the new test) |

The auditor also flagged one slip in this file, about where the error is raised. It is corrected above.
