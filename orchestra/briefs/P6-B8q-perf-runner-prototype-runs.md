# P6-B8q — perf-runner — Exp B prototype runs G1 and G2 on the GPU, report (D-316)

## Goal
On main, with P6-B8p merged and the tests refrozen ("manifests OK"). From the main checkout /home/danli/parcels-gpu:
1. `orchestra/bin/run python bench/expb/run_expb.py check` for run_proto_g1.toml and run_proto_g2.toml: OK, 220,000 larvae, 30 days.
2. `... prepare` into the new folders /home/danli/bench-runs/p6-expb/proto_g1 and proto_g2 (--days 30). The two release.npz must hold bitwise equal
   arrays lon, lat, z, t_release_s; if not: stop and report.
3. `... run <folder> --device cuda --days 30` for G1, then G2, one after the other. While each runs, sample the GPU memory every 2 s with
   `nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits`, and save it afterwards as <folder>/run_cuda/gpu_memory.csv. No other job on the
   GPU or heavy on the CPU: check first, and say in the report what else was running. The script takes the locks (ORCHESTRA_LOCK_TIMEOUT=21600).
4. `orchestra/bin/run python bench/expb/report_proto.py --g1 <proto_g1/run_cuda> --g2 <proto_g2/run_cuda> --out /home/danli/bench-runs/p6-expb/report_proto`.
5. If the identity check reports any difference between the G1 and G2 trajectories: change nothing, look for no cause, report the numbers.
`run` refuses a run folder that exists: sample into your scratch area, copy the file into run_cuda after the run.
If a run fails: report the last lines of its log; one retry only if the cause is plainly outside the code (another job on the GPU).

## Files to read
orchestra/briefs/_phase6.md, D-316, bench/expb/*, orchestra/reports/P6-B8p-integration-engineer.md.
## Files you may write
/home/danli/bench-runs/p6-expb/{proto_g1,proto_g2,report_proto} (new folders) only.
## Contract / tests / budget / dependencies / out of scope
VG8 (report only). Tests: none. Budget: 1 attempt. Dependencies: P6-B8p merged, refreeze done. Out of scope: code or settings changes, golden data, git.
A guard refusal means stop and report.

## Report path
Final message, saved by the conductor as orchestra/reports/P6-B8q-perf-runner.md: PROVISIONAL; commit; commands; the tables of report.md; run time and memory; the identity
result; anything unexpected, in particular any dead larva.
