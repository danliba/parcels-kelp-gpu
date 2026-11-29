# P4-T2 Phase 4 fixtures F-C (cpu_ref) and F-R (kelp_rng) — oracle-keeper (sonnet, medium)
Brief: briefs/P4-T2-oracle-keeper-fc-fr.md · main checkout + detached worktrees at gate-P3 / gate-P2 · Commits: none
Cost: 195,498 tokens, 90 tool uses, 4,710 s.

## Result
PASS. All v1.65 self-checks passed on the first build. Golden manifest frozen (112 files, 26 of them p4); manifests
OK. Total 116 MB.

## What changed
- New scripts:
  - oracle/p4_cpu_reference.py (a8c315f6...)
  - oracle/p4_kelp_rng.py (f20c5272...)
  - oracle/p4_common.py (0ea7d074...)
- ~/data/golden/p4/kelp_rng/: keys, h, u1, u2, g1, g2 .npy + PROVENANCE; KELP 1.1.0 e72e3b76 via run-oracle; 5.9 s.
- ~/data/golden/p4/cpu_ref/:
  - per_step/h000..h240.npz
  - blend/start_h000_a037.npz
  - traj/w10_10k.npz
  - resume/ck_day5.npz
  - edge/fe_execute.npz
  - search/find_elements.npz
  - slots/sl8_3day.npz
  - records/order.json
  - PROVENANCE
- tests/golden/MANIFEST.sha256 (freeze golden).
Full file list with sizes and sha256 is in PROVENANCE.json of each set (and the agent's hand-back).

## Tests (self-checks)
- (1) per_step gate-P2 vs gate-P3: bitwise, 165 arrays, max |diff| 0.0.
- (2a) per_step vs F-P: 110,000 / 110,000 bit-identical, 0 code mismatches.
- (2b) trajectory vs the p0 KELP golden: median / p95 / max 0 at days 1 and 10, 0 code mismatches at all 60 times.
- (3) Determinism: re-runs of (1) and day 1 of (3) are bitwise equal.
- (4) Counts: 11 x 10^4, 61 x 10^4, 108 F-E cases.
- Extra checks:
  - (5) matches F-E;
  - (6) every centroid is found as itself (121,954), 83,852 / 10^5 random points found;
  - (7) slot counts by state;
  - F-R: unique keys, specials in every position, u in (0, 1), h re-run bitwise equal.
- Heavy runs: lock.py machine --exclusive + systemd-run cap. Peaks 165-5657 MB; none hit the cap. Lock waits up to
  1,849 s behind P4-T3.

## Attempts
0 failures.

## Contract issues
- RT3's test idea needs the CPU record build order, but the `kelp_record_builds` contract returns sorted keys.
  records/order.json read the private build_counts insertion order (D-115 (3), to the architect).

## Out of scope, noticed
- Part (6) random-point range = the search-mesh node range (D-115 (2a)).
- Centroid = mean of the corners (D-115 (2b)).
- traj t = 0 row (4, 0) (D-115 (2c)).
- Lock starvation by shared check.py runs (D-115 (4)).
- The guard denied 2 commands; pkill was denied (the duplicate compare12 ran to completion harmlessly).
