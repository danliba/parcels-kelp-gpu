# P6-O4 F-OFF rebuild at 882cb7fd (VG5a starting set) — oracle-keeper (sonnet)
Brief: briefs/P6-O4-oracle-keeper-f-off-rebuild.md · Worktree ~/bench-runs/p6-o4/wt (detached 882cb7fd, clean)

## Result
STOPPED before any F-OFF run, correctly. The VG5a (c)(3) / (d) coastal-arrival rule keeps 0 of 3,164 candidates, and at
least 50 are required. No fallback set was made. ~/data/staging/p6/biology_off_r2/ is empty; the old biology_off/ is
untouched. The first run was stopped by the API usage limit before it created anything; this report is from the restart.

## Design tried (oracle/p6/p6_off_r2_design.py, new)
- 807 wet elements share an edge or node with a dry-ring element.
- Points per element: the T point, plus 0.9 of the way to the midpoint of each edge shared with a dry element.
- z = min(1, H/2) and min(10, H/2); t = 0. That gives 3,164 candidates, each starting in its own element.
- Each candidate ran 72 steps on the CPU build with the default configuration and no [biology]. It is kept if it is in a
  dry-ring element at the end of any step. Kept: 0. All stay ALIVE in wet elements.
- Diagnostics on the same build:
  - none of the 10,000 W10 particles enters the ring at any step;
  - of the F-E starts, only the 3 S7 ring starts are in the ring, and they were released there;
  - moving the edge points to 0.99 and 0.9999 of the way gives 0 of 1,550.
- Cause: the particles move about 0.09° at the median but run along the coast; the wall faces carry no normal flow, so
  nothing crosses into a dry element.
- Conclusion: VG5a (c)(3) / (d) ("≥ 50 coastal arrivals in the dry ring" with F-OFF's own configuration, no setting
  changed) cannot be met on this build.

## Options (the agent's; a contract question -> the human at CP2)
(a) Coastal-adjacent starts instead of arrivals: the 100 starts closest to the coast, and the "arrivals in the dry
    ring ≥ 50" requirement dropped from VG5a (d) / G6.10.
(b) Keep the ring requirement through ring STARTS: ≥ 50 starts released inside dry-ring elements, like S7 (now 3), as
    "arrivals at t = 0". The configuration stays unchanged.
(c) Change the transport so particles reach the ring. This conflicts with "no setting changed"; not recommended.

## Other findings
1. soa__elem is −1 for every occupied slot, on CPU and GPU, in the old F-OFF dumps and in live CPU runs. The draft test
   test_g610_biology_off.py::test_biology_off_exercises_coastal_beaching_and_edge_cases counts the ring with
   elem >= n_wet, so it would always see 0. It must use find_elements on lon / lat.
2. Process slip: one plain python3 heredoc that only printed a placeholder line. The Edit tool was not available, so the
   script was rewritten with Write.
3. Locks: the machine lock for the CPU runs (waits of 17-54 s, runs of 50-90 s); the gpu lock was not needed. No guard
   refusals.
Cost: first run usage not returned (stopped by the API usage limit); restart 76,745 tokens, 32 tool uses, 640.3 s (agent usage).
