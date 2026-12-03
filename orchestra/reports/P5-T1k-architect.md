# P5-T1k P5-T4b contract questions; element-lookup accessor (D-176) — architect (opus, high)
Brief: briefs/P5-T1k-architect-t4b-questions.md · Main checkout (no branch) · Commits: committed by the conductor
Cost: 255,239 tokens, 96 tool uses, 787 s (from the agent's returned usage)

## Result
PASS: questions 1, 2, 3, 5, 6 answered; new accessor GB8 added; no OPEN. Conductor checks: YAML parse OK; the
backend stub parses and imports, `_CONTRACT_NAMES` = GridBackend, resolve_grid_backend, grid_backend_names,
ElementLookup, kelp_element_lookup.

## What changed
1. AO4 (and its test idea): the patch point `pyarrow.parquet.ParquetWriter.write_table` is confirmed.
   - Each write, an empty write included, is exactly one call on that file's writer instance, in output-time order.
   - No other write_table call is made during a KELP-path execute.
2. New v1.78 paragraph "F-B layout" (F-W conventions):
   - files: release_layout_c_100000.npz, traj.parquet, final_state.npz, PROVENANCE.json (+ optional .md);
   - PROVENANCE keys: code {tag, commit} (fork build only), sampler {...}, release_file, run_config, inputs, files,
     and bc9_counts {...} with two self-checks;
   - the oracle-keeper computes the counts by GB8's rules with gate-P4's convert_mesh / build_step_mesh /
     find_elements;
   - pointers in the F-B row, BC11, P5.G5.7 reference_content and P5-O1b.
3. SK5 (3) / (4): the observable forms are stated and no accessor is needed. A write "needed room" iff it wrote more
   particles than n_FREE at the previous sample. (4): after such a segment, no RETIRED slot holds an id deleted before
   it. The test must show at least one write needed room.
4. New row v1.75 GB8, with `kelp_element_lookup(pset, lon, lat, z) -> ElementLookup` in
   src/parcels/gpu/backend/interfaces.py:
   - ElementLookup is a frozen dataclass: elem, dry_ring (elem >= n_wet, S7), j / i, k (from zw),
     partial_bottom (CV4 rule);
   - needs a set that has run on the KELP path, else ValueError; no CUDA, no side effects;
   - implementation parcels.gpu.backend._registry; owner integration-engineer, P5-I1;
   - in this file because the lookup is grid-specific and GB4 lets only the registry import grid modules;
   - BC9: every count is computed with it; "within one cell of the edge" = element row / column j == 1, j == ny−1,
     i == 1, counted once in that order;
   - also changed: BC11, notes in CV4 / CV5, the v1.78 interfaces table (backend row GB1-GB8), test map G5.7, P5-I1.
5. AO6: a failure at the last write of an execute surfaces from that execute. The file is closed, then the error is
   re-raised chained, naming t=; execute never returns normally after a failed write.
6. Text-only edits:
   - tolerances.yaml: P5.G5.3 writer_error_and_mode, P5.G5.4 leaked_slots, P5.G5.7 reference_content /
     boundary_parity;
   - gates.yaml: the G5.3, G5.4 and G5.7 notes;
   - headers and change logs; D-177.

No number, threshold, metric, gate, kind, suite, gpu flag, report path, test path or test id changed.

## Tests
None run.

## Attempts
n/a.

## Contract issues
None.

## Out of scope, noticed
For P5-T4d unless stated:
1. G5.4 needs one non-vacuity assertion: at least one write needed room.
2. GB8 on the GPU run's set must be called inside the cached run_gpu, before the set is deleted. GB8's own checks
   should not depend on the `fb` fixture, otherwise they skip while F-B is absent. They are judged at P5-B2.
3. _boundarylib's loose checks (any 40-hex sampler commit; any integer under a "count" key) can be narrowed to
   sampler.commit and bc9_counts.
4. _boundarylib.band_problems uses e3b != dzw rather than CV4's 1e-4 rule; ElementLookup.partial_bottom can replace it.
5. BC9 also says the case 2 driver (G5.6, P5-I1) computes its counts with GB8, so the definition is single. This goes
   slightly beyond the brief; the conductor accepts it as wording that keeps one definition, and flags it to the human.
