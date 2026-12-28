# P6-O5: F-PROTO, the prototype release set for G6.7 (oracle-keeper, 2026-12-28; condensed by the conductor)
New folder ~/data/golden/p6/prototype, from the prepared run ~/bench-runs/p6-expb/proto_g1 (commit 0d414109, D-316, growth G1). `proto_problems()` returns [].

| File | Bytes | sha256 |
|---|---|---|
| release.npz (equals the source) | 7,040,986 | 55545039aebd2fe2938c9fedd0c1bc86c991783828663169728d6c130054bb5f |
| scenario.json (equals the source) | 1,662 | 67f93067875a018eb6c3a08e485ee993adb244e75fb179c6880f8ce0168fbc8b |
| PROVENANCE.json (new) | 1,101 | 37b741da41f0340ee90818273b05e4f2168173a1418e799929a39492afd013b6 |

- release.npz: 220,000 larvae, 20,000 at each of t = 0, 86400 .. 864000 s (1 to 11 October, 12:00 UTC); lat -18.49999 to -14.00001; z 0.0000017 to
  49.99998 m; no NaN; float64.
- scenario.json: 2160 steps of 1200 s, lifetime 20.01 days, output every 6 h, G1 (-0.598; 0.046), 12 / 24 degC, 24 h, vmax 0, Kz 0, seed 12345.
- Not frozen and not locked (the human's step). ~/data/golden/p6/PROVENANCE.md does not list the new folder (locked file); the folder has its own provenance.
- This is a fixed input for self-consistency tests (CPU twin = GPU, restart), not independent evidence that the results are correct.
- From now on test_g67_prototype_replay.py fails instead of skipping until P6-T2x's driver is merged.
- No guard refusals. The script named in PROVENANCE.json lies in the scratch area.

Cost: 38,433 tokens, 7 tool uses, 63.5 s.
