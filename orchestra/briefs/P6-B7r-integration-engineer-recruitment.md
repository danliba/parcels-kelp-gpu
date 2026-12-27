# P6-B7r — integration-engineer — the recruitment script (RC1-RC6; D-305)

Read orchestra/briefs/_phase6.md first (guard rules D-299 / D-300, mismatch rule D-285). Then read MERGE_SPEC RC1-RC6 and BO1-BO8
(v1.91) and tests/contract/bio/test_g66_recruitment.py.

## Goal
`tools/recruitment.py`: a simple post-run script, function + CLI, NumPy / pyarrow (netCDF4 only inside `read_ichthyop`) on
the host. The contract fixes no names (gap G-RC), and there is no new contract round (D-305): implement the interface that
the frozen test states in its header ("ASSUMED INTERFACE") exactly: `point_in_polygon`, `recruited_ids`, `report`,
`read_ichthyop`, the table layout and the settings keys.
- A reader for the fork's Parquet output (BO1-BO7 column names) into the same long table. `t_origin` comes from the file
  where it is stated, else from the settings; if both exist and differ, ValueError.
- CLI: `--input <file> --settings <toml> --out-csv <file>`; writes the CSV and prints one table whose header states the
  criterion, X, Y and the output interval (RC3, RC5).
- **The nursery polygons and the success rule are settings** in a TOML file (RC2): `criterion`, `length_mm`, `age_days`,
  `nurseries`, `release_areas`, `output_interval_s`. No such value in the code.
- An example settings file, tools/recruitment_settings.example.toml, whose values are clearly marked PLACEHOLDER, plus a key
  `placeholder = true`. While that key is true the CLI still runs, but the header and the CSV say "PLACEHOLDER SETTINGS".
- Memory: 620,000 larvae x about 190 output times must work on this laptop (16 GB or less): read by column and in batches.
- Larvae released outside every release area get their own row (area "none"), so that every released larva is counted once.

## Files you may write
tools/recruitment.py, tools/recruitment_settings.example.toml.

## Tests (`orchestra/bin/run python tests/check.py suite bio -k g66_recruitment --task P6-B7r`, ORCHESTRA_LOCK_TIMEOUT=21600)
- All of test_g66_recruitment.py passes (11 tests). If a test contradicts RC1-RC6, stop on that point and report it.
- Scratch check (not a test result): a small CPU biology run's Parquet file through the CLI; and a synthetic table of the
  size above, with its run time and peak memory.

## Attempt budget / dependencies / out of scope
- Budget: 5 attempts per failure signature. Dependencies: tasks 1+2 merged.
- Out of scope: src/, tests, contracts, the Ichthyop runs (Phase 6b), choosing any value.

## Rules / report
- Your own worktree only. One command per Bash call. Python only via orchestra/bin/run. Use Write / Edit; no `sed -i`, no
  heredoc scripts. Never kill a process. No co-author trailers, no push, no reset. A guard refusal means stop and report it.
- Final message (short, section 8) for orchestra/reports/P6-B7r-integration-engineer.md: branch, commit, results ids, the
  CLI line, the settings the human must fill in, questions.
