# P6-B8r report: 30-day runs G1 and G2, and the hatch run (**PROVISIONAL**)
Brief: briefs/P6-B8r-perf-runner-g1-g2-runs.md · Saved by the conductor (condensed; results recomputed, see Check). Provisional: the code (trial
p6-b8-trial a0a368ca) is tested (CPU = GPU bitwise) but not yet merged when these runs were made.
Setup (D-307 to D-309): 40,000 passive larvae, 14 to 18.5 degS, 100 to 150 nm from the coast, 0 to 50 m, release 2013-10-01 12:00 UTC, 30 days, dt
1200 s, Wc, no mixing, seed 12345. Full tables and figures: /home/danli/bench-runs/p6-expb/report_g1g2/ (report.md, three figures).

## Results
| Quantity | G1 | G2 |
|---|---|---|
| Dead after 30 days | 0 of 40,000 | 0 of 40,000 |
| Length at day 30 (mm): min / 5 % / median / 95 % / max | 4.20 / 5.91 / 6.85 / 7.55 / 8.18 | 6.73 / 8.58 / 8.59 / 8.60 / 8.61 |
| Stage at day 30 | all feeding | all feeding |

| Egg duration (output every step, 4 days) | min | median | max |
|---|---|---|---|
| hours, all 40,000 eggs hatched | 52.00 | 53.67 | 56.33 |

- **Why nobody died:** the water the larvae met was 13.4 to 18.3 degC (6-hourly output), never below 12 or above 24. No "when" and no "cause" to report.
- **Hatch check at constant temperature** (test, first step end with F >= 1 against D(T)): 15 degC 57.00 / 56.72 h; 16 degC 54.67 / 54.60 h;
  17 degC 52.67 / 52.57 h. All within one 20-minute step.
- **G2 lengths are almost all equal** because G2 does not depend on temperature. The few shorter ones lost growth steps at the boundaries (below).
- **Boundaries** (distinct larvae, 6-hourly rows, so a lower bound; same in G1 and G2): next to land 153 (0.38 %); below the deepest wet
  T point 117 (0.29 %); above the first T level 645 (1.6 %, T extrapolated there). Steps without a temperature: 22,306 of 86.4 million (0.026 %);
  no growth, no development and no lethal clock in those steps. No larva beached, none left the domain.

## Speed and memory
| | G1 | G2 | hatch (4 days) |
|---|---|---|---|
| Computing time (s) | 90.1 | 58.4 | 28.5 |
| Larva-steps per second | 0.96 million | 1.48 million | 0.40 million |
| GPU memory (ledger = plan) | 818.6 MB | 818.6 MB | 818.6 MB |
G1 had to wait about 22 minutes for a test suite; that is not in the computing time. The G1 / G2 difference in time is not explained (first run,
other work on the CPU). No environment block was written to orchestra/perf/ (outside the brief).

## Check by the conductor (from the raw output, not from the report script)
- Hatching step recomputed from the logged temperatures and D(T): equal for all 40,000 larvae.
- Final length recomputed from the 6-hourly temperatures: median difference 0.003 mm (G1), 0.006 mm (G2).
- No row with a dead larva, no cause set, no temperature outside 12 to 24 degC. Day-30 positions: 20.6 to 12.5 degS, 81.5 to 71.7 degW.

Guard check: no refusals reported. Cost: 30,149 tokens, 15 tool uses, 1,698.9 s.
