# P4-P0 N9-1 kelpstep peak-RSS profile (re-run after the host freeze) — perf-runner (haiku, low)
Brief: briefs/P4-P0-perf-runner-n91-profile.md (+ addendum R, D-107; addendum S, D-109) · Worktrees: detached
/home/danliba/bench-runs/p4p0/wt-a19d7c4a (a19d7c4a), wt-08e5e565 (08e5e565) · Commits: none (no code change)

Written by the conductor from the agent's raw outputs. The agent hit maxTurns 30 twice and returned no report.
Every number below comes from check.py results JSON, the attempts log, or the agent's vmstat logs.

Cost: 61,540 tokens, 61 tool uses, 3,272.7 s (cumulative usage at the second stop). The first stop had 34,330 tokens,
31 tool uses and 1,331 s. The first attempt, before the host freeze (D-107), returned no usage.

## Result
PASS. Under the human's stop rule (D-109), N9-1 / OPEN-60 (a) is closed as a measurement artifact. The cold kelpstep
peak at 08e5e565 is +1.38 % over a19d7c4a's (threshold 5 %). Steps 2-4 are skipped.

## What changed
Nothing in the repo. Raw outputs are in /home/danliba/bench-runs/p4p0/ (logs/, vmstat-*.log).

## Tests (step 1: kelpstep suite, `check.py suite kelpstep --task P4-P0`, each run under systemd-run MemoryMax=8960M, MemorySwapMax=4G)

| Commit | Run | Tests | Exit | peak_rss_mb | elapsed_s | Results file (~/.orchestra-results/kelpstep/) | vmstat min free / max swpd (MiB) |
|---|---|---|---|---|---|---|---|
| a19d7c4a | cold | 5 failing (forcing_setup, signature 21aa7130e2ab) | 1 | 8049.3 | 718.7 | 20261129T125324348294Z-a19d7c4ab8-HEAD.json | 87 / 843 |
| a19d7c4a | warm | same 5 failing | 1 | 8072.7 | 417.3 | 20261129T130555197143Z-a19d7c4ab8-HEAD.json | 90 / 696 |
| 08e5e565 | cold | 174/174 passed | 0 | 8160.5 | 595.3 | 20261129T131313693432Z-08e5e56528-HEAD.json | 75 / 975 |
| 08e5e565 | warm | 174/174 passed | 0 | 8082.4 | 601.5 | 20261129T132331031204Z-08e5e56528-HEAD.json | 243 / 723 |

Cold to cold: +111.2 MB (+1.38 %). Warm to warm: +9.7 MB (+0.12 %). No run reached the cap.

The N9 numbers in the contract (6844 MB / 618.5 s at a19d7c4a) came from an uncommitted working copy (dirty-main). The
apparent 2.7x elapsed rise (1678.5 s) does not reproduce: 08e5e565 cold now takes 595 s. Both figures are measurement
artifacts of the old records, not a property of P3-B2a.

## Attempts
4 P4-P0 kelpstep entries in attempts.jsonl (2 per commit). The failing signature at a19d7c4a is the pre-existing
forcing_setup failure at that commit; it is not a regression.

## Contract issues
- N9 / OPEN-60 rows still quote 6844 MB as the a19d7c4a peak. The queued architect pass should note D-109's closure
  (clarification, D-054).

## Out of scope, noticed
- Host headroom: during every kelpstep run, free memory fell to 75-243 MiB and swap use reached 0.7-1.0 GB on the
  10 GB host. Heavy suites must stay strictly one at a time (D-107 (5)). Running kelpstep next to any other heavy work
  is a likely cause of the earlier freeze.
- After its first stop the agent continued into step 2 (10 single-file /usr/bin/time runs at a19d7c4a,
  logs/s2-a19-*). These ran before it could see addendum S. Per D-109 they are not used.
