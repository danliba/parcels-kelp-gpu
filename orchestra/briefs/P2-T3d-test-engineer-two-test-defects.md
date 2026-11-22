# P2-T3d Test fixes during BUILD: two test defects in kelpstep — test-engineer (sonnet, medium, maxTurns 40), main checkout
Context: after P2-B1 + P2-B2 merged (main 16d4c3ff) kelpstep is 137/139
(~/.orchestra-results/kelpstep/20261122T130228898956Z-16d4c3ff43-main.json). Both failures are test defects, masked on the
stubs by earlier failures (conductor diagnosis, D-063):
1. tests/contract/kelpstep/test_g22_derivation.py:154-155 test_no_code_path_writes_beached_surface_hit_bottom_hit_or_errors_52_61:
   in `any(_code_name(n) == "BEACHED" for n in ast.walk(value) if value is not None)` the filter runs after ast.walk(value),
   so an annotated assignment without a value (value None) raises AttributeError in ast.walk. Guard before walking.
2. tests/contract/kelpstep/test_g22_status.py test_open_edges_have_s2_cases_and_skips_are_recorded: p2lib._npz already
   parses info to a dict (p2lib.py:70-71); the test json.loads(str(ec["info"])) a second time. Use ec["info"] directly.
Conductor decision (D-063): fix only these two defects; the asserted outcomes stay exactly as frozen (no new or relaxed
assertion). Then run the two tests on main (fork code merged): report pass/fail and, if either now fails on an assertion,
the assertion and offending file:line (that would be a code finding for the engineers, not something to fix in tests).
Then the full kelpstep suite via `/home/danliba/parcels-gpu/orchestra/bin/run python tests/check.py suite kelpstep --task
P2-T3d`. Ids unchanged (no freeze-ids needed unless ids change); `python3 -I
/home/danliba/parcels-gpu/orchestra/bin/verify_manifests.py freeze tests` and `... check` -> manifests OK. Do not commit.
Files you may write: the two test files above; tests/MANIFEST.sha256 via freeze only. Read: tests/contract/p2lib.py.
Attempt budget: 3. Out of scope: any other test; src/. Report: final message (section 8 template).
