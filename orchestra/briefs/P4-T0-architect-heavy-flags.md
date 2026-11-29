# P4-T0 — architect — D-097: data, conversion and wfield become heavy suites (gates.yaml)

Goal: in orchestra/contracts/gates.yaml, under `suites`, set `heavy: true` for data, conversion and wfield, as the human
decided in D-097 (audit A9-1: P3-V peaks data 1673 MB, conversion 3577 MB, wfield 4740 MB, above the 1500 MB non-heavy
limit of MP1-MP4).
- Add a change-log entry in the gates.yaml header, in the existing style: date 2026-11-29, contract v1 amendment,
  reason D-097, the exact change, and "No gate, kind, test prefix, gpu flag, report path or other suite flag changed".
- If MERGE_SPEC.md v1.37 (MP rows) or the gates.yaml MP comment block names which suites are heavy, update that text to match.
  Change no other wording.
- Add the cosmetic gates.yaml P3a G2.1a note fix the audit asked for (A6-3, D-092: mention the v1.45 thread_count
  quantity). Text only.
- Also update the matching MERGE_SPEC.md change log, if MERGE_SPEC lists gates.yaml amendments.

Files to read: orchestra/briefs/_common.md; orchestra/DECISIONS.md D-091, D-092, D-097; orchestra/contracts/gates.yaml
(header, MP1-MP4 comment block, `suites`, P3a G2.1a); MERGE_SPEC.md v1.37 and v1.45; orchestra/reports/P3-AUDIT.md
A6-3 and A9-1.
Files you may write: orchestra/contracts/gates.yaml, orchestra/contracts/MERGE_SPEC.md (change log and the MP text only).
Contract sections: v1.37 MP1-MP4; gates.yaml `suites`.
Tests that must pass: none run by you. The conductor checks that the YAML parses and that the only non-comment change is
the three heavy flags. The test-engineer re-freezes afterwards.
Attempt budget: 1 session.
Dependencies: gate-P3 (5c5e1da4).
Out of scope: any tolerance, gate, limit (the 1500 MB stays), test prefix or other suite.
Report: final message (conductor saves orchestra/reports/P4-T0-architect.md). Do not commit.
