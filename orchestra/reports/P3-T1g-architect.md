# P3-T1g SL8 (3) clarification (D-054) — architect (opus, high)
Brief: briefs/P3-T1g-architect-sl8-clarification.md · Worktree branch: none (main checkout) · Commits: conductor commit
Cost: 46,316 tokens, 19 tool uses, 96 s.
## Result
PASS. SL8 (3) is restated as a clarification only (D-088).
## What changed
- MERGE_SPEC.md:
  - :27-29 status sentence;
  - :212-218 change log;
  - :1522-1523 v1.33 header note;
  - :1534 SL8 (3).
- The new SL8 (3) text says:
  - ids are never reused (I1, SL6 (1));
  - a particle is written into a slot once only (SL1, SL2, SL4);
  - so no id is held by two slots, and no id is held again once its slot is freed;
  - an explicit note says a freed slot's next id need not be larger, because SL2's (release_step, id) order applies.
- DECISIONS D-088.
## Conductor check
- The new text matches test_g31_no_move._slot_history, and the implementation gets no new duty.
- Approved under D-054.
## Contract issues
Follow-up: tolerances.yaml:1525 (P3.G3.1 slot_stability quantity) still quotes the old wording. This is a text-only fix and goes to
the next architect pass (P3-T1h).
