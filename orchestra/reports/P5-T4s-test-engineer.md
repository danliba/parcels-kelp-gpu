# P5-T4s test-engineer report

Changed tests/contract/stream/test_g42d_builtin_lifetime_gpu.py l. 193 only. It now passes `compare_warnings=False` with the comment `# not the same calls`, the same as the CPU CK13 test at l. 387 of test_g31b_builtin_lifetime.py. The GPU built-in vs reference comparison at l. 101 is unchanged.

```
-    problems = _bl.run_problems(unbroken, res, f"CK13 GPU X unbroken vs X resumed at b={b0}", b_min=b0)
+    problems = _bl.run_problems(unbroken, res, f"CK13 GPU X unbroken vs X resumed at b={b0}", b_min=b0, compare_warnings=False)   # not the same calls
```

- `check.py freeze-ids stream` wrote 183 node ids. The id file tests/contract/expected_ids/stream.json is unchanged (git shows no diff).
- `verify_manifests.py freeze tests`: froze 180 files into tests/MANIFEST.sha256.
- `verify_manifests.py check`: manifests OK.
- No heavy suites were run. freeze-ids collected stream under the gpu lock (waited 162 s).
- This is a relaxation of a comparison, so the stubs-fail rule doesn't apply. Nothing was committed.
Cost: 15,610 subagent tokens, 13 tool uses, 327 s (recorded by conductor).
