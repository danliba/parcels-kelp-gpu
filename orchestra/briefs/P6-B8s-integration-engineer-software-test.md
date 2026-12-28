# P6-B8s — integration-engineer — SOFTWARE TEST: swimming, mixing, 60 days on looped October (D-317)

A software test, not a science run. Every figure, report and settings file is titled "SOFTWARE TEST, arbitrary values". None of the values may become a
default or enter expb_prototype.toml, run_proto_*.toml or another scientific settings file.

## Goal
1. Loop: the fork's existing run-config key on_exhausted = "cycle" (FW3: period 31 days; 31 Oct 12:00 is followed by 1 Oct, interpolated over one day; the clock keeps
   running, so the sun is that of November from day 31 on, FW7). No data is copied. bench/expb only: an optional key [run] on_exhausted = "stop" | "cycle",
   default "stop" (today's behaviour and files unchanged); with "cycle", --days may pass the end of the forcing. If more than bench/expb has to change (any
   src/ change), stop and report before building it.
2. Settings: bench/expb/softtest/{passive,swim,mix,both}.toml. Exp B box and depths, 40,000 larvae, one release 2013-10-01 12:00 UTC, seed 12345, G1, all other
   Exp B settings as run_proto_g1.toml, 60 days, lifetime longer than the run, output 6 h, on_exhausted "cycle". Swimming on (swim, both): vmax 0.001 m/s,
   day_depth 30 m, night_depth 10 m, migration_depth_by "fixed", daynight_mode "astronomical", sun_zenith_deg 90.833. Swimming off: vmax 0.0, the rest the same.
   Mixing on (mix, both): kz_source "constant", 1e-4 m2/s. Mixing off: 0.0. In all four: kz_substep_c_curv 1.0, c_jump 1.0, max 10 (test values). The four
   release sets must be bit-identical.
3. bench/expb/softtest/check_softtest.py: reads the four run folders, writes report.md, figures and one PASS / FAIL line per check:
   - SWIM-1 (every step, instrumented run): a separate GPU run of swim.toml with the per-step test capture of VG7 (BiologyLaunch.capture; D-309 T1 allows it for tests, not for
     production runs), evaluated step by step and not stored. PASS: for every living larva and step, dz_bio = z after biology - z after the currents:
     stage 1 or 2: dz_bio = 0 exactly; stage 3: towards the target of that larva at that time (day 30 m, night 10 m, sun from the fork's own sun table, and an
     independent recomputation with solar_event_times on a sample of 1,000 larva-steps), never past it, abs(dz_bio) <= 1.2 m (= vmax * dt), and 0 where the floor is above the
     target (DV3). Count every violation; PASS = 0 violations. The instrumented run's output equals the normal swim run bit for bit.
   - SWIM-2 (outputs): median depth of feeding larvae at local noon and midnight, swim against passive; figure over the 60 days. Values, no rule.
   - MIX: larvae in 10 release-depth bins of 5 m; variance of depth within the bins, pooled, at days 1, 5, 20, 60. PASS: larger in mix than in passive at days 1 and 5. The others: values.
   - LOOP: 6-hourly horizontal and vertical displacement per living larva. PASS, for each of the four runs: no living larva misses a row, and the largest displacement in
     days 30 to 31.5 is not larger than the largest in days 1 to 30. Also a figure of the maximum and median per output time. If a run fails: state the numbers, do not
     change the rule.
   - RECRUIT: tools/recruitment.py on the four outputs with a test settings file: nursery = 15 to 20 degS within 5 nautical miles of the coast (polygon(s) built from the fork's
     mesh, method stated), criterion age >= 40 days, release area = the Exp B box as polygon(s). PASS: it runs on all four; released = 40,000 in each; recruited equals an independent
     count in check_softtest.py from the same rows and polygon. Zero recruited is a valid count and is stated as such.
   - Per run also: dead by cause, beached, left the domain, lengths at day 60, run time, GPU memory.
   These rules are fixed now, before any result (D-317, conductor). If a rule cannot work as written, report it instead of changing it.
4. Tests in bench/expb/test_expb.py: "cycle" accepted and passed on, "stop" unchanged (config text byte-identical to before for the existing settings files), each check on
   small synthetic data where it must pass and where it must fail.
5. Proof: a very small GPU run (about 200 larvae, 33 days) of `both` over the restart, and the instrumented check on it.

## Files to read
orchestra/briefs/_phase6.md, D-317, D-316, D-309; bench/expb/*; tools/recruitment.py; MERGE_SPEC FW3, FW7, VG7, BS6, SN1-SN3, DV1-DV6, RW1-RW6;
tests/contract/biogpu/_bglib.py (`captured_steps`, how a capture is attached; do not import tests/ from bench/).
## Files you may write
bench/expb/ only. ## Contract sections: as above, unchanged.
## Tests that must pass
`orchestra/bin/run python -m pytest bench/expb/test_expb.py`. ## Attempt budget: 3. ## Dependencies: main 0d414109 or later.
## Out of scope
The full 60-day runs (perf-runner, after the Exp B report), src/, tools/, tests/, contracts, golden data, push. The Exp B runs and a test suite use this laptop now: 12 GB of
memory, one GPU. Keep to small runs, use the locks (ORCHESTRA_LOCK_TIMEOUT=21600), at most one run at a time, and start no GPU run before the Exp B runs have ended
(folders /home/danli/bench-runs/p6-expb/proto_g1/run_cuda/run.json and proto_g2/run_cuda/run.json exist). Commit on your branch, no co-author trailer. No `sed -i`. A guard
refusal means stop and report.
## Report path
Final message (section 8 format), saved by the conductor as orchestra/reports/P6-B8s-integration-engineer.md, with the exact commands for the full runs.
