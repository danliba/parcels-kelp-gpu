# P5-O1d — oracle-keeper — stock KELP on F-B's 100,000 starts: codes and boundary counts (D-187 (2), report only)

**When.** Only when no gated task needs the machine (the conductor spawns it then). One heavy run, foreground.

**Goal.** An independent boundary reference: stock KELP (orchestra/bin/run-oracle; KELP 1.1.0 at its pinned commit,
as bench/case2.py's kelp build and oracle/ KELP scripts use it; no fork code imported) on F-B's release file
/home/danliba/oracle-scratch/p5o1b/release_layout_c_100000.npz (sha256 452b7d30…79c2; or
~/data/golden/p5/cpu_boundary/ if F-B is in place by then), all released at t = 0, 10 days (864,000 s), M31 records
0-10, dt 1200 s, RK4 3-D, stop at the end of the records, KELP's own W treatment (state it), output every 14,400 s.
Set it up like bench/case2.py's `--build kelp` worker (read only) or bench/worker.py run_kelp.
Compare with F-B (scratch /home/danliba/oracle-scratch/p5o1b/final_state.npz and traj.parquet, read only):
1. Per-id status at t = 864,000 s: KELP's status / failure codes mapped to the fork's kelp_status / failure_reason
   (name the mapping and its source); a code_pairs table for both; agreement count; disagreements (count, first 20 ids
   with both codes and both final positions).
2. BC9-style counts from KELP's OWN element location (its mesh / element lookup, not the fork's convert_mesh): land
   (ALIVE in a dry-ring element if KELP exposes it, else say not available), open-edge exits by edge (S / N / W by the
   last element's row / column as BC9 states), other OUTSIDE; side by side with F-B's PROVENANCE-to-be bc9_counts
   (P5-O1b report: 1/0 81,228, 3/1 18,771, 3/2 1; land 2; S 6,073, N 6,412, W 6,287; other 0).
3. h separation (CR3 formula as bench/parity_case2.py) of particles ALIVE on both at day 10: median / p95 / max,
   reported only (W treatments differ, so no threshold applies).
4. Name every shared input (e.g. the KELP mesh from tools/make_kelp_mesh.py, R-001; the forcing files).

**Machine.** `python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py machine --exclusive -- systemd-run --user
--scope -q -p MemoryMax=8960M -p MemorySwapMax=4G /home/danliba/parcels-gpu/orchestra/bin/run-oracle python ...`.
Exit 137: stop and report. One command per Bash call, no pipes; Write for scripts; never kill; refused command: stop.
**Files you may write.** oracle/p5_kelp_boundary.py (new); scratch /home/danliba/oracle-scratch/p5o1d/.
**Contract sections.** BC9, BC11 (for context), CR3, R-001. **Tests.** none (report). **Attempt budget.** 2 runs.
**Dependencies.** P5-O1b run 2 outputs. **Out of scope.** fork code, golden data, chattr, gates.
**Report.** Final message = section 8 report; saved as orchestra/reports/P5-O1d-oracle-keeper.md. Commit
oracle/p5_kelp_boundary.py alone with a plain git commit.
