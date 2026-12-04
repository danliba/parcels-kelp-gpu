# P5-I2 case 2 BC10 parity tool — integration-engineer (sonnet, high) — DONE (not merged)
Brief: briefs/P5-I2-integration-case2-parity.md · Branch worktree-agent-af5a3ece5d0c4248a @ 024ef23b (3 files under
bench/: parity_case2.py new, test_parity_case2.py new, README.md +8 lines) · Merge after the P5-P0 CPU runs end
Cost: 27,656 tokens, 24 tool uses, 118 s (from the agent's returned usage)

## Tool
bench/parity_case2.py --gpu-dir --cpu-dir --out [--md] [--gpu-json --cpu-json]: state_day01/10/30.npz (keys particle_id,
lon, lat, z, kelp_status, failure_reason), match by id, ALIVE = 1 (src/parcels/kelp/run/interfaces.py), CR3 h/v median,
p95 (linear), max on ALIVE-on-both, bit-identical count (uint64), code agree/disagree (first 20 ids), matched/unmatched;
thresholds from tolerances.yaml P5.G5.6 parity_report (built-in fallback); exit 0 always (report only).
Deviation: h formula copied (with source comment) from tests/contract/p2lib.py separation(), not imported (needs the P1
fixture). M = 111120.0 from src/parcels/gpu/step/_cgrid.py; conductor checked = KELP METERS_PER_DEG_LAT (p2lib).
BC9 side-by-side path (--gpu-json/--cpu-json) not exercised.

## Tests
bench/test_parity_case2.py 3/3; bench/test_release_case2.py 12/12.

## Smoke (gpu_a_1000000 vs cpu_a_1000000; /home/danliba/oracle-scratch/p5i2/a_1M.json)
| day | matched | ALIVE both | bit-identical | code disagree | h max m | v max m |
|---|---|---|---|---|---|---|
| 1 | 66,668 | 33,334 | 33,327 | 0 | 1.97e-10 | 1.4e-13 |
| 10 | 366,673 | 333,340 | 333,177 | 0 | 5.9e-9 | 2.1e-13 |
| 30 | 1,000,000 | 997,928 | 996,845 | 0 | 4.9e-8 | 6.8e-13 |
Medians and p95 0; all far under thresholds (h 0.1/1/10 m, v 0.01/0.1/1 m). Unmatched 0.
Note for the audit: "matched" at day 1 / 10 counts released particles only (release over the month), as expected.
