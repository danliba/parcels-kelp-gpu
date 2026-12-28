# P6-B8i integration-engineer report: Exp B scripts for v2.02 and the G1 / G2 report
Brief: briefs/P6-B8i-integration-engineer-expb-scripts.md · Saved by the conductor (condensed; settings, diff and report script read).
Branch p6-b8i, commit **9d56f316** (on 8266c00f). bench/expb/ only. NOT MERGED yet. No G1 / G2 run made.

## Files
- run_g1.toml, run_g2.toml (differ only in the growth set), run_hatch.toml (G1, output every step, 4 days): no SET_ME; numbers equal D-308
  and D-309 (checked by the conductor).
- expb_prototype.toml: passive larvae, 20,000 a day; SET_ME: release days, release hours, lifetime, C1 and C2 (G1 or G2).
- report_g1g2.py: the PROVISIONAL report with three figures. run_expb.py, report_expb.py: deaths counted by stage 0 (BS9).

## Tests (test_expb.py, CPU): 8 passed, 6 failed
The 6 need the new keys of P6-B8n; rerun on the trial branch. test_fork_refusals_reach_check tests what it means to only after that.

## Commands (from the merged checkout; output folders must not exist)
For X in g1, g2 (30 days) and hatch (4 days):
- orchestra/bin/run python bench/expb/run_expb.py prepare bench/expb/run_X.toml /home/danli/bench-runs/p6-expb/X --days N
- orchestra/bin/run python bench/expb/run_expb.py run /home/danli/bench-runs/p6-expb/X --device cuda --days N
Then report_g1g2.py --g1 .../g1/run_cuda --g2 .../g2/run_cuda --hatch .../hatch/run_cuda --out /home/danli/bench-runs/p6-expb/report_g1g2

## Open points
- The hatch-time check at 15, 16 and 17 degC comes from the constant-temperature test, not from this script: add it to the report.
- Peak memory of the report on the full runs is not measured (hatch run about 11.5 million rows).
- /home/danli/bench-runs/p6-expb/expb.toml (conductor's file) uses the old keys and is replaced by expb_prototype.toml.
- Conductor: `--device cuda` of the run script was tested in P6-B6g (before these changes).

Guard check: no refusals. Slips against the brief: `sed -i` on two of its own files, three files made by `sed` redirects, chained commands, one
of its own waiting processes stopped. Only files it may write were touched.
Cost: 147,160 tokens, 49 tool uses, 1,110.8 s.
