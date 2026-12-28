# P6-B8n numerics-engineer report: trilinear temperature, egg development, beaching recorded (v2.02, D-308)
Brief: briefs/P6-B8n-numerics-engineer-trilinear-egg.md · Saved by the conductor (condensed; the whole diff read, results checked).
Branch p6-b8n: 7471b47c (code), **2ac11f78** (scan fix). NOT MERGED. The G1 / G2 runs use trial a0a368ca = this + tests + Exp B scripts.

## Results
| Suite | Commit | Result | Id |
|---|---|---|---|
| gpu -k "g43 or g44" | 2ac11f78 | 78/78 | gpu/0000000154 |
| bio (full) | conductor's trial a0a368ca | 206/237 | bio/0000000157 |
| biogpu (full) | conductor's trial a0a368ca | 41 pass, 9 fail, 4 skips | biogpu/0000000155 |
The agent's own trial 60a110a2 gives the same (bio/0000000156, biogpu/0000000158).
Failures: bio 26 and biogpu 9 = NotImplementedError of tasks 3 and 4; bio 5 = the retired T-cell tests; the skips = no prototype data yet.

One real failure, fixed: the scan of compiled kernels found `max.f64` in the length class of the lethal rule. It is now two compares with the same
result. Tasks 3 and 4 can meet the same trap.

## Numbers
- Linear field: largest difference 8.1e-15 degC (limit 1.0e-12, D-313).
- Constant temperature, first step end with F >= 1 against D(T): 15 degC 57.000 / 56.719 h; 16 degC 54.667 / 54.604 h; 17 degC 52.667 / 52.568 h.
  Same for G1 and G2; all within one step (0.333 h).
- Plan = ledger: 818,576,556 B with biology (Peru, 2.5 M larvae); 139 B per slot unchanged; bio_t_axes 6,504 B.
- Kernel parameters 3,600 of 4,096 B, computed from the signature, NOT read from the PTX.

## Open
- Beyond the contract: setup refuses a mesh with fewer than 2 T points along an axis (the rule would read outside the arrays). For the next contract
  edit; no effect on the Peru mesh.
- Its note on bench/expb is already covered by P6-B8i.

Slip: commit 2ac11f78 has a co-author line. Guard check: no refusals.
Cost: 257,189 tokens, 119 tool uses, 3,737.6 s.
