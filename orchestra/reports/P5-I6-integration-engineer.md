# P5-I6 soak --profile — integration-engineer — DONE, merged 4969aaf7
Brief: briefs/P5-I6-integration-soak-profile.md · Branch worktree-agent-ae561c420bbfb5800 @ 814500ee
Cost: 117,514 tokens, 50 tool uses, 351 s (from the agent's returned usage).
- `--profile` on run / chain / worker (resume rejects it); pyinstrument interval 1 ms around execute segments only;
  profile.pyisession / .txt / .html; result.worker.profile: total, per step, categories (a)-(i) with first-match
  rules, gpu_wait_inside_s per category, other_top 15. Rule list in bench/README.md.
- bench 75 passed (5 new, no GPU); branch check 0 outside engineering; manifests OK.
- Agent judgement calls (accepted for the first run; re-categorise from the saved session without a GPU if needed):
  GPU waits inside (a)/(d) reported per category; HD2 (vi) final D2H lands in "other"; only the main thread sampled;
  profiler overhead inside execute_s (compare with the unprofiled G5.8 soak's days 0-32).
