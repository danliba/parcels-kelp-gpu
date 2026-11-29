# P4-T0 — architect — D-097 heavy flags (report saved by the conductor from the final message)

Status: DONE. Contract v1 amendment for D-097 (human).

gates.yaml:
- `suites` data, conversion and wfield: heavy false -> true, each with an inline comment giving its P3-V peak (1673,
  3577 and 4740 MB, A9-1).
- Header status line and change-log entry (2026-11-29).
- P3a G2.1a note: one sentence added on v1.45 AU1 PA1/PA3 and the thread_count check TC1-TC4 (D-092, A6-3; text only).
- The MP comment block names no heavy suite and is unchanged.
- MP3 still holds: no test in the three suites calls check.py.

MERGE_SPEC.md:
- The v1.37 MP1 heavy and not-heavy lists are amended.
- Change-log entry added: no number, threshold (1500 MB stays), tolerance, gate, kind, prefix, gpu flag or other flag changed.

Left out on purpose (the architect's notes):
- No status-paragraph sentence in MERGE_SPEC.
- DECISIONS not edited.
- MP1 still does not name runloop and output under "Heavy now". This is pre-existing wording; they are heavy in gates.yaml.
  It goes to the next text pass (P4-T1).

Conductor checks:
- Parsed-YAML diff against HEAD: gates.yaml has exactly 4 changes (3 heavy flags + the G2.1a note text); tolerances.yaml
  has 0.
- Both files parse.
- verify_manifests reports MERGE_SPEC.md and gates.yaml as changed in the tests manifest (expected); the re-freeze is P4-T0b.

The brief's check wording ("only the three heavy flags") did not allow for the note, which the same brief asked for. The
architect flagged this. Accepted.

Cost: 67,209 tokens, 26 tool uses, 103 s.
