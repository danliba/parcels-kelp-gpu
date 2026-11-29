# P4-T1e2 kelpstep suite peak entry (D-111) and four D-054 clarifications — architect (opus, high)
Brief: briefs/P4-T1e2-architect-kelpstep-peak.md · main checkout · Commits: none (conductor commits)
Cost: 75,694 tokens, 43 tool uses, 245 s.

## Result
PASS. D-111 and clarifications (a)-(d) are written. P4-T1e's edits are kept. DECISIONS D-113 was appended (D-054
requires a log entry). Files: gates.yaml, MERGE_SPEC.md, DECISIONS.md (append).
Conductor check:
- gates.yaml parses. The parsed diff vs HEAD is exactly suites.kelpstep.peak_rss_gb 3.3 -> 8.2 and its note;
  heavy stays True.
- No src/, tests/ or tolerances.yaml change.
- verify_manifests shows only MERGE_SPEC.md and gates.yaml (expected before the P4-T1f re-freeze).

## What changed
gates.yaml:
- header :7;
- change log :112-117;
- kelpstep peak_rss_gb :191 (8.2, was 3.3);
- kelpstep note :192-199. It now gives the measured P4-P0 values, the results file and the report, and keeps the
  Phase 2 OOM history.
MERGE_SPEC.md:
- change log :390-403;
- v1.37 MP1 :1833 (peak about 8.2 GB, descriptive);
- v1.47 DM7 :2285, clarification (a). Every process that compiles a CUDA kernel imports parcels.gpu.cuda first:
  - the run path does so by construction (lazy import of parcels.gpu.cuda._step, CX1);
  - the gpu conftest imports it at module level (numpy only, no context; CX2 and CX4 hold);
  - scratch-kernel GPU tests rely on the conftest;
  - standalone scripts import it first.
- v1.56 N9-1 :2510 and PHASE-P3 8 :2513: D-109 closure (c);
- v1.61 BR6 :2646: host 10 GB + 8 GiB (b);
- N9 :2687 and v1.66 BUILD split :2789-2790: report path orchestra/reports/P4-P0-perf-runner.md (d).
DECISIONS.md: D-113.

## Tests
None run (no Bash). No gate, kind, suite, heavy/gpu flag, tolerance, test id, report path, signature or name list
changed.

## Contract issues
P4-T1e issues 2 and 4 are resolved. Issues 1 (OUTPUT_METADATA_KEYS stub/test owner) and 3 (DM7 test gate home) are
open, for P4-T4.

## Out of scope, noticed
- gates.yaml:205-207: the suites.runloop note still says "expected peak at least kelpstep's (about 3.3 GB)"
  (text-only; later pass).
- MERGE_SPEC.md:1828: the v1.37 intro cites P2-AUDIT item 6's 3.3 GB as a historical source (left as is).
