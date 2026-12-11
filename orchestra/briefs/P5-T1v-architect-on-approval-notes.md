# P5-T1v — architect (opus, high) — remaining "On approval" notes, lifetime_s stub, D-203 / D-204 text

**Goal.** Write into the contract the text that the human's approved decisions require, and nothing else. Every
change is a dated note "(… 2026-12-11, P5-T1v, reason D-20x …)" with the old text kept as "was", as P5-T1u did.
1. D-202 "On approval" items P5-T1u left unwritten (MERGE_SPEC, the note after the v1.79 "On approval" list,
   ~l. 4273-4290): v1.13's lifetime sentence; v1.33 SL11 and v1.24 K5 (item (6a)); v1.47 HD4 (`h2d:lifetime`);
   v1.25 C2 (key `lifetime_s`) and C6 (the conditional field); v1.34 CK7 (config key) and CK8 (item (5)); v1.73 SK8's
   deletion-step sentence (OPEN-115 (a): the next soak, the 32-day profiled one, uses the built-in, so write it as
   applying to soaks run with `lifetime_s` set; the G5.8 run already made keeps its Lifetime-kernel reading). Then
   update that note so it says the list is complete.
2. Stub: src/parcels/kelp/run/interfaces.py `KelpRunConfig` gains `lifetime_s: float | None = None` as its LAST field,
   with a docstring line (v1.79 BL / C2 reference). No other stub change. `resolve_run_config` stays a stub as is.
3. D-203 (human, 2026-12-11): (a) v1.76 PW3: for every P5-B3 change merged after the built-in lifetime is merged
   (PW9, PW6, PW4, PW7), the gate sets are P4a, P4, P5a, P5 and P5b. PW10 (merged before the lifetime) keeps PW3's four
   sets plus G2.3c (its own row), since P5b's G3.1b / G4.2d test a feature not yet built. Close the P5-T1u open item (3).
   (b) PW3's D-196 weekend note: F-B is now present (D-204), so the F-B-skip exception no longer applies; G5.7 is a
   normal gate of PW3's P5 set. Say so in a dated note; do not delete the old note.
   (c) PW10 builder = numerics-engineer on opus: P5-T1u already wrote it; add "confirmed by the human, D-203" where it
   stands.
4. D-204: v1.78 F-B row (~l. 3861): dated note "approved 2026-12-11 (D-204) as a fork-built parity reference: codes,
   start band and boundary counts independently checked (P5-O1c, P5-O1d); traj.parquet regression-only".
5. gates.yaml / tolerances.yaml: change-log comment lines only if a gate's note text must say 3 (a) (e.g. a note on
   group P5b that PW3 runs it after the lifetime merges). No gate, kind, suite, test, tolerance or number changes.
**Files to read.** this brief; orchestra/DECISIONS.md D-196, D-198, D-202, D-203, D-204 (grep "^## D-20");
orchestra/reports/P5-T1u-architect.md; MERGE_SPEC.md sections named above (grep the ids); src/parcels/kelp/run/interfaces.py.
**Files you may write.** orchestra/contracts/MERGE_SPEC.md, gates.yaml, tolerances.yaml (comments only),
src/parcels/kelp/run/interfaces.py (step 2 only).
**Contract sections.** v1.13, v1.24 K5, v1.25 C2 / C6, v1.33 SL11, v1.34 CK7 / CK8, v1.47 HD4, v1.73 SK8, v1.76 PW3,
v1.78 F-B row, v1.79 On-approval list and BUILD paragraph.
**Tests that must pass.** none run by you (no Bash); the conductor parses the YAML and the stub, and the test-engineer
re-freezes. **Attempt budget.** 1 pass. **Dependencies.** 44bfa5fe (P5-T1u), D-203, D-204.
**Out of scope.** any decision not in D-202 / D-203 / D-204 (list it under "Out of scope, noticed"); test files; numbers.
**Report.** Final message = section 8 report (every edited row with line, the stub diff, open items). Saved as
orchestra/reports/P5-T1v-architect.md.
