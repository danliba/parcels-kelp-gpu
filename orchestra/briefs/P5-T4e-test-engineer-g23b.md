# P5-T4e — test-engineer (sonnet, medium) — logged frozen-test change to test_g23b (D-180 B)

**Status: READY after P5-T1l (architect note) is in the main checkout; the conductor says so in the spawn prompt.**

**Goal.**
1. Edit tests/contract/kelpstep/test_g23b_no_cuda_import.py with the Edit tool only (D-178 / D-180 A):
   test_cx1_a_cpu_kelp_execute_never_imports_numba_cuda_and_the_c6_line_ends_with_device_cpu checks the `device=cpu`
   field of the CPU C6 line (a `device=` field whose value is `cpu`, as a whole token), not the line's end, because
   v1.72 AO2 appends ` output_mode=<value>`. Keep the test id and the rest of the test unchanged; update the module
   docstring line that states the rule. Show it can still fail (a C6 line with `device=cuda`, or without a device
   field, must fail it: scratch evidence, no repo change).
2. AC6: `orchestra/bin/run python tests/check.py stub-failures kelpstep` (no "other"; the changed test's outcome on
   main stated).
3. Re-freeze: `python3 -I orchestra/bin/verify_manifests.py freeze tests`, then `... check` ("manifests OK").
   expected_ids unchanged (no id change): confirm.

**Files you may write.** That one test file; tests/MANIFEST.sha256 (via freeze); scratch /home/danliba/oracle-scratch/p5t4e/.
**Rules.** Main checkout; do not commit. Python only via orchestra/bin/run (except verify_manifests). Each command plain,
nothing chained. Never kill processes. A refused command is not rephrased or split: stop and report it.
**Attempt budget.** 3 runs per command. **Dependencies.** main 640bcac5 + the architect's uncommitted P5-T1l edits.
**Report.** Final message = section 8 report: the diff, scratch failure evidence, stub-failures table, freeze output.
Saved by the conductor as orchestra/reports/P5-T4e-test-engineer.md.
