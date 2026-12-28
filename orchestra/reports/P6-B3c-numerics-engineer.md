# P6-B3c numerics-engineer report: sun times at the event's own hour (S1 option C, D-309)
Brief: briefs/P6-B3c-numerics-engineer-sun-event-hour.md · Saved by the conductor (condensed; diff, results files and log checked).
Branch p6-b3c-sun-event-hour, commit **8f9ee15a** (on 0bef2c44, task 3). NOT MERGED: task 3 waits for the human (D-310).

Change: `_solar` in _bio.py only. Pass 1 at 12 UTC, then sunrise and sunset each recomputed once at their own hour. Polar if any pass says
so. Host NumPy; no kernel change.

| Run | Result | Results id |
|---|---|---|
| bio -k g63 | 12/12, the 120 s limit unchanged | bio/0000000141 |
| biogpu -k migration | 5/5 | biogpu/0000000142 |

Largest difference to F-SUN at zenith 90.833: sunrise 90.0 s, sunset 104.5 s; October 75.0 s. Same as the conductor's check (P6-B3a).
Not measured: the host time per date, which SN2 asks to report (three evaluations now instead of one).

Guard check: no refusals. Cost: 51,143 tokens, 20 tool uses, 137.3 s.
