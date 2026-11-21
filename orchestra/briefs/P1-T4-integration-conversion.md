# P1-T4 Conversion layer (G1.1) — integration-engineer (sonnet, medium), worktree
Goal: implement the Phase 1 conversion layer of contract v1 (MERGE_SPEC v1.1, v1.2, v1.6, v1.7, v1.8) so that suite
`conversion` passes 87/87 and G1.2 (data suite) stays 35/35. Implementation module: src/parcels/kelp/_conversion.py (parcels.kelp._conversion) (MERGE_SPEC v1.8,
P1-T1e); it provides every name that src/parcels/kelp/interfaces.py binds (signatures, shapes, dtypes, units and
docstrings of the stubs are the contract). Add src/parcels/kelp/__init__.py (empty, or importing only .interfaces; never the implementation module, never `kelp`). The implementation must not import parcels.kelp.interfaces; define all 11 contract names with exactly the stub signatures (KelpLayout frozen, same fields/defaults, properties pad_cols, pad_row, shape, c0, ni; ConvertedMesh same fields), or the v1.8 binding raises ImportError (P1-T1e report "Inputs for BUILD").
Rules from the contract you must follow exactly: regional layout only, periodic/folded refused (OPEN-1); element
(j, i) = node-cell (yi, xi) + 1; operation orders (u*e2u)*e3u, area = e1t*e2t, volume = area*e3t; KELP compact partial
levels; land decoding L1-L4 incl. the north-edge rule of D-046 (count the decoded faces into the result); land/below-floor
values of e3b/e3u/e3v as v1.6 states; never open the raw GLORYS zgr (derived mesh only); no `import kelp` anywhere (PK3).
Iterate: `orchestra/bin/run python tests/check.py suite conversion --task P1-T4 --budget 5` (and once at the end
`... suite data --task P1-T4`). Use literal absolute paths of your worktree in Bash commands that write files.
Files to read: orchestra/briefs/_common.md; orchestra/contracts/MERGE_SPEC.md v1.0-v1.8 and sections 3, 4, 8;
tolerances.yaml P1.G1.1; src/parcels/kelp/interfaces.py; tests/contract/conversion/*.py and tests/contract/p1lib.py (read
only: what is checked, never edit); src/parcels/convert.py:296-420, src/parcels/_sgrid/core.py:36-80, 360-420 (SGRID side
for face_velocities_from_sgrid). KELP sources only as the contract cites them (E/kelp/readers/nemo/_layout.py, _mesh.py,
_vertical.py, reader.py:187-210, 700-760) — reimplement, do not import; keep KELP's licence header on copied logic.
Files you may write: src/parcels/kelp/** except interfaces.py. Not tests/, not orchestra/, not src/parcels/gpu/.
Tests that must pass: conversion 87/87 (expected ids tests/contract/expected_ids/conversion.json); data 35/35.
Suite time well under 60 s (report it).
Attempt budget: 5 per failure signature. Dependencies: step-3 bundle committed on main (8c2db46e). Parallel with P1-T5
(numerics, src/parcels/gpu/; no shared files).
Out of scope: W (P1-T5); G1.3/G1.5 reports; Phase 2 kernels. Contract gap: stop and report, do not guess.
Report path: final message -> orchestra/reports/P1-T4-integration-engineer.md (ORCHESTRA.md section 8 template; do not
write it to disk). Commit on your worktree branch; include the branch name and commit hashes.
