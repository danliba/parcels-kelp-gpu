# P2-A1 Packed-forcing refusal (P2a G1.1a, audit I6-1) — integration-engineer (sonnet, medium), worktree
Goal: implement MERGE_SPEC v1.7 L5 in src/parcels/kelp/_conversion.py so that
tests/contract/conversion/test_g11a_packed_refusal.py passes, without breaking the P1 conversion tests. decode_land
refuses non-float dtypes; face_velocities and face_velocities_from_sgrid refuse non-float dtypes and scale_factor != 1 /
add_offset != 0 (in .attrs and .encoding), ValueError containing "packed", the variable (kind) and the dtype/attribute;
identity attributes accepted; no partial result. Also the north-edge V-only rule of v1.7 L3 (already implemented; keep).
test_g11a_tsw_refusal.py belongs to P2-B2 (read_tsw in parcels.kelp.run) — it stays failing here; say so.
Also add the KELP BSD-3 attribution header to _conversion.py for the reimplemented _partial_level / face-level / nlev
rules, as _wfield.py carries it (audit I1-2; text only).
Iterate: `orchestra/bin/run python tests/check.py suite conversion --task P2-A1 --budget 5`. Literal absolute paths of your
worktree in Bash commands that write files.
Files to read: orchestra/briefs/_common.md; MERGE_SPEC.md v1.7 (L1-L5), v1.8; tolerances.yaml P2a.G1.1a;
src/parcels/kelp/interfaces.py; src/parcels/kelp/_conversion.py; src/parcels/gpu/_wfield.py:1-33 (licence header);
tests/contract/conversion/test_g11a_*.py, tests/contract/p2lib.py (read only).
Files you may write: src/parcels/kelp/_conversion.py only.
Tests that must pass: conversion: all except the 48 test_g11a_tsw_refusal tests (P2-B2); P1 87 unchanged.
Attempt budget: 5 per failure signature. Dependencies: step-3 bundle committed on main. Parallel with P2-A2 (gpu/_wfield.py).
Out of scope: read_tsw; anything outside _conversion.py. Contract gap: stop and report (D-054 pure clarifications: list and continue).
Report: final message (section 8 template; not on disk), with worktree branch and commit hashes.
