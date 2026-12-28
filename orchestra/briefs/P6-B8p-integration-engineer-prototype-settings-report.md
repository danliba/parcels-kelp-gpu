# P6-B8p — integration-engineer — Exp B prototype: settings files and report script (D-316)

## Goal
1. bench/expb/run_proto_g1.toml and run_proto_g2.toml: expb_prototype.toml filled with D-316's values. release_days = 2013-10-01 .. 2013-10-11
   (11 dates), release_hours_utc = [12], larvae_per_day = 20000, seed 12345, lifetime_days = 20.01 (reason in D-316, repeat it in a comment),
   output 6 h, dt 1200 s, growth G1 / G2 (values in expb_prototype.toml's head). The two files differ only in the growth lines and comments.
   `run_expb.py check` must say OK for both: 220,000 larvae, longest run 30 days.
2. bench/expb/report_proto.py --g1 <run folder> --g2 <run folder> --out <report folder>: report.md + PNG figures. Values and figures only.
   All tables per release day (11 rows + "all"), for G1 and G2:
   - % dead by cause: lethal temperature; and, separately, number and % that left the domain (bio_cause 3). Dead = bio_stage 0, never bio_cause alone
     (BS9). State in the report how leaving the domain is counted.
   - number beached (bio_cause 2 seen in any row up to day 20, BS9).
   - length at day 20: n, min, 5 %, median, 95 %, max; and the number per stage at day 20.
   - distance travelled: the sum of the great-circle distances between successive 6-hourly rows from release to day 20 (say in the report that this
     is a lower bound of the true path), and the straight-line distance release to day 20: median, 5 %, 95 %, max, km.
   - distance from the coast at day 20: lib.offshore_distance_m, "nearest_land", in km and nautical miles: min, 5 %, median, 95 %, max.
   - rows without a temperature: larvae next to land / at the sea floor / above the first T level (as report_g1g2.py).
   - run time and memory from run.json: setup, computing, larva-steps per second, device plan bytes, ledger peak, host peak; and the peak GPU memory
     of nvidia-smi if <run folder>/gpu_memory.csv exists (the perf-runner writes it: one integer MiB per line).
   Maps: positions at ages 5, 10 and 20 days, all releases together, as larvae per grid cell (log colour) with land from the fork's mesh (no
   cartopy downloads) and the release area drawn; the same map for each release day at day 20 on one page (11 panels). If the trajectories of G1 and
   G2 are identical, one set of maps is enough and the report says so.
   - IDENTITY CHECK, first section of the report: rows of G1 and G2 matched by (particle_id, t); number of rows in one run only; number of rows whose
     x, y or z differ in any bit; if any: how many larvae, the first time, the largest distance in m. No tolerance. Also releases equal bit for bit.
   - Also print: number of larvae without a row at exactly t_release + 20 days (living or dead; expected 0), and use no row with age > 20 days.
3. Tests in bench/expb/test_expb.py: the settings files, and report_proto.py on small synthetic rows with known answers (one dead by temperature,
   one beached and alive, one that left the domain, one moved larva so that the identity check finds it, ages past 20 days ignored).
4. Proof with a small real run on the CPU: a copy of the G1 and G2 settings in your scratch area with 50 larvae per day, 3 release days, 21+ days; show
   that every living larva has a row at exactly day 20. Memory: the real files have about 18 million rows; the laptop has 12 GB, so read only the
   columns you need and avoid copies. State the peak memory you expect.

## Files to read
orchestra/briefs/_phase6.md; D-316, D-308, D-309 (DECISIONS); bench/expb/*; MERGE_SPEC BS6, BS9, TS4, BL2-BL4.
## Files you may write
bench/expb/ only. ## Contract sections: as above; no contract, src/, tests/ or tools/ change.
## Tests that must pass
`orchestra/bin/run python -m pytest bench/expb/test_expb.py` (all). Report a bug in src/ instead of working around it.
## Attempt budget: 3. Dependencies: main b9ee7564 or later (tasks 1-4 merged).
## Out of scope
The full prototype runs (perf-runner), F-PROTO, any golden data, push. Other jobs share this laptop: use the locks of run_expb.py, stop only processes
you started. Commit on your branch; no co-author trailer. Never `sed -i`. A guard refusal means stop and report.
## Report path
Final message (section 8 format), saved by the conductor as orchestra/reports/P6-B8p-integration-engineer.md.
