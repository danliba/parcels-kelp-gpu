# P6-T1l — architect: PROPOSAL (no contract edit) for the biology kernel's parameter-space overflow and the open B1+2 questions

Read orchestra/briefs/_phase6.md first (incl. the D-285 MISMATCH RULE).

## Goal
P6-B12a2 found that the BS6 hooked variant does not compile on the GTX 1060 (sm_61):
- NVVM reports "Formal parameter space overflowed (4914 bytes required, max 4096 bytes allowed)".
- The skeleton is ~2,922 B. The BS6 biology block is ~1,992 B, of which the BioCapture arrays + cap_on are ~792 B.
- Evidence: orchestra/reports/P6-B12a-numerics-engineer.md (P6-B12a2 section) and the engineer's options (a)-(e).

The blocker must be solved for EVERY later task, not just 1+2:
- B3 adds the sun table (SN2);
- B4 adds the Kz slot arrays (kz, kz_nsub for both bracket records, KZ7);
- the limit is 4096 B on sm_61, the test machine.

Write a DECISION PAPER for the human, as your final message. Do NOT edit the contract. It covers:
1. **Parameter-space design.** A per-argument byte budget of today's block (Numba's array argument size on this numba-
   cuda version, if you can read it from the source; otherwise use the engineer's numbers) and the B3 / B4 additions.
   Then at most 3 options with bytes, margin after B4, and contract rows touched. Possible options: packing (capture
   into one array, tables into one buffer, scalars into a device array), an arena, or a different kernel structure
   (e.g. the biology step as a separate kernel after the step, like FK12's tracer kernel, with the consequences for
   BH1-BH7 / BS6 / the order of operations / bitwise CPU = GPU / D-103). Add a recommendation. Keep everything the
   human approved (water-only T, bitwise CPU = GPU, no transcendental on the device, float32 bio_temperature, 24 B
   biology slot bytes).
2. **fmod in the scan twin.** The engineer declared fmod an external device function in scan_twin_ptx (the FK11 (1)
   mechanism of the grid twin); production calls __nv_fmod (FK11 (2) set). Is that allowed under FK11 (1) / MB4
   ("the FK8 wrappers are not called by biology")? If not, give the alternative.
3. **TS4 / BS8 (4) NaN store wording.** The contract says "a store of the float32 constant 0x7FC00000, no conversion",
   but that compiles to mov.f32, which is outside FK9. The engineer uses one cvt.rn.f32.f64 of NAN64 (MB3), with the
   same bits. Propose the text change.
4. **The n_nan_t_steps device counter (8 B)** is allocated outside the ledger (P4.G4.4 ledger_equals_plan). Propose
   how the plan and the ledger account for it. Combine this with P6-IF12's Q2 (b): with biology=True, how do
   soa_bytes / total_bytes and the static bytes count the 24 B per slot and the counter?
5. **P6-IF12's Q1, Q3, Q4** (orchestra/reports/P6-IF12-architect.md): give your recommendation for each in one line.
For each item, give the exact rows and interface names that would change, so the human can approve with one line each.

## Files to read
- orchestra/reports/P6-B12a-numerics-engineer.md, P6-IF12-architect.md.
- MERGE_SPEC.md: BH1-BH7, BS6, BS8, BS10, TS4, MB1-MB7, FK8-FK12, DS7, the P4 ledger / plan rows, SN2, KZ7, IF4,
  IF5, the test map (G6.5 / G6.7).
- The engineer's code, read only: /home/danli/parcels-gpu/.claude/worktrees/agent-ace5d6ca37d0604b4/src/parcels/gpu/
  cuda/bio/_biodev.py and gpu/bio/_bcore.py.
- numba-cuda's kernel argument handling in the environment, if needed (read only).

## Files you may write
None. The paper is your final message; the conductor saves it as orchestra/reports/P6-T1l-architect.md.

## Budget / out of scope
- Budget: 1 pass; keep it short.
- Out of scope: contract edits, numbers of tolerances, implementation.
