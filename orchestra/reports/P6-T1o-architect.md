# P6-T1o architect report: contract texts for tasks 3 and 4 (D-298 Q3, Q4; IF5 (5)). MERGE_SPEC v2.01
Brief: briefs/P6-T1o-architect-kz-identity-sun-coordinates.md · Saved by the conductor (condensed).
Interface docstrings: branch p6-if34-stubs (worktree ~/bench-runs/p6-if34), docstrings only.

- D-298 Q3: AC12 (v) "Kz file" and its test idea, BS12, notes in CK9 / CK11, test map G6.4. With `kz_source = "file"` the
  resolved kz_file is the last forcing file, after temperature_file; size and sha256 compared, path not; constant mode
  has no entry. Tests in bio/test_g64_kz_file.py (gate G6.4, since file mode runs only from task 4 on).
- D-298 Q4: BS12 says a resume always uses the saved table; the dt rule is unchanged.
- IF5 (5), SN2: glamt / gphit are host-only attributes on `convert_mesh`'s object (P6-B3m); `sun_table`'s parameters and
  `ConvertedMesh`'s contract fields are unchanged.
- Docstrings: `sun_table`, `write_checkpoint`, `resume_from_checkpoint`, two module change logs.

## Conductor's checks
Full diff read. Both YAML files parse, keys equal; exactly two text fields changed (gates G6.4 note; tolerances G6.4
kz_cleaning quantity). No number, gate, kind, suite, flag, test path or signature changed.

## Question for the human (not blocking)
PL-6 (portable paths, after Phase 6) covers a moved temperature_file (D-298 Q1). Should it cover kz_file too? Rec.: yes.

## Guard check
No refusals reported.

Cost: 268,834 tokens, 72 tool uses, 195.3 s.
