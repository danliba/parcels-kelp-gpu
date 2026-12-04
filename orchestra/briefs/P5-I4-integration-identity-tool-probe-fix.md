# P5-I4 — integration-engineer — coastal identity tool (D-196) and case2.py probe-field fix (bench/ only)

**Goal 1 (D-196).** `bench/identity_case2.py --ref-dir A --cand-dir B --out J.json [--md M.md]`: compares two case 2
run directories (case2.py output: kelp_state dumps state_day01.npz / state_day10.npz, and the output files) per
particle_id: every field of every dump bitwise equal (compare raw bytes / view as integers, NaN-safe), the output rows
equal row for row (all columns, bitwise), and the same set of ids. Reports counts of differing ids per field and day,
the first 20 differing ids with both values, and a verdict "identical" / "differs". Exit 0 when identical, 1 when not
(it is a gate helper for D-196). Bench test (no GPU) on small planted directories: identical; one bit flipped in one
field; one missing row; one reordered row.
**Goal 2 (finding 2026-12-04).** case2.py probe mode writes negative `worker.execute_loop_s` and
`worker.sb1_host_outside_kernels_s_per_step` at 100k / 1M (P5-P0 probe JSONs, e.g.
/home/danliba/bench-runs/case2/json/case2_gpu_a_100000_probe_r1.json). Find the cause (likely the warm-up execute's
time not handled in the loop-time accounting) and fix those two fields only. Do NOT change how `execute_s`,
`particle_steps_released` or `ns_per_particle_step_released` are measured or computed (P5-P0 and the BC13 pair tables
use them; say in the report that they are unchanged and how you checked). Bench test for the accounting.
**Do NOT run any GPU smoke in this run** (gated perf work holds the machine). Unit tests only: `orchestra/bin/run python
-m pytest bench -q` all pass; commit on your branch; report. The conductor schedules a GPU check later.
**Branch.** From main (src/bench/tests = 4e8eb57e); bench/ only; `git diff 4e8eb57e -- src tests` empty. Merge after
P5-P1's cold-read pair (D-189).
**Read.** bench/case2.py (worker timing, dumps, output), bench/parity_case2.py (dump loading), bench/README.md;
MERGE_SPEC BC7, BC10, BR3, SB1 (grep "^| BC", "^| BR3 ", "^| SB1 "); DECISIONS D-196.
**Files you may write.** bench/identity_case2.py, bench/test_identity_case2.py, bench/case2.py (the two fields only),
bench/test_case2_driver.py (new test only), bench/README.md (a section).
**Attempt budget.** 3. **Rules.** File edits with the Write / Edit tools only; Python only via orchestra/bin/run; one
command per Bash call; no sleep / polling; a refused command: stop and report.
**Report.** Final message = section 8 report; saved as orchestra/reports/P5-I4-integration-engineer.md.
