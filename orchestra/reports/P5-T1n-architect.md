# P5-T1n OPEN-106 (b), OPEN-107 (a), OPEN-108 (a); AC12 (i) from_sgrid_conventions note (D-185) — architect (opus, high)
Brief: conductor spawn prompt (task P5-T1n) · Main checkout · Commits: committed by the conductor
Cost: 52,089 tokens, 30 tool uses, 134 s (from the agent's returned usage)

## Result
DONE. MERGE_SPEC.md only, text, marked "2026-12-03, P5-T1n, reason D-185"; one change-log line.

## What changed
1. v1.67 table (P5-T1m items): heading "decided 2026-12-03, human (D-185)"; OPEN-106 decided (b), OPEN-107 (a),
   OPEN-108 (a), old text kept as "was".
2. v1.78 "AC12's path source in the runloop helper": item (3): test_g33b builds its checkpoint set (ck_path fixture
   as _rl.ck_pset() does it: _rl.ck_fresh_set(fieldset), _rl.run_env(tmp, 30), _rl.run_steps with _rl.ck_kernels(),
   360 steps) on a module-scope F.fieldset_from_files(p2lib.W10) fieldset; the six resumes on p2lib.shared_fieldset()
   (test lines 175, 187, 201, 218, 235, 246) resume on that fieldset or a fresh one; the new write-time test may use
   _rl.ck_pset() as its "no source" case. Files: _forcing.py and test_g33b_forcing_identity.py only (_rl.py and
   p2lib.py unchanged). Ids 128 -> 129. G3.3b also needs P5-I1c's src change.
3. v1.77 AC12 (i): implementation note: FieldSet.from_sgrid_conventions currently drops encoding["source"]; the fork
   carries it onto the same variable of the fieldset's dataset (metadata only), P5-I1c. AC12 (ii) / (iii) pointers
   changed to OPEN-107 / OPEN-108 decided (a).

## Contract issues
None.
