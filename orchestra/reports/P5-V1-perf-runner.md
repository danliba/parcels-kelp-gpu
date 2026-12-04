# P5-V1 SK4 rerun of test_g54_looped_run alone (D-186) — perf-runner — DONE
Brief: briefs/P5-V1-perf-runner-sk4-rerun.md · Cost: 16,962 tokens, 8 tool uses, 569 s (from the agent's returned usage)
- Quiet check: load 0.28 / 2.18 / 3.95; mem available 8934 MB, swap 273 MB used; GPU RTX 2060 357 MiB used, 2 %, P8.
- `check.py suite stream --gpu -k g54 --task P5-V1 --budget 1`: 16/16 passed, 583 s, canonical, commit f3d5bc68
  (orchestra-only successor of a948b85a), clean. Results:
  /home/danliba/.orchestra-results/stream/0000000175-20261204T135731555893Z-f3d5bc681d-main.json
- SK4: max_rss_drift 72,101,888 B (72.1 MB) < 100 MB (R-012), PASS; rss_day3 4,421,099,520 B. Per-day samples not
  in console/JSON. Earlier runs: 61.8 MB (P5-I1b), 76.7 MB (dry run), 108.6 MB (gates P5a stream run, 425a16e1).
- SK3 ledger drift 0; SK5 0 violations; SK6 0 problems; AC7.2 gap 24,440,988 B every day (max-min 0).
- Peak RSS 5984.9 MB (tree 6652.0 MB).
- Conductor reading: the 108.6 MB run was noise (load from other runs then); no engineer task (D-186). Watch at the
  gate's full stream run. Conductor note: two orchestra-only commits landed in main during the run; check.py accepted
  the evidence (clean, canonical).
