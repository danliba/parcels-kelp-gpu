# P5-T1m AC12 path source and write-time WARNING (D-183); OPEN-105 decided (D-182) — architect (opus, high)
Brief: briefs/P5-T1m-architect-ac12-source.md · Main checkout · Commits: committed by the conductor
Cost: 143,561 tokens, 81 tool uses, 513 s (from the agent's returned usage)

## Result
DONE with a blocking finding (OPEN-106). D-184 written. Conductor: tolerances.yaml / gates.yaml parse OK.

## What changed
- MERGE_SPEC v1.77 AC12: block "Path source, list rule and write-time WARNING": (i) each forcing field's xarray
  encoding["source"] on the variable U, V, T, S or W of the fieldset dataset the run reads (as CK7 records for U, V);
  non-empty string = a source; FILE W adds config.w_file. (ii) list order U, V, T, S, W then w_file, realpath,
  first occurrence kept (as P5-I1b). (iii) no source at all: key omitted; resume WARNING as before. (iv) write-time
  WARNING per field without a source on the `parcels` logger: "KELP checkpoint: no forcing identity for field <name>
  (no source file in its encoding); a resume cannot check this field's file"; tests read "no forcing identity for
  field <name>". Test idea added. Notes in CK9, CK11, the v1.77 P5a.G3.3b proposal row.
- v1.78 "Frozen-test changes in Phase 5": paragraph "AC12's path source in the runloop helper" (P5-T4f, AC6 steps,
  freeze-ids runloop 128 -> 129).
- OPEN-105 marked decided (a) (D-182). New table with OPEN-106, OPEN-107, OPEN-108.
- tolerances.yaml text notes (P5a.G3.3b, P4a.G2.3b), header, change log. gates.yaml unchanged.

## OPEN raised (pending human)
- OPEN-106 (blocks G3.3b): the g33b `ck_path` fixture writes its checkpoint from _rl.ck_pset() on
  p2lib.shared_fieldset() (p2lib.make_fieldset, l. 257-259, also fillna), so the checkpoint has no `forcing` key
  even after the _forcing.py change; 6 g33b tests also resume on it. (a) edit p2lib.make_fieldset (30+ files, five
  suites' stub runs); (b) recommended: g33b builds its checkpoint set and resumes on F.fieldset_from_files(p2lib.W10)
  (runloop files only); (c) as (b) via a `fieldset` argument to _rl.ck_pset.
- OPEN-107: "W if read" vs implementation listing every field the dataset holds (W under CONTINUITY too).
  Recommended (a) keep as implemented.
- OPEN-108: saved and resuming lists from different sourced-field sets. Recommended (a) no further rule.

## Conductor check (read-only scratch script srccheck.py, logged in STATUS)
encoding["source"] kept after fillna survives parcels.convert.nemo_to_sgrid (U, V, W have their paths) but is
dropped by parcels.FieldSet.from_sgrid_conventions: fs.U.grid._ds[U/V/W].encoding and fs.U/V/W.data.encoding have no
source. So the test-helper change alone is not enough: the fork must carry the source through
from_sgrid_conventions (a src change, metadata only).

## Out of scope, noticed
1. P5a.G3.3b horizon "resume only" no longer covers the write case (left as text).
2. A source path to a vanished file would make forcing_file_identity raise at write time; no rule.
3. Bench / user scripts using fillna get no forcing identity; the WARNING tells them.
4. D-181 item 3 still reads "pending"; D-182 supersedes it.
