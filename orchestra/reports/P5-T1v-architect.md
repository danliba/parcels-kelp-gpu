# P5-T1v On-approval notes, lifetime_s stub, D-203 / D-204 text — architect (opus, high)
Brief: briefs/P5-T1v-architect-on-approval-notes.md · Worktree branch: none (main checkout) · Commits: conductor
Cost: 167,428 tokens, 79 tool uses, 453 s (from the agent's returned usage)
## Result
PASS with one blocking sequencing issue (stub). YAML parse OK, stub ast OK (conductor, scratch parse.py).
## What changed
MERGE_SPEC: header status l. 123-128; change log l. 966-987; v1.13 lifetime sentence; v1.24 K5 (6a); v1.25 C2
(`lifetime_s`), C6; v1.33 SL11; v1.34 CK7, CK8 (5); v1.47 HD4 `h2d:lifetime`; v1.73 SK8 (soaks with lifetime_s set);
v1.76 PW3 notes (a) D-203: PW9/PW6/PW4/PW7 after the lifetime run P4a, P4, P5a, P5, P5b; PW10 the four + P5b.G2.3c;
(b) F-B present, D-196 F-B-skip exception ends, G5.7 normal; v1.78 F-B row D-204 note; PW10 builder "confirmed D-203"
(l. 4237, 4381); On-approval list complete (l. 4325-4339). gates.yaml: comments only (header, change log, P5b block).
tolerances.yaml unchanged. Stub: KelpRunConfig.lifetime_s added (see issue 1).
## Tests
None (no Bash).
## Attempts
1 of 1.
## Contract issues
1. BLOCKING: stub field without the _run.py field -> `import parcels` ImportError (v1.8 binding; conductor confirmed).
   Options (a) hold the stub until the BL build, (b) add the field to _run.py now. Conductor: (a) (D-205); diff
   archived orchestra/archive/P5-T1v-stub-lifetime_s.diff; revert by P5-T1v2.
2. Whether D-196's coastal identity check stays required after F-B is in: not decided -> human.
3. No DECISIONS entry / report file written (not in its writable list).
## Out of scope, noticed
C3 defaults list and resolve_run_config / load_run_config docstrings lack lifetime_s; PW9 "Rules" restates four sets
without P5b (pointer would be consistent); gates.yaml G5.7 / tolerances P5.G5.6 keep D-196's conditional "before F-B"
sentence; BL7 / CK7 checkpoint format version for the new key (CK9 precedent: stays 1) unwritten; BL5 / BL6 h2d:lifetime
vs U6 upload on the GPU path with user kernels undecided; BL9 "segment k + 29" naming convention (SK8 note uses end time).

## P5-T1v2 — stub revert (D-205)
Cost: 46,388 tokens, 21 tool uses, 85 s (from the agent's returned usage)
- interfaces.py restored to the committed blob (conductor: `git diff --quiet` clean; `import parcels` OK).
- MERGE_SPEC: On-approval note, change-log item 2, header status and C2 parenthesis amended: stub field specified and
  archived, committed with the built-in lifetime build (D-205); "was" kept. YAML parse OK.
