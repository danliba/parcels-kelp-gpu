# P5-I3 — integration-engineer — soak driver for G5.8 (bench/ only)

**Why.** v1.78 has P5-P1 (2) run "G5.8 soak (SK9 precheck first)", but no BUILD item wrote a soak driver: bench/ has
none (checked 2026-12-05). This task writes it. Brief-level gap fill; no contract change.

**Goal.** `bench/soak.py` (`run` driver + `worker`, like case2.py; machine lock exclusive, then gpu lock; wall limit),
implementing v1.73 SK1-SK9 exactly as written (read every SK row in full):
- SK1 scenario: GPU build, Peru, M31 cycle mode (FW3), dt 1200 s, 100 days (7200 steps, wraps at days 30, 61, 92),
  continuity + residual, R = 66,000 daily releases d = 0..99 from layout (a) (BC2 sampler, bench/release_case2.py;
  6.6 M starts, ids in draw order, whole schedule in the set at creation), the user lifetime kernel (age float64,
  delete at >= 2,505,600 s, SL7 idiom); output as SK1 says.
- SK2 capacity (season_capacity -> 2,475,000; PARCELS_KELP_CAPACITY).
- SK3 ledger, SK4 host RSS per day boundary, SK5 slots, SK6 restarts (checkpoints as SK6 says), SK7's relation
  (none needed beyond what SK8 reports).
- SK8 report fields, per day, all of them, plus SK4's soak reading as written in SK8 by P5-T1q (D-191): RSS(0..100),
  B = median RSS(29), RSS(30), RSS(31) (middle integer), max over d = 29..100 of RSS(d) − B, s = Σ(d − 64.5)(RSS(d) −
  R̄)/31,098 in float64 from integer bytes, 71·s, both flags (> 100,000,000 B), missing days flagged. Flag only.
- SK9 precheck printed before the run (disk, host memory, GPU time from the case 2 rates).
- One JSON per run with every field; a `--days` option for smokes (scaled-down runs must say so in the JSON) and an
  `--r` (releases per day) option for smokes only (the G5.8 run uses the SK1 defaults; the JSON records them).
Reuse case2.py / worker helpers by import where possible; do not change any existing bench file's behaviour.
A bench test (no GPU): the SK4 soak arithmetic on planted 101-day lists (ramp to day 29 passes; 116.4 MB step at day
61 fails the max part; 2 MB/day from day 29 fails the slope part (142 MB) and passes the max part only if below
100 MB; a missing day 50 is flagged), argument handling, JSON shape.

**Do NOT run any GPU smoke in this run.** The machine is busy with gated perf work (BC8 re-check). Write code and unit
tests, run `orchestra/bin/run python -m pytest bench -q` (all pass), commit on your branch, and report. The conductor
schedules the smoke (e.g. `--days 3 --r 2000`) as a separate run in a gap.

**Branch.** From main (src/bench/tests = 4e8eb57e); bench/ only; `git diff 4e8eb57e -- src tests` empty. Merge after
P5-P1's cold-read pair (D-189).
**Read.** MERGE_SPEC v1.73 SK1-SK9 (grep "^| SK"), v1.69 FW3, v1.63 CS1, SL7, v1.71 DW3, BC2, BC5, BC7; bench/case2.py,
bench/worker.py, bench/release_case2.py, bench/README.md; tests/contract/stream/_looplib.py and
tests/contract/stream/scripts/g54_child.py (read only: how SK7's child builds the looped run, the lifetime kernel and
RSS sampling); DECISIONS D-189, D-190, D-191.
**Files you may write.** bench/soak.py, bench/test_soak.py, bench/README.md (a section).
**Attempt budget.** 3. **Out of scope.** src/, tests/, contracts; running the soak.
**Rules.** File edits with the Write / Edit tools only (no patch scripts, no sed / heredoc edits); Python only via
orchestra/bin/run; one command per Bash call; no sleep / polling; a refused command: stop and report.
**Report.** Final message = section 8 report; saved as orchestra/reports/P5-I3-integration-engineer.md.
