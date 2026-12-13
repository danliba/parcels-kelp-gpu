# P5X-T2 test-engineer report: TM2 test eps 0.05 + per-run ratio logging; re-freeze (D-234)

Brief: orchestra/briefs/P5X-T2-test-engineer-tm2-test.md. Saved by the conductor from the hand-back (condensed).

Cost: 23,989 tokens, 9 tool uses, 249 s. Attempt 1 of 3.

Result: tests/contract/gpu/test_g45_launch_time.py: `T_TM2 = G.tol("tm2_cross_check", "G4.5")`; test_tm2_event_time_is_
not_above_the_host_cross_check_for_every_timed_launch (name kept; expected ids unchanged) asserts ≥ 1 timed launch and
host_s > 0, records tm2_max_ratio and tm2_n_ratio_ge_1 in every run (before the bound check), and asserts every
event_s / host_s <= 1 + rel (1.05); failure message gives count, bound, max ratio, up to 3 launches. Other tests
unchanged. tests/MANIFEST.sha256 re-frozen (180 files); verify_manifests check OK (conductor re-checked).
Scratch run: `ORCHESTRA_RESULTS=/home/danliba/bench-runs/scratch-results-p5x-t2 orchestra/bin/run python
tests/check.py suite gpu --gpu --task P5X-T2 -k g45`: 27/27 passed, 196 s; tm2_max_ratio 0.9494240665284784,
tm2_n_ratio_ge_1 0 (scratch: not evidence). Stub run (tests fail on stubs) not applicable: an existing test changed
against built code (conductor's note).
