# P5-P0d Part A perf-runner report (four-code ladder, layout (a), D-193; report only)

Brief: orchestra/briefs/P5-P0d-perf-runner-ladder.md (addendum 3, D-228). Saved by the conductor from the agent's
section 8 hand-back (condensed; numbers as reported).

Cost: 85,691 tokens, 33 tool uses, 13,089 s.

## Result
Five new runs, status ok, exit 0, first attempt: WY GPU (comparison) (a) 1k, 10k; KELP (a) 1k, 10k, 2M. Reused from
P5-P0c: WY (a) 100k, KELP (a) 100k month. Part B done earlier (P5-P4); Part C separate. Section "Four-code ladder,
layout (a) (D-193, report only)" (L.1-L.6) appended to orchestra/perf/P5-G5.6-bench-case2.md; key ladder_layout_a added
to the .json (existing keys checked equal; insertions only). Figure re-run (scripts unchanged). Checkout da25eb59.

| run | execute_s | wall_total_s | basis (p-steps) | ns / p-step | peak RSS tree kB | VRAM reserved B | output B | rows | n_deleted / outside |
|---|---|---|---|---|---|---|---|---|---|
| WY (a) 1k | 244.845 | 311.146 | 1,123,200 released | 217,988.8 | 6,075,768 | 2,793,406,464 | 1,778,273 | 93,720 | 17 |
| WY (a) 10k | 233.992 | 304.618 | 11,167,200 released | 20,953.5 | 6,306,468 | 2,799,697,920 | 16,885,968 | 929,337 | 183 |
| WY (a) 100k (P5-P0c) | 252.866 | 357.840 | 111,607,200 released | 2,265.7 | 6,390,548 | 2,894,069,760 | 176,888,605 | 9,288,688 | 1,901 |
| KELP (a) 1k | 378.547 | 390.413 | 2,160,000 (N x 2160) | 175,253.2 | 1,621,300 | n/a | 7,951,355 | 180,000 | 5 outside |
| KELP (a) 10k | 404.893 | 405.858 | 21,600,000 | 18,745.1 | 1,685,908 | n/a | 76,069,387 | 1,800,000 | 83 outside |
| KELP (a) 100k month (P5-P0c) | 952.067 | 963.693 | 216,000,000 | 4,407.7 | 2,120,116 | n/a | 747,683,963 | 18,000,000 | 712 outside |
| KELP (a) 2M | 12,001.327 | 12,006.760 | 4,320,000,000 | 2,778.1 | 3,224,280 | n/a | 14,901,350,592 | 360,000,000 | 14,695 outside |

Our GPU 1k / 10k (from json-final, released basis, execute_s): PRE 4e8eb57e 84,985.7 / 2,477.6 ns; HEAD eebdf70c
28,652.7 / 9,748.6 ns. Conductor note: at 1k / 10k execute_s is dominated by fixed costs and varies run to run
(10k: PRE 27.7 s vs HEAD 108.9 s execute while the loop metric of P5-P4 is 853.87 vs 925.06 ns); P5-P4's loop-metric
PRE/HEAD (1.15 / 0.92) remains the comparison. Report only.

## Contract issues (agent; noticed, not changed)
1. Brief named code 4e8eb57e for the main checkout; the runs were at da25eb59 (kelp / wyatt builds do not use our src).
2. VRAM reserved, n_deleted, not_matched_vs_bc1 are not fields of the fork_gpu json-final JSONs.
3./4. The figure scripts read only /home/danliba/bench-runs/case2/json, so our GPU 1k / 10k (json-final only) and the
   stock points (not yet run) are not plotted. Conductor: handled in P5-P0d addendum 4 (Part C).
5. P5-P4 states the loop basis; the ladder uses the released basis; both labelled.
