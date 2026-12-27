# P6-T2o test-engineer report: the Kz file's identity at resume (D-298 Q3; AC12 (v) "Kz file")
Brief: briefs/P6-T2o-test-engineer-kz-identity-tests.md · Saved by the conductor (condensed). Test-only commit 1708a306,
merged as bcfb5c94. 177 added lines in bio/test_g64_kz_file.py; no existing test changed (reviewed by the conductor).

- New tests: test_ac12v_kz_file_is_the_last_forcing_entry_after_temperature_file; ..._one_kz_value_changed_is_refused_...;
  ..._unchanged_kz_copy_under_another_path_resumes; ..._constant_kz_lists_no_kz_file_...
- Scratch Kz file in pytest's tmp: uniform 1.0e-4 m2/s, 11 records on the W10 time axis; checked before use.
- bio -k test_g64_kz_file, bio/0000000115: 13 failed, 1 passed. The three file-mode tests stop at the task 4
  NotImplementedError; the constant-mode test passes. The other 10 failures are the existing task 4 tests.
- What the three tests check after that point is first exercised in task 4.

Guard check: no refusals. Cost: 78,292 tokens, 22 tool uses, 143.7 s.

## Refreeze, P6-T2p
Exactly the four expected files differed; 213 files frozen; "manifests OK". No refusals.
