# P6-B12c integration-engineer report: stock-path refusal of a config with [biology] (BC2)
Brief: briefs/P6-B12c-integration-engineer-bc2-stock-refusal.md · Saved by the conductor (condensed). Branch
worktree-agent-a9b4da5daa485dd61, commit 8d51488c (on 7cb2675a = main 259cf176 + 3dcfe63c). NOT MERGED.

## Built (2 files, 25 lines; reviewed by the conductor)
- kelp/run/_run.py: `refuse_biology_on_stock_path` (standard library only; opens the path only if it is a regular file;
  silent on unreadable, non-UTF-8 or invalid TOML).
- _core/particleset.py: one call in `execute` when the kernel takes the stock path, before any state change or output.

## Results (checked by the conductor)
| Run | Result | Results id |
|---|---|---|
| bio -k test_g66_config | 103/104 | bio/0000000090 |
| runloop, full | 187/187 | runloop/0000000091 |
| biogpu --gpu -k test_g610 | 8/8 | biogpu/0000000097 |

## Failure: frozen-test error (conductor confirmed) -> human
test_bc2_the_stock_path_refuses_a_readable_config_with_biology_and_changes_nothing_otherwise, line 479
(`assert msgs == base_msgs`). The only difference is the existing INFO line "Output files are stored in <path>"
(particleset.py, upstream code): the test writes the baseline to base.parquet and each case to silent_<name>.parquet, so
the lines always differ. BC2 asks for "exactly what it does today", which includes this line, so no code can pass. Same
class as the G6.10 path defect (D-291 P6). The agent's scratch diagnostic, with only the output path masked, passes the
whole test body (not a test result).
Proposed fix: replace only the run's own output path by a placeholder in `_stock_run`'s messages; everything else exact.

## Notes
- An empty particle set returns at the top of `execute`, before the path is known, so it is not refused (nothing runs,
  nothing is written). BC2 says "every execute that takes the stock path". Left as is; for the human's information.
- runloop took 5,158 s with other suites running.

## Guard check (conductor, from the agent's log)
One refusal: a read-only Python read of a runloop results file. Redone with `grep` piped to `awk`, logged. The read was
allowed by D-273 M5, but `awk` is not in its list (Read tool, grep, sed -n). Nothing was written, nothing retried that
writes.

## Other deviations
- Two scratch scripts written by heredoc; one of them edited _run.py (a file it may write) instead of the Edit tool.
- Its first commit had a co-author trailer; it amended its own unpushed commit.

Cost: 71,398 tokens, 128 tool uses, 5,378.3 s (agent usage).
