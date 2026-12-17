# P6-T2e DRAFT biogpu G6.5 temperature test + WB2 / WD7 fix — test-engineer (sonnet)
Brief: briefs/P6-T2e-test-engineer-g65-temperature-wb2.md · Main checkout · Commit: conductor (drafts, no freeze)

## Result
DONE. No guard refusal.
- biogpu: 55 tests. Classes: stub 39, assert 12, code 0, other 0; skipped 4 (G6.7); passed on the stubs 0.
  Results biogpu/0000000040.
- bio: 213 tests. Classes: stub 177, assert 17, code 19, other 0; passed 0 (unchanged). Results bio/0000000042.

## Files
- NEW tests/contract/biogpu/test_g65_temperature_bitwise.py (27 tests): the GPU twin == the CPU twin bitwise (NaN as
  MB3, exact NaN bits checked separately). It covers:
  - all 13,000 F-T r2 points at α 0, 0.37 and 1, with the end element given or recomputed;
  - TS4 bits 0x7FF8000000000000;
  - coastal_bottom as read;
  - the four poisons: GPU(poisoned) == CPU(poisoned) == CPU(as read), never 999 or the fill value;
  - each cb_* sub-group with the 999 poison;
  - single-record mode A; inputs unmodified; the tracer mismatch is refused.
- EDIT tests/contract/bio/test_g66_config.py: the silent case "no_biology_key" writes w_surface = "fixw". The fragment
  line is removed; nothing else changed.
  - The conductor checked with grep: no "resid" is left in the file.
  - WD7's scan in test_wb2 passes on the plain text. The test still fails later, class code: "unknown key 'biology'"
    from the stub run path.

## Notes
The GPU twin takes elem_end from F-T kelp_elem (−1 where KELP found no element), as test_g61 does.
Cost: 80,044 tokens, 17 tool uses, 291.2 s (agent usage).
