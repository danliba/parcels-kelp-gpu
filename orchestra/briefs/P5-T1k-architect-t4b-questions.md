# P5-T1k — architect — P5-T4b contract questions (D-176)

**Status: READY (2026-12-03).** Main checkout, committed contract ce07195e. Do not commit. Marks "2026-12-03,
P5-T1k, reason D-176", old text kept as "was". No other agent is running.

**Goal.** Answer P5-T4b's questions 1, 2, 3, 5, 6 (orchestra/reports/P5-T4b-test-engineer.md, "Contract issues") in
the rows they concern. Follow the reading the tests already use where it is consistent with the contract. Anything that
needs a choice beyond D-176 or an existing convention: an OPEN (next free number) with options and a recommendation,
pending human.
1. AO4 / AO6 writer patch point: confirm `pyarrow.parquet.ParquetWriter.write_table` (the call that writes every row
   group) as the point the tests patch for "writer delayed 1 s per write" and "writer raising at the third write", or
   name another and say why.
2. v1.78 F-B: fix the fixture's file names and PROVENANCE keys (release file, Parquet, final state npz with the F-W
   keys, PROVENANCE code.tag / code.commit / files, the sampler name and commit, the BC9 counts' key and form). Prefer
   the F-W / F-C conventions, which _boundarylib already assumes (read tests/contract/stream/_boundarylib.py for its
   assumptions; do not edit it). P5-O1b builds F-B to this.
3. SK5 (3) / (4): state what is observable. If (4) "RETIRED == 0 after a write that needed room" needs an accessor,
   say which; if none is wanted, mark (4) as reported-not-tested in the row (that is a reduction of a gated check:
   then make it an OPEN instead).
4. BC9 land and partial-bottom counts, D-176 (1) (5): the human PREFERS a new public element-lookup accessor so these
   counts are computed from the run itself. Add it to an interfaces file as a typed stub (name, signature, returns,
   docstring, `_CONTRACT_NAMES` entry; implementation module and owner, P5-I1 or P5-B1), with the rows that define it
   (S7's dry-ring rule, the partial-bottom definition) and BC9's text saying the test computes all its counts with it.
   Choose the interfaces file (stream, backend, or another Phase 5 one; not a Phase 1-4 interfaces file unless the
   contract's own rules allow it) and say why. Update the v1.78 interfaces table and test map row G5.7.
5. AO6: state that a writer failure at the LAST write also surfaces from execute (follows AO4: the file is closed
   before execute returns; AO6: no silent loss) — wording, as the test reads it.
6. Bookkeeping: change logs in each file touched; DECISIONS D-177 (rows changed, stub added, any OPEN pending human).

**Files to read.** DECISIONS D-173 .. D-176; orchestra/reports/P5-T4b-test-engineer.md; MERGE_SPEC S7 (~1337), v1.68
BC9 (~3363), v1.72 AO4 / AO6 (~3452), v1.73 SK5 (~3481), v1.78 (interfaces table, fixtures F-B, test map), the
_CONTRACT_NAMES / binding pattern in src/parcels/gpu/stream/interfaces.py and backend/interfaces.py; F-W PROVENANCE
~/data/golden/p5/cpu_wrap/PROVENANCE.json (read only); tests/contract/stream/_boundarylib.py (read only).
**Files you may write.** orchestra/contracts/MERGE_SPEC.md; tolerances.yaml / gates.yaml (text, change logs only);
the chosen Phase 5 interfaces file (new stub + docstrings + _CONTRACT_NAMES); orchestra/DECISIONS.md (D-177 only).
**Tests that must pass.** None run; YAML and the stub must parse / import (conductor checks).
**Attempt budget.** One session. **Dependencies.** ce07195e; D-176.
**Out of scope.** Numbers, thresholds, test ids, gate kinds; tests/; questions 4, 7, 8, 9 (accepted, D-176 (2)).
**Report.** Final message: rows changed per item; the new accessor (file, signature, owner); OPENs with
recommendations; out of scope noticed. Saved by the conductor as orchestra/reports/P5-T1k-architect.md.
