# P5-T1f — architect — three follow-ups approved in D-165

**Status: READY (2026-12-02).** Human approved (D-165, last entry of orchestra/DECISIONS.md). Main checkout, committed
contract 026c5a55. Do not commit. Marks "2026-12-02, P5-T1f, reason D-165", old text kept as "was". A test-engineer
(P5-T3, tests/check.py and tests/contract/harness/) works in parallel: do not touch harness / G0.1d / P4b rows.

**Goal (only these items).**
1. v1.69 FW5 (statement and test idea): F-W's recorded cycle order [28, 29, 30, 0, 1, 2, 3]
   (~/data/golden/p5/cpu_wrap/cycle_day28_to_34/records_order.json); tests read records_order.json; the "at most one
   extra" record is RT3's lookahead, never part of the reference order; was "28, 29, 30, 0, 1, 2, 3, 4 (+ at most RT3's
   one next record)". Same wording as v1.70 RW1 (P5-T1e).
2. src/parcels/gpu/stream/interfaces.py `ForcingFileId`: docstring only — `path` (realpath) is recorded for information
   and excluded from the AC12 comparison, which compares size and whole-file sha256 per file, in order; whole-object
   equality must not be used for the resume check. No signature, field or _CONTRACT_NAMES change. Change-log line in the
   module docstring.
3. New rule: on resume, if the saved and the resuming forcing lists differ in length, ValueError naming `forcing` with
   both lengths in the message, checked before the per-file comparison. Write it into v1.77 AC12 (rule and test idea:
   G3.3b gains that case), the v1.34 CK11 extension (order of checks), and tolerances.yaml P5a.G3.3b quantity text.
   If the v1.78 test map row for G3.3b lists cases, add it there. No new test id is fixed by you beyond what the test
   map already names (the test-engineer adds the case inside test_g33b_forcing_identity.py).
4. Change-log entries in each file touched; one D entry (D-166) "Approved by: human, 2026-12-02 (D-165)".

**Files to read.** DECISIONS D-163..D-165; orchestra/reports/P5-T1e-architect.md; MERGE_SPEC v1.34 (CK9 / CK11
extensions), v1.69, v1.70 RW1, v1.77 AC12, v1.78 test map; tolerances.yaml P5a.G3.3b; src/parcels/gpu/stream/interfaces.py.
**Files you may write.** orchestra/contracts/MERGE_SPEC.md, orchestra/contracts/tolerances.yaml (P5a.G3.3b text and
change log only), src/parcels/gpu/stream/interfaces.py (docstrings only), orchestra/DECISIONS.md (D-166 only).
**Contract sections.** v1.34, v1.69, v1.77, v1.78; P5a.G3.3b.
**Tests that must pass.** None run; YAML and stub must parse (conductor checks).
**Attempt budget.** One short session. **Dependencies.** 026c5a55; D-165.
**Out of scope.** Anything else; any number, threshold, test id or gate kind.
**Report.** Final message: rows changed per item (one line each); out of scope noticed. Saved by the conductor as
orchestra/reports/P5-T1f-architect.md.
