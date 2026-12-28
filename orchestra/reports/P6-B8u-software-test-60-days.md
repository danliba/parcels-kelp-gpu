# SOFTWARE TEST, arbitrary values: swimming, mixing, 60 days on looped October (P6-B8u, D-317)
Run and written by the conductor, 2026-12-28, code f3623bae. Not a scientific run: no number here has a biological meaning, and no value may become a default.
Output: /home/danli/bench-runs/p6-softtest/ (2.3 GB); tables and figures: report/report.md there.

40,000 larvae released 1 October 2013, 12:00 UTC, Exp B box, G1 growth; the four runs have bit-identical releases and the same seed.
Loop: the fork's own setting on_exhausted = "cycle"; no forcing copied, no change in src/. Between 31 October 12:00 and 1 October the fields are interpolated over one day.
The sun follows the calendar, so it is November's after day 31.

| Check | Result |
|---|---|
| Swimming (swim run, each of 4,320 steps, 148.7 million feeding larva-steps) | Only feeding larvae swim; always towards the right depth, never past it. Day / night agreed with an independent sun calculation in 1,000 of 1,000 samples. |
| Swimming speed | Printed FAIL, by rounding only: 1,096,681 steps exceed 1.2 m, the largest is 1.2000000000000028 m. Violations of any other kind: 0. Open: STATUS item 23. |
| Mixing (vertical variance within release-depth bins) | PASS. Day 1: 19.6 m2 against 3.6 passive; day 5: 98.4 against 27.3. |
| Loop (largest 6-hourly move, days 30 to 31.5 against days 1 to 30) | PASS in all four runs, horizontal and vertical; no missing row. |
| Recruitment script (nursery 15 to 20 degS within 5 nautical miles, age at least 40 days) | PASS. 40,000 released in each; recruited passive 337, swim 203, mix 424, both 209; all equal an independent count. |

- Median depth of feeding larvae in the swim run: 30.0 m at noon, 10.0 m at midnight (passive about 24 m at both).
- Both processes together: day 60 variance 3.5 m2 against 0.55 with swimming only and 802 with mixing only. The per-step swimming rules cannot be applied to this run, because
  the recorded move also contains the mixing.
- At the restart larvae move less for about half a day (run `both`: median about 1.1 km in 6 h instead of about 2 km), as expected when two different days are averaged. Not a jump.
- Deaths: 2 larvae in the mix run (lethal temperature); none elsewhere. Beached 0, left the domain 0.
- Computing: 125 / 77 / 70 / 76 s (passive / swim / mix / both).
- Test settings the human did not give, chosen to make the runs possible: sun angle 90.833 deg, sub-step constants 1 and 1, at most 10 sub-steps, larvae kept 61 days.
