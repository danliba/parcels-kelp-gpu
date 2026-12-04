# P5-T1q soak SK4 reading (D-191) + D-189 ordering text — architect — DONE
Brief: briefs/P5-T1q-architect-soak-sk4-and-d189.md · Cost: 129,061 tokens, 54 tool uses, 489 s (from the agent's returned usage)
- SK8 new paragraph (A)-(G): soak build-up ends at day boundary 29 at the latest (R = 66,000/day, k = 0..99; delete at
  age >= 2,505,600 s; level 29R or 30R = 1,980,000 = SK2's C_min). Baseline B = median RSS(29), RSS(30), RSS(31); max
  over d = 29..100 of RSS(d) − B <= 100 MB (72 samples); slope s = Σ(d − 64.5)(RSS(d) − R̄)/31,098, fitted rise 71·s
  <= 100 MB (≈ 1.41 MB/day); one-sided; a missing day flagged; flag only (G5.8 R). Report lists RSS(0..100), B, both
  parts, s, flags. SK4's "not decided" note -> pointer to SK8. P5.G5.8 report_contents proposal row.
- v1.78 P5-P1: heading "G5.7 excepted: it waits only on fixture F-B"; one commit = 4e8eb57e; ordering note (i)-(iv)
  (D-189; (iv) the G5.9 tool from its branch worktree = conductor's brief-level arrangement). BC8 dated note.
- tolerances.yaml P5.G5.8 report_contents metric / reason (folded); gates.yaml P5 G5.8 note (one sentence; accepted by
  the conductor: it states the host RSS item). abs/rel null, horizon unchanged. YAML parse OK (conductor, scratch
  parse.py use (4)).
- Noticed: (1) SK7 boundary counts may be 200,000 (220,000 is the in-day peak); fact (2)'s "≈100,000 at sample 3" is
  80,000 in _looplib's labelling; baseline days unaffected. (2) first wrap (day 30) and SK6 checkpoint (day 30.5) fall
  inside the soak baseline days 29-31; days 32-34 would avoid both (human may choose). (3) falling RSS can mask a leak of
  the same rate (stated in SK8). (4) soak commit not in BC8's one-commit list: the soak brief names it. (5) nobody yet
  computes the soak's SK4 values (perf-runner writes no scripts): needs a bench task. (6) task id P5-I2 used twice
  (case2 parity, earlier; G5.9 tool, now). (7) G5.9 YAML entries do not mention (iv). 
