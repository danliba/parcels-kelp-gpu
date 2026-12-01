# P5-T1c — architect — short revision (archive comparison)

Cost: 99,043 tokens, 44 tool uses, 313 s (architect, opus, high).

## Result
Brief items 1-3 done on the uncommitted P5-T1b draft; all rows still proposed, old text kept as "was". Conductor
check: tolerances.yaml and gates.yaml parse. Snapshot: orchestra/archive/P5-T1c-draft.diff + P5-T1c-stubs/.

## What changed
- v1.71 DW2 rewritten: cold reads via bench/cold_read.py wrapping read_record_host (RT4 (iii) patch point), per-file
  posix_fadvise DONTNEED before each record read (no root). Warm runs = G5.6 layout (a) GPU 1M/2M + soak G5.8; one
  extra cold-read layout (a) fork_gpu month at 2M (~6-26 min GPU, 5.6 GB). "Cold read not achieved" flag if cold median
  reader time is not above warm. Verdict: late_count == 0 and wait_s == 0.0 after setup in cold and every warm run;
  margin < 2 flagged. Not dropped: in-process caches, Windows host cache of the WSL2 disk.
- DW1, DW4, v1.71 tolerance paragraph: dated sentences to match.
- v1.68 BC3: cell-uniform kept, depends on OPEN-97.
- tolerances.yaml P5.G5.2 report_contents and gates.yaml P5 G5.2 case/note revised (kind, gpu, report path unchanged).
- MERGE_SPEC change-log entry.

## New OPEN
OPEN-97 layout (b) measure: (a) cell-uniform [recommended: uniform over the memory the step touches, largest
footprint, more starts in thin fast upper levels]; (b) volume-uniform (e1t·e2t·e3t_0); (c) (a) + one volume-uniform
1M month, reported.

## Item 3
Did not create LICENSES/KELP-BSD-3-Clause.txt. Human (2026-12-01): it came from the human's GitHub push session
(committed as licenses/KELP-BSD-3-Clause.txt in 159d381a); not the architect's.

## Out of scope, noticed (architect)
1. v1.75 GB2 / GB4 may route read_record_host through the GridBackend, bypassing the RT4 (iii) patch point (breaks
   DW2's wrapper and P4 RT4 / RT6 tests); v1.75 should say the reader keeps the RT4 (iii) lookup.
2. Stale "OPEN-85..OPEN-96" in the MERGE_SPEC status paragraph (~line 99), the v1.78 BUILD-split heading and D-160.
3. The cold-read run is missing from v1.78's P5-P1 line and BC12's run count / disk estimate; bench/cold_read.py is
   missing from the P5-I1 bench item.
