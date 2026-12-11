# P5-O1b fixture F-B — oracle-keeper — run 1 STOPPED (common-mode risk, role rule)
Brief: briefs/P5-O1b-oracle-keeper-fb.md · Cost: run 1 50,295 tokens, 16 tool uses, 35 s (from the agent's returned usage)
- Nothing run or written. Stop reason: the role rule (reference codes via run-oracle only; stop on shared code). F-B
  needs fork code in the sampler (convert_mesh), the gate-P4 CPU run, and bc9_counts; a convert_mesh fault would
  shift F-B and the GPU build together.
- Proposed independent checks: numpy-only band mask from the raw mesh vs the sampler (run-oracle); stock-KELP
  boundary run of the same starts compared per id / BC9-style counts.
- Conductor: F-B is fork-built by the approved contract (v1.78 F-B row, D-162; ordered D-180 D), as F-C / F-W / F-G
  were. Addendum 1 grants a written exception for this task; common-mode note goes in PROVENANCE.md. The independent
  checks go to the human as an optional report-only item. Run 2 spawned.

## Run 2 — STOPPED at finalize (~/data/golden/p5 is chattr +i)
Cost: run 2 64,091 tokens, 32 tool uses, 475 s (from the agent's returned usage)
- Release draw (main e29820a0): n_eligible 5328; release_t set to 0.0; sha256
  452b7d30924fb45bc6647c6b7e9b24c6a98e1f0b94a2bfe9bd96e31f214079c2 (second draw identical); sampler d4bdb470, file
  sha256 29ad2ac3…3d0b; mesh sha256 296c1ed8…7e8b.
- CPU run at gate-P4 (wt-gate-P4, parcels asserted from its src/): exit 0, 369.2 s run, peak RSS 5,639 MB (cap not hit).
- Scratch /home/danliba/oracle-scratch/p5o1b/: traj.parquet 117,530,123 B (20f40d67…4bbf), final_state.npz
  3,801,742 B (0d1e52f5…e448), release file.
- bc9_counts: code_pairs 1/0 81,228, 3/1 18,771, 3/2 1; land 2; open_edge_exit S 6,073 N 6,412 W 6,287;
  outside_other 0; partial_bottom_at_t 5,080; partial_bottom_entries 15,079 (sums check by hand).
- Block: `OUT.mkdir` PermissionError — /home/danliba/data/golden/p5 is immutable (chattr +i, set at P5-O1 approval);
  agent did not lift it (correct). oracle/p5_cpu_boundary.py written, uncommitted (release / run / finalize parts).
- Remaining: finalize, PROVENANCE.md (common-mode paragraph), freeze golden, check, commit. No CPU rerun needed.
- Conductor: lifting chattr on ~/data is the human's (conductor never edits ~/data) -> asked human.

## P5-O1b2 — finalize (2026-12-11) — PASS
Brief: briefs/P5-O1b2-oracle-keeper-fb-finalize.md · Cost: 46,153 tokens, 18 tool uses, 228 s (from the agent's returned usage)
- Scratch inputs verified by sha256 (release, traj.parquet, final_state.npz; checks/*.json present). No rerun.
- Script oracle/p5_cpu_boundary.py rewritten (Write) only for the recorded finalize command and two docstring lines
  (finalize runs through orchestra/bin/run): sha256 7f172113… -> 42ec3cfb0fc6d584383d90ec75e3d7d2d941a1429b94a73cb857a05c7404daa2.
- Finalize: one run, "all self-checks ok: True" (7/7). PROVENANCE.md written: common-mode paragraph, D-187 checks
  (P5-O1c 5d6a72bd band = fork 5,328; P5-O1d 1ff2b6b8 stock KELP = F-B codes / counts, ALIVE positions bit-identical).
- ~/data/golden/p5/cpu_boundary/: release_layout_c_100000.npz 3,200,982 B 452b7d30…; traj.parquet 117,530,123 B 20f40d67…;
  final_state.npz 3,801,742 B 0d1e52f5…; PROVENANCE.json 7,203 B dbabcc37…; PROVENANCE.md 5,218 B b6810056….
- bc9_counts: 1/0 81,228; 3/1 18,771; 3/2 1; land 2; open edge S 6,073 N 6,412 W 6,287; outside_other 0;
  partial_bottom_at_t 5,080; entries 15,079.
- freeze golden: 142 files; check: manifests OK (conductor re-check OK; cpu_wrap/ gpu_ref/ still +i).
- Noted: PROVENANCE parcels_version "unknown" for gate-P4 (cosmetic; commit 667b2634 recorded). Independent checks do
  not cover traj.parquet (common-mode, recorded).
- Unapproved, unlocked: human approval + `chattr +i` pending (checkpoint 2).

## P5-O1b3 — PROVENANCE.md approval and scope (D-204), 2026-12-11 — PASS
Brief: briefs/P5-O1b3-oracle-keeper-fb-provenance.md · Cost: 17,375 tokens, 7 tool uses, 130 s (from the agent's returned usage)
- PROVENANCE.md only: "UNLOCKED and UNAPPROVED" -> D-204 approval text; new section "Approval and scope (D-204)"
  (P5-O1c start band; P5-O1d codes + BC9-style counts; traj.parquet and all positions regression-only; mesh adapter not
  covered). sha256 b6810056… -> 6c3f079c29fd36de96c40c84cea0fbd590381bdc64260ceae91d09ee50e2b82f. Run after gates P5 ended.
- freeze golden 142 files; check: no golden mismatch (2 tests-manifest lines = P5-T1v contract text, cleared by
  P5-T4k's freeze). Re-lock by the human pending.
