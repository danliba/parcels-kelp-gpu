# P4-T5a — architect — OPEN-75..OPEN-81 written into the contract (D-142); D-143

Cost: 141,491 tokens, 81 tool uses, 402 s.
Conductor check: tolerances.yaml and gates.yaml parse; the diff only appends text to the FK4, FK11, GS1, F-C rows, the
part-B math-mode paragraph and one tolerances.yaml header line (the old text is kept); no number changed. Full change list
in DECISIONS D-143.

Summary:
- MERGE_SPEC: :87-92 status sentence; :534-556 change log; :2457 FK4 test idea (start state from p2 start_h000.npz);
  :2464 FK11 note (what the IR scan can and cannot detect on numba-cuda 0.30.4; (4) plants a float32 math.cos kernel or
  reads NVVM options / PTX); :2721-2726 enforcement note; :2748-2754 rows OPEN-75..81 (decided, D-142); :2797 GS1
  (APPROVED CHANGE: deletes only even particle_id at age >= 43200 s; 72 steps run; peak 2,000,000 unchanged); :2903 F-C (2)
  field meanings.
- tolerances.yaml: :12-13 header, :185-194 change log, :1782-1788 P4.G4.3 time_blend start-state clarification.
- gates.yaml not edited (no GS1 count there).
- Left for a later one-word clarification (not in the brief): v1.48 FK10's test idea says "the source scan of FK11 (2)";
  the source scan is FK11 (3).
