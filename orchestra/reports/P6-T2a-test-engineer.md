# P6-T2a DRAFT bio tests — test-engineer (sonnet, medium)
Brief: briefs/P6-T2a-test-engineer-bio-drafts.md · Main checkout · Commits: none

## Result
BLOCKED (guard refusal; stopped correctly) — no files written, no checks run (0 of 5 stub-failure runs).

## The refusal
A Bash python heredoc that only READ orchestra/contracts/tolerances.yaml (yaml.safe_load, print P6 entries for G6.2,
G6.3, G6.4, G6.6) was refused by guard.py --as test-engineer: "test-engineer may not write
.../orchestra/contracts/tolerances.yaml (rule /orchestra/contracts/)". The command wrote nothing. The D-267 exception
(refused only for naming a protected path AND every file written is allowed -> use Write / Edit) does not fit a read, so
the agent stopped instead of switching tools. Same false-positive class as the conductor's own YAML-parse refusal at CP1
(F3) and the cp-source refusal (STATUS guard log).

## Agent's proposal (for the human)
(1) tests load tolerances.yaml through a test helper (e.g. tests/contract/bio/_biolib.py) that reads, never writes it —
conductor note: this is ESTABLISHED PRACTICE, e.g. tests/contract/p0lib.py and runloop / mesh tests
(test_g31b_builtin_lifetime.py, test_g33_checkpoint_file.py, test_g05b_*.py) read tolerances.yaml at test time; or
(2) the conductor supplies an extract of the numbers.

## Read so far (reusable by the restart)
Brief, _phase6.md; MERGE_SPEC v1.82-v1.95 (l. 5178-5643); src/parcels/gpu/bio/interfaces.py; gates.yaml P6 and suites
(suite `bio` already listed heavy; G6.2/3/4/6 file names match); P6-O1 report and staging files; tests/check.py (takes any
suite name; no change needed once tests/contract/bio/ exists); tests/contract/conftest.py and runloop/_rl.py (helpers do
not assert; plain imports); stub classification needs NotImplementedError raised from a src/parcels/**/interfaces.py
file (tests must call the stubs directly, no failing import-time work).

## Contract gaps noticed (not blocking)
SN1 "12 dates" vs tolerances / F-SUN first-of-month 2013; F-KZ _FillValue 1.0e20 vs NEMO 9.96921e36; no variable /
dimension names for synthetic Kz files (votkeavt / depthw used); curved profile needs c_curv < ~4.5 for n > 1.

## Guard-rule exception uses
none.
Cost: 109,955 tokens, 15 tool uses, 43.2 s (agent usage).
