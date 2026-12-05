# P5-T4i — test-engineer — contract test for PW5's per-cell tables (v1.76 PW5 test idea)

**Goal.** One contract test for PW5's rule "the table value must equal the in-kernel E bitwise at every cell": on the
M31 mesh (the stream / gpu suites' existing Peru mesh fixture), call
`parcels.gpu.cuda._probes.pw5_table_mismatches(mesh) -> dict` (StepMesh from build_step_mesh or ConvertedMesh;
returns {"node_sc": int, "elem_geom": int, "elem_n": int}, the number of entries differing bitwise) and assert every
count is 0, failure message naming the table and count. Also assert the plan's static bytes include the three tables
(pw5_table_bytes in parcels.gpu.backend._registry) if that is reachable through a public / existing accessor the suite
already uses; otherwise skip that part and say so. The implementation is on branch worktree-agent-a286e6935368e9981
@ 33d7b800 (read src there with the Read tool; do not run git in that worktree).
**Where.** tests/contract/gpu/ (new file, e.g. test_pw5_tables.py), `--gpu` suite. Check orchestra/contracts/gates.yaml
for which P4 / P5a gate's selector picks the new test up; report it; if none does, say so (the architect adds it).
**Route** (P5-T4f precedent): write the test in the MAIN checkout /home/danliba/parcels-gpu; `check.py freeze-ids gpu`;
run `orchestra/bin/run python tests/check.py suite gpu --gpu --task P5-T4i` on main: the new test must FAIL (the
function does not exist on main: the stub-failure proof; record the failing id and message); all other gpu tests pass.
Then `python3 -I orchestra/bin/verify_manifests.py freeze tests` and `... check` -> manifests OK. Do not commit (the
conductor commits). The gpu suite on main stays red on this one test until PW5 merges (expected, like P5-T4f).
**Read.** MERGE_SPEC v1.76 PW5, AS1; orchestra/reports/P5-B3a-numerics-engineer.md (attempt 2); the existing gpu suite
conftest / fixtures; tests/contract/expected_ids/gpu.json.
**Files you may write.** tests/contract/gpu/<new file>, tests/contract/expected_ids/gpu.json, tests/MANIFEST.sha256.
**Attempt budget.** 3. **Rules.** Write / Edit tools only; one command per Bash call; Python via orchestra/bin/run;
suites take the GPU lock themselves (no lock.py); a refused command: stop and report. Never kill anything.
**Report.** Final message = section 8 report; saved as orchestra/reports/P5-T4i-test-engineer.md.
