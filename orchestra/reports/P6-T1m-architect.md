# P6-T1m architect report: MERGE_SPEC v1.99 (D-291 P1-P7, D-288 Q8) + interface diff
Brief: briefs/P6-T1m-architect-v199-option-b.md · Saved by the conductor (condensed).

## Commits
- Contract committed by the conductor as 450e3948.
- Interfaces: worktree ~/bench-runs/p6-if12/wt, commit fdb35031. Re-archived as orchestra/archive/P6-IF12-stub-b12.diff
  (vs bb856654, 665 lines).

## Changes
- **P1, option B:** FK12, BH1 (D-103 (1) "same step"), BH4, BS6 (the (3) invariant + the human's OUTSIDE condition),
  TS5, MB1, MB2, VG7, IF3, IF5 (2). Older "hooked variant" texts are read through a v1.99 reading rule.
- **P2:** FK8 gains fmod; FK11 (1) note; MB4.
- **P3:** TS4, BS8 (4), MB3 with (i) + the NaN-bits probe and the (ii) fallback.
- **P4:** AS1, AS4 (1), BS10, IF3, IF5 (1).
- **P5:** IF5 (4) KelpCheckpoint.biology.
- **P6:** BS14 and P6.G6.10 (the INFO-line path).
- **P7:** VG10.
- **D-288 Q8:** OPEN-P6-17 note.
- gates.yaml / tolerances.yaml: text only.
- **Interfaces:**
  - io: the long_name, "approved" comments, KelpCheckpoint.biology at the END (import parcels fails until _io matches,
    D-205);
  - device: plan docstring;
  - cuda / cuda.bio: option-B docstrings;
  - rng: a comment.
- No guard refusal.

## Conductor checks
- No abs / rel / kind / suite / gpu / tests / report / threshold / id line changed in either YAML.
- The only interface signature change is KelpCheckpoint.biology.
- The long_name equals the frozen test_g66_output.py:107.

## Questions (D-285, to the human)
1. P3 (ii): only mov.f32 is allowed (the human's words). Allow mov.b32 too?
2. FK8 names are written with underscores while _mathfn uses plain names; fmod was added in FK8's style.
3. Q8 says "D-281 defined Exp B", but D-281 is partial; "remaining settings are the human's" was added.
4. BO8 still says "(a store, no conversion)", which contradicts P3 (i). Not in D-291's row list; left unchanged.

## Other points
5. G6.5 synthetic inputs must respect the BS6 invariant.
6. P7 was applied to VG10 only; other suite-policy texts are old.
7. The names of the biology table static_bytes entries are unspecified.
8. rng/interfaces.py was included for Q3.
9. Whether adding the biology kernel counts as "kernel-changing": the conductor's call.
10. The ImportError until _io.KelpCheckpoint matches.
11. Old "hooked" texts are handled by the reading rule.

Cost: 62,934 tokens, 120 tool uses, 1,035.9 s (agent usage).
