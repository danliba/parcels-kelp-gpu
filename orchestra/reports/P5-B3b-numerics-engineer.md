# P5-B3b PW9 change 1: transfer slot check — numerics-engineer (opus, D-198) — DONE (not merged; waits its turn)
Brief: briefs/P5-B3b-numerics-pw9-transfer-check.md · Branch worktree-agent-a17d271f6b6f4bbad @ 99532bb8 (base 366fa7bc)
Cost: ≥ 70,853 tokens, ≥ 44 tool uses, ≈ 12,400 s incl. long waits on the gate runs (last interim usage; final not
returned before the stop).
- Change (_devrun._check_transfer, +8 / −3): O(n) strictly-increasing test; increasing lists returned as is (np.unique
  of a strictly increasing int64 array is the array itself), others still np.unique; range check via s[0] / s[-1] only
  when increasing (same condition and message). No caller, signature, device code or copy-order change. Host-only
  equivalence script: 2,024 inputs identical (results, errors, messages).
- Callers: release, sweep always increasing; activation increasing until slot reuse; user_kernel d2h / h2d (the 854 s
  hotspot) increasing while row order = release order and no slot reuse (likely the 32-day case); after reuse (100-day
  soak past day ≈ 29) partly unsorted -> fallback keeps today's cost. Follow-up idea (separate change): faster exact
  fallback (np.sort + diff dedupe).
- Suites at 99532bb8: gpu 265/265 (incl. G4.4b); stream 159 + 14 F-B skips; kelpstep 242; runloop 129; output 85;
  harness 76/77 (known G0.1 timing). Results 211-221.
- Not measured (P5-P2b: BC13 pair + a soak-scenario timing). Merge order per D-202: after PW10 and the built-in lifetime.
