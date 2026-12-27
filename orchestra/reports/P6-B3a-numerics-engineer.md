# P6-B3a numerics-engineer report: sun times, sun table, astronomical migration
Brief: briefs/P6-B3a-numerics-engineer-sun-migration.md · Saved by the conductor (condensed). Branch
worktree-agent-a96fece2b9207ef93, commit 85f9f37b (on 1fb506c0 = main + 01d56d11). NOT MERGED: one tolerance fails, S1.

## Built (3 files, diff reviewed by the conductor; nothing wrong found apart from S1)
- _bio.py: `solar_event_times`, `sun_table` (host NumPy; coordinates from mesh.glamt / gphit, ValueError if missing).
- _bcore.py: `_is_day` (SN3), one source for both builds. Clock mode and DV1-DV6 unchanged.
- _biodev.py: `upload_sun_table`, new kernel arguments. Step kernel unchanged.
- Choices not in the contract: no end element = night; v_max = 0 needs no table; v_max > 0 without a table is a ValueError.

## Results (checked by the conductor)
| Run | Result | Results id |
|---|---|---|
| bio -k g63 | 11/12 | bio/0000000114 |
| biogpu -k "g65 or g610" | 50/57 | biogpu/0000000116 |
| gpu -k "g43 or g41" | 160/160 | gpu/0000000117 |
biogpu's 7 failures are task 4 placeholders. The two astronomical migration tests now pass, CPU = GPU bitwise.
Kernel arguments: 3,648 of 4,096 B, computed, not read from the PTX.

## S1, DECISION FOR THE HUMAN: P6.G6.3 sun_times, 140.6 s against the 120 s limit
SN1 names NOAA's series "as functions of the fractional year" but not which hour goes into it. NOAA's formula has an hour term.
Max difference to F-SUN at zenith 90.833 (reproduced by the conductor):
| Hour used | Sunrise | Sunset | Worst months | October | Limit 120 s |
|---|---|---|---|---|---|
| A: 12 UTC (committed) | 93.0 s | 140.6 s | March 141, April 140 | 93 s | fails |
| B: local solar noon | 73.4 s | 122.3 s | March 122, April 119 | 84 s | fails |
| C: the event's own hour | 90.0 s | 104.5 s | March 104, April 101 | 75 s | passes |
- Rec.: C. It evaluates the sun's position at the moment of the event, which is what NOAA's hour term is for. Caveat: it is
  recommended knowing that it passes. The engineer did not apply it for that reason. The limit is not touched.
- If yes: a small change in `_solar` only (one extra pass); the kernel does not change; rerun bio g63 and biogpu migration.
- A 20-minute step is about 8 times the largest error above.

## For P6-B3b
`bio_kernel_args` checks only that some table was uploaded, not its date: the run path must upload once per UTC date.
`upload_sun_table` and the astronomical branch of the run-path kernel are first reached by P6-B3b.

## Guard check
No refusals.

Cost: 222,766 tokens, 92 tool uses, 1,243.6 s.
