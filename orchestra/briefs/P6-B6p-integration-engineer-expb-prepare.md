# P6-B6p — integration-engineer — prepare the Exp B prototype: config template, run script, report script (D-305)

Read orchestra/briefs/_phase6.md first (guard rules D-299 / D-300, mismatch rule D-285). Then read D-281 and D-305 in
orchestra/DECISIONS.md, MERGE_SPEC VG7, VG8, BC1-BC3, BO1-BO8, WB1, WD5, the run settings table of v1.84, gates.yaml G6.7 and
G6.8, `proto_problems` / `proto_scenario` in tests/contract/biogpu/_bglib.py, and bench/release_case2.py.

## Goal
Everything ready so that the October 2013 run starts as soon as the human gives the biology values and the release box.
1. **One settings file** bench/expb/expb.example.toml with every value the human sets, each with its unit and a one-line
   comment, and NO invented value: a missing value is the string "SET_ME".
   - Known from D-281, filled in: latitude 14-18.5°S, 100-150 nm offshore, 0-50 m, 20,000 larvae per day, vertical mixing off.
     The human may still change the box.
   - "SET_ME": biology values, release days and hours, lifetime, seed, output interval, what "offshore" is measured from.
2. **Run script** bench/expb/run_expb.py with the steps `check`, `prepare`, `run`:
   - `check` refuses while any SET_ME is left (lists all of them) and validates the rest through the fork's own functions. It
     also reports how many wet cells the release box holds and whether the box lies inside the crop.
   - `prepare` writes the release set (lon, lat, z, t_release_s, in id order, wet points only, seeded), the resolved run
     config and scenario.json in the layout of `proto_problems()`, into a new folder given on the command line. It never
     writes under ~/data/golden (the oracle-keeper does that later).
   - `run --device cpu|cuda --days N` runs the scenario through ParticleSet.execute, writes the Parquet output, a checkpoint
     and a JSON with wall time, particle-steps, deaths by cause, bio_nan_t_steps, plan and ledger bytes and host peak memory.
   - **Every run config names Wc explicitly**: `w_source = "continuity"`, `w_surface = "fixw"` (WD5, D-305).
   - The release box is given as a latitude range and a band of distance offshore, or as a polygon. For the distance, support
     "nearest land cell" and "coast along the same latitude"; the human picks one.
3. **Report script** bench/expb/report_expb.py: from one or two run folders (CPU, GPU), the quantities of G6.8 / VG8: survival by
   cause, stage and length distributions, depth by day / night and stage, dispersal; for two runs the Kolmogorov-Smirnov and
   Hellinger distances and the per-id position differences at day 10. Markdown + PNG figures. It states no judgement.

## Files you may write
bench/expb/** (new folder). No src/ change; if one seems needed, stop on that point and report it.

## Tests
- `orchestra/bin/run python tests/check.py suite biogpu --gpu -k g610 --task P6-B6p` is NOT needed (no src/ change).
- Your own tests in bench/expb/test_expb.py (CPU, small): SET_ME refusal; Wc in every written config; release points wet and
  inside the box; the same seed gives the same set; the report's numbers on a synthetic table. Run them with
  `orchestra/bin/run python -m pytest bench/expb/test_expb.py`.
- A CPU smoke run with clearly labelled dummy values: 2,000 larvae, 1 day, clock mode (the sun table is not merged yet), then
  the report. State its particle-steps per second, so the length of a full CPU run can be estimated.
- No GPU code outside tests/check.py: leave `--device cuda` untested and say so.

## Attempt budget / dependencies / out of scope
- Budget: 5 attempts per failure signature. Dependencies: tasks 1+2 merged. The CPU smoke run takes the test lock if a gpu
  timing suite could be disturbed: keep it short (under 10 minutes).
- Out of scope: choosing any biology value, the golden fixture F-PROTO, the G6.7 test driver, Exp A, tests, contracts.

## Rules / report
- Your own worktree only. One command per Bash call. Python only via orchestra/bin/run. Use Write / Edit; no `sed -i`, no
  heredoc scripts. Never kill a process. No co-author trailers, no push, no reset. A guard refusal means stop and report it.
- Final message (short, section 8) for orchestra/reports/P6-B6p-integration-engineer.md: branch, commit, the exact commands to
  run in the morning, the complete list of SET_ME keys with units, the smoke-run speed, questions.
