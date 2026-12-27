# P6-B3m integration-engineer report: T-cell coordinates on the converted mesh (task 3, first step; IF5 (5))
Brief: briefs/P6-B3m-integration-engineer-tcell-coordinates.md · Saved by the conductor (condensed). Branch
worktree-agent-aebb979b4b7cd0d2e, commit 01d56d11 (on 959947cb). NOT MERGED (merges with task 3).

## Built (src/parcels/kelp/_conversion.py only; reviewed by the conductor)
- `mesh.glamt`, `mesh.gphit`: float64 (ny, nx), degrees, the derived mesh file's values, read once in `convert_mesh`.
- Un-annotated class attributes (default None) on `ConvertedMesh`, set with `object.__setattr__`: not dataclass fields, so
  fields, order, equality, repr, constructor and the binding check are unchanged.
- A mesh file without the variables converts as before, attributes None.

## For P6-B3a
- Refuse in `sun_table` when either attribute is None; check the shape there against (ny, nx).
- `dataclasses.replace(mesh, ...)` does not carry the arrays (the copy has None). No such copy in the run path.

## Results (counts checked by the conductor)
conversion 183/183 (0000000111), mesh 13/13 (0000000112), biogpu -k g610 8/8 (0000000113).
Scratch check: both arrays bitwise equal to the Peru mesh file.

## Guard check
No refusals.

Cost: 74,020 tokens, 32 tool uses, 290.1 s.
