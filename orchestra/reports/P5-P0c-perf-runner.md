# P5-P0c perf-runner report (extra comparison points, D-192, report only)

Brief: orchestra/briefs/P5-P0c-perf-runner-extra-comparison-points.md (addendum 3, D-228). Saved by the conductor from
the agent's section 8 hand-back (wording the agent's, condensed).

Cost: 84,353 tokens, 29 tool uses, 7,490 s.

## Result
All five runs status ok, exit 0, first attempt: WY GPU (comparison) (a) 100k, (b) 1M, (c) 1M; KELP (a) 100k month, KELP
(c) 1M. Section "Extra comparison points (D-192, report only)" (E.1-E.6) appended to orchestra/perf/P5-G5.6-bench-
case2.md; key extra_comparison_points in the .json (file re-serialised with json.dump indent 1; no existing value
changed). Figure re-run with the P5-P1f commands (scripts unchanged): 20 status-ok points; the 1-day KELP 100k file
skipped. Never part of BC8, BC13, PW8 or any gate. Main checkout 03a5e700 (clean).

| run | execute_s | wall_total_s | particle-steps (basis) | ns / p-step | peak RSS tree kB | VRAM reserved B | output B | rows | n_deleted |
|---|---|---|---|---|---|---|---|---|---|
| WY GPU (comparison) a 100k | 252.866 | 357.840 | 111,607,200 released | 2265.7 | 6,390,548 | 2,894,069,760 | 176,888,605 | 9,288,688 | 1,901 |
| WY GPU (comparison) b 1M | 546.269 | 641.097 | 1,116,007,200 released | 489.5 | 6,256,900 | 4,370,464,768 | 1,354,975,481 | 90,596,415 | 52,110 |
| WY GPU (comparison) c 1M | 468.216 | 548.775 | 1,116,007,200 released | 419.5 | 6,160,848 | 3,821,010,944 | 1,201,890,846 | 77,979,396 | 217,710 |
| KELP a 100k month | 952.067 | 963.693 | 216,000,000 (N x 2160) | 4407.7 | 2,120,116 | n/a | 747,683,963 | 18,000,000 | n/a |
| KELP c 1M | 4900.059 | 4904.673 | 2,160,000,000 (N x 2160) | 2268.5 | 2,738,252 | n/a | 7,324,496,578 | 180,000,000 | n/a |

Side by side (not like-for-like), fork_gpu at baseline 425a16e1, released basis: a 100k 79.284 s / 710.4 ns; b 1M
302.394 s / 271.0 ns; c 1M 240.344 s / 215.4 ns.

## Notes (agent)
- KELP JSON fork_commit = launching checkout HEAD; WY fork_commit = the WY fork's own sha (bc714add). As stated.
- fork_gpu side-by-side points are the pre-tuning baseline (425a16e1), stated in the section.
- Precheck: 9,286 MB available (brief said ~6 GB), 835 GB disk; KELP c 1M took 82 min (estimate 1.5-2 h).
