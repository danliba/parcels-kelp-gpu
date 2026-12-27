# P6-T1o — architect — contract texts for tasks 3 and 4 (D-298 Q3, Q4; IF5 (5))

Read orchestra/briefs/_phase6.md first (incl. the D-285 mismatch rule), then D-298 and D-303 in orchestra/DECISIONS.md,
orchestra/reports/P6-T1n-architect.md and orchestra/reports/P6-B3m-integration-engineer.md. Everything here is already
approved by the human or left to the implementer by the contract; if a point needs a NEW decision, stop on that point, leave
the text as it is and report it.

## Goal: MERGE_SPEC v2.01 or the next number in your numbering (targeted amendment, not r3), these points only
1. **kz_file identity (D-298 Q3, approved: "kz_file gets the same size and sha256 check at resume").** AC12 (v), BS12, notes
   in CK9 / CK11: with `[biology]` and `kz_source = "file"`, the resolved `kz_file` is a forcing file: last, after
   `temperature_file`; one entry per realpath, first occurrence kept; realpath recorded and not compared; size and sha256
   compared; a difference raises AC12's ValueError. Without file mode the list stays exactly as v2.00.
   - Test idea, as for the temperature file: a changed copy is refused, an unchanged copy under another path resumes, and
     constant mode has no entry. Name the test file (suite bio, an existing G6.x path; no new gate, kind or suite).
2. **BS12 wording (D-298 Q4, approved).** The sentence on "a resume with a different `[biology]` table" is reworded: a resume
   always uses the saved table; no second table is ever received. The dt rule stays.
3. **IF5 (5), the form chosen by the implementer.** `sun_table` keeps its four parameters; glamt / gphit travel on the mesh
   object that `convert_mesh` returns, as the P6-B3m report describes. Update IF5 (5), SN2's last sentences and the
   `sun_table` stub docstring; `ConvertedMesh`'s contract fields stay unchanged.
4. Change log, decision-coverage rows, end marker. gates.yaml / tolerances.yaml: text only; no number, gate, kind, suite, flag
   or test path changed.

## Files you may write
- Main checkout: orchestra/contracts/MERGE_SPEC.md, gates.yaml, tolerances.yaml.
- /home/danli/bench-runs/p6-if34/src/parcels/**/interfaces.py: docstrings only (branch p6-if34-stubs), never the main
  checkout's src/. No signature change; if one seems needed, stop and report it.

## Out of scope
Any number; tests; src/ code; H2, H3 and the P6-T1m and P6-B12e questions (still with the human); the interpolation in KZ5.

## Tests / budget / dependencies / report path
- Tests: none to run (the conductor checks the diff and that both YAML files parse). Budget: 1 pass.
- Dependencies: v2.00, P6-B3m's report. Do not commit.
- Final message = report for orchestra/reports/P6-T1o-architect.md: changed rows, old -> new in short; docstrings changed;
  the test file named in point 1; questions for the human.
