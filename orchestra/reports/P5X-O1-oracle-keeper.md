# P5X-O1 — oracle-keeper: F-C2, F-W2, F-B2, F-G2 regenerated with continuity + fixw (D-254)

Cost: 206,919 tokens, 121 tool uses, 2,068 s.
Status: all four were built and every self-check passed. **NOT frozen, NOT approved.** The permission system refused
the agent's `verify_manifests.py freeze golden`. The conductor does not run it either: it is the human's fixture
checkpoint (D-254), and the agent was refused it. The manifest check shows 32 golden files "not in manifest p5x/...".

Builds ran 05:30-06:05 CET, one heavy job at a time.
- Fork code ran through `orchestra/bin/run`; these are fork-built references.
- No memory cap: systemd-run is not available. Peak RSS was 5.7 GB.
- Worktrees: /home/danliba/bench-runs/p5x-o1/wt-gate-P3 (5c5e1da4, new), and /home/danliba/bench-runs/p5o1/wt-gate-P4
  (667b2634, reused).
- Generator copies are committed by the conductor under oracle/p5x/: p5x_p4_cpu_reference.py, p5x_cpu_wrap.py,
  p5x_cpu_boundary.py, p5x_gpu_ref.py, p5x_ck13_driver_fixw.py.
  - The stray oracle/p5x/p4_common.py is unused and left uncommitted. The agent's rm was refused, and the conductor may
    not delete: the human deletes it.
- For F-G2 the frozen gate-P4 helpers were used unchanged: `p2lib.PARITY["w_surface"]` was set to "fixw" in-process,
  after asserting it was "residual".
- PROVENANCE.md / .json are in each fixture directory. Check records are in /home/danliba/oracle-scratch/p5x/.

## F-C2 ~/data/golden/p5x/cpu_ref_fixw/ (TF9, TF10; tag gate-P3, CPU)
- Files:
  - traj/w10_10k.npz (23,182,470 B, sha256 912caae2…);
  - resume/ck_day5.npz (1,323,622 B, 312eecc9…);
  - slots/sl8_3day.npz (10,602 B, d3c5938b…).
- Run times: part 3 240 s; part 7 57 s; det 25 s.
- Self-checks pass: a second-process rerun of day 1 is bitwise equal; 61 x 10000; checkpoint at step 360; C6 line and
  checkpoint meta say fixw; alive positions finite.
- vs F-C (report only): codes identical at all 60 times; day-10 horizontal separation median 0 m, p95 30 m, max
  1,773 m; vertical max 0.49 m.
- **Note:** slots/sl8_3day.npz is bitwise equal to F-C's slots.

## F-W2 ~/data/golden/p5x/cpu_wrap_fixw/ (TF12; tag gate-P4, CPU)
- Two cases, cycle day 28→34 and backward day 12→8, each with traj.parquet, final_state.npz and records_order.json.
- Run times: cycle 189 s, backward 143 s.
- Self-checks pass, including: the per_step selfcheck is bitwise equal to the old one (165 arrays); records_order.json
  is sha256-equal to F-W's.
- vs F-W: status pairs identical for all 10,000 ids; max diff 7.4e-3 deg longitude, 0.18 m depth.

## F-B2 ~/data/golden/p5x/cpu_boundary_fixw/ (TF13; tag gate-P4, CPU; 100,000 starts, 10 days)
- The release file was copied from F-B (sha256 equal).
- Files: traj.parquet 117.5 MB, final_state.npz.
- Run time 439 s.
- 7 self-checks plus the C6 line pass. The stock-KELP code check is dropped per TF13. The start-band check is identical
  to F-B's.
- BC9 counts, F-B2 vs F-B:

| count | F-B2 | F-B |
|---|---:|---:|
| code pair 1/0 | 81,231 | 81,228 |
| code pair 3/1 | 18,768 | 18,771 |
| land | 1 | 2 |
| north-edge exits | 6,409 | 6,412 |
| south-edge exits | 6,073 | 6,073 |
| west-edge exits | 6,287 | 6,287 |
| partial_bottom_at_t | 5,068 | 5,080 |

- **Note:** 3 particles differ in their final code (north exit in F-B, alive in F-B2).

## F-G2 ~/data/golden/p5x/gpu_ref_fixw/ (TF14; tag gate-P4, GPU)
- Files: day10 + final state, restart_i (5 files, about 128 MB each for the npz), rng (5 files).
- Run times: day10 44 s and 65 s; restart 62 s; rng 4 s.
- Self-checks pass:
  - day10 runs 1 and 2 are bitwise equal;
  - day10 vs F-C2: horizontal max 2.0e-10 m, vertical max 4.0e-13 m, 0 code mismatches (far inside the P4.G4.1
    thresholds);
  - restart i2 == U bitwise;
  - rng sha256 equal to F-G's and matching F-R.
- vs F-G: codes identical; max |dlon| 1.4e-2 deg.
