# P6-B7r integration-engineer report: recruitment script (RC1-RC6, D-305)
Brief: briefs/P6-B7r-integration-engineer-recruitment.md · Saved by the conductor (condensed). Branch
worktree-agent-a43c32373ea251b7d, commit 36ad599d. New: tools/recruitment.py, tools/recruitment_settings.example.toml.

## Results
- bio -k test_g66_recruitment: 11/11 (bio/0000000118, run before the commit, files untracked). Rerun by the conductor on the
  committed code (task id P6-B7r-review): 11/11 (bio/0000000121).
- Scratch, not test results: a 200-larva CPU biology run went through the CLI; 117.8 M synthetic rows took 22.4 s and 2.24 GiB.

Command:
  orchestra/bin/run python tools/recruitment.py --input <traj.parquet> --settings <file.toml> --out-csv <out.csv>

## For the human to fill in (all placeholders now; then set placeholder = false)
criterion ("length", "age" or "length_or_age"), length_mm, age_days, nurseries and release_areas (named lon, lat polygons),
output_interval_s (must match the run).

## Choices where the contract is silent (reviewed by the conductor)
- Release time = t - age of the larva's first row; release area = position of that row. O4 / OPEN-42 (a): the first row is at the
  release time if that is an output time, and there is none before. Larvae released between two outputs are counted in a warning,
  so release hours should fall on output times.
- An edge shared by two release areas: the first in the file. Outside all areas: "none". Unknown or missing keys: refused.
- Ichthyop variable names are assumed; to be checked on a real file. The light comparison (D-306) no longer uses recruitment.

## Question, answered
Several output files after a resume? Not needed: run_expb.py has no resume step and writes one file.

Guard check: no refusals. Cost: 84,590 tokens, 32 tool uses, 1,118.0 s.
