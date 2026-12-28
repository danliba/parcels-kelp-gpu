# P6-B3c numerics-engineer: sun times at the event's own hour (S1, D-309)
Read orchestra/briefs/_phase6.md first.

**Goal.** Apply S1 option C, approved by the human (D-309): NOAA's fractional year includes the hour of the event.
**Read.** reports/P6-B3a; D-309; MERGE_SPEC SN1-SN4; src/parcels/gpu/bio/_bio.py `_solar`, `solar_event_times`, `sun_table`.
**Write.** src/parcels/gpu/bio/_bio.py only (`_solar` and its docstring).

**Start.** In your worktree: a new branch at 0bef2c44 (task 3: P6-B3a + P6-B3b).

**What.** gamma = 2 pi / year_days * (day_of_year - 1 + (hour - 12) / 24). Pass 1 with hour = 12 as now. Then sunrise is recomputed with hour
= pass 1's sunrise in hours (UTC, element by element), and sunset likewise with its own hour. One extra pass, no iteration. NaN in, NaN
out. Points without sunrise or sunset stay an error as now: a point is polar if either pass says so for that event. Host NumPy only; no
kernel change.

**Must pass** (`ORCHESTRA_LOCK_TIMEOUT=21600 orchestra/bin/run python tests/check.py suite ... --task P6-B3c`)
- bio -k g63: 12/12, with test_sn1_host_times_vs_the_independent_reference inside its unchanged 120 s limit. Conductor's own check of this
  option gave a worst case of 104.5 s; report yours. If it fails, stop and report; never touch the limit.
- biogpu --gpu -k "migration": as on 0bef2c44 or better.

**Budget.** 3 attempts. **Out of scope.** Tests, contract, kernels, mixing, the new temperature rule (D-308).
**Working rules.** One command per Bash call; long suites in the background, no polling; Edit tool, no `sed -i`; commit, no co-author
trailer, no push; after a guard refusal do not retry with another command, log it.
**Report** (final message; saved as reports/P6-B3c-numerics-engineer.md): branch, commit, results ids, largest difference for sunrise and
sunset, guard refusals.
