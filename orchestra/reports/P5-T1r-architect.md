# P5-T1r host-work candidate (D-197) + pending notes — architect — DONE
Brief: briefs/P5-T1r-architect-host-work-candidate.md · Cost: 145,696 tokens, 54 tool uses, 338 s (from the agent's
returned usage). YAML parse OK (conductor, scratch parse.py use (5), read-only).
- New row v1.76 PW9 "Host work per step outside the kernels" (after PW7): SB1's quantity as G5.9's tool measures it
  (100k 45.4 / 68.7 ms, 1M 110.6 / 318.9 ms, 2M 169.9 / 582.2 ms per step); may touch run loop, launch prep, per-step
  bookkeeping, prefetch handshake, output staging calls; may not touch results, kernel arithmetic, record bytes,
  ordering syncs, step grid, output / release times, PW6's launch constants; only removes host work; PW4-PW7's rules.
- v1.78 P5-B3: "PW4-PW7 and PW9"; order PW5, PW9, PW6, PW4, PW7.
- Notes: WF3 (D-192..D-195 WY points), OPEN-86 (other codes, stock R-007 rule, before / after ladder), PW3 (D-196
  weekend application), v1.78 (iv) P5-I2 -> P5-I2g, BUILD split bullet for P5-I2g, P5-I3s, P5-I4, P5-W2, P5-I5;
  tolerances.yaml P5.G5.6 report_contents / gain_per_change text; gates.yaml G5.6 / G5.7 notes; change logs.
- Noticed: BC8 note still "P5-I2" (next pass); D-196 names the identity tool "(P5-I3)" -> conductor note: it is P5-I4
  (DECISIONS append below); SB1 headline includes first-record loads and writes (PW9's reducible part is smaller);
  PW1 / P5.G5.9 still rank "PW4-PW7" (left, G5.9 judged); MERGE_SPEC top status paragraph not updated by T1p-T1r.
