# P6-T1g architect report: CP2 answers (D-276) as dated precision notes, MERGE_SPEC v1.97
Brief: briefs/P6-T1g-architect-cp2-precision.md · Saved by the conductor from the agent's final message (condensed; the
full sentence list is in the diff of the commit that carries this report).

## Result: done (texts only)
- Every change is marked "2026-12-17, P6-T1g, reason D-276 Qn" with the "was" trail.
- No tolerance number, P gate, kind, suite or gpu flag changed. One report-only entry was added: G6.4b, kind R.
- No guard refusal. Nothing was run.

Files written: MERGE_SPEC.md, gates.yaml, tolerances.yaml, orchestra/drafts/ORCHESTRA-phase6-section.md,
src/parcels/gpu/bio/interfaces.py (docstrings only).

## Per item
- **Q1, VG5a (c)(3) / (4) / (d) / (f):**
  - Coastal-adjacent starts, with no run-based selection: P6-O4's design, 807 elements, 3,164 starts.
  - Group (4): dry-ring starts at T points other than S7's, z = 5 m, t = 0; aim 100, at least 50.
  - Ring counts use find_elements on lon / lat, never soa__elem.
  - The dry-ring and S7 starts stand for the beaching cases (D-274's parked reading).
  - Layout below.
- **Q2:** TS2 closing sentence: OPEN-P6-7 "neighbours" closed (single water cell).
- **Q3:** RW6 fold(z) = z (no arithmetic) if 0 ≤ z ≤ H_e, else the old formula. The RW3 identity sentence is added. DV4 /
  DV6 never mention the fold and are unchanged. rw_reflection gains "every in-range z bitwise unchanged".
- **Q4:**
  - KZ5 / rw_well_mixed gain the known-risk sentence; 0.07 is kept.
  - New G6.4b `rw_well_mixed_production` (R, gpu false): abs / rel null, report-only, run by a driver outside pytest.
  - New OPEN-P6-23 (production values). Superseded by D-278 (no values; a sweep instead); P6-T1h closes it.
- **Q5:**
  - SN1 (12 dates = first of each month 2013, box corners and centre).
  - SN2 + IF5 (5) (glamt / gphit from the derived mesh file; pending with B3).
  - RW4 (K'' read literally, float64, no FMA).
  - KZ2 (F-KZ facts: votkeavt float32, _FillValue 1.0e20).
  - KZ3 (the three counts are disjoint: land → negative → outside-valid).
  - TS2 / TS4 (raw values finite in the upper levels, NaN below; T2d readings (i) and (ii) confirmed).
  - IF4 (float32 = Arrow "float"; exact comment texts given).
  - VG7 G-3 (no run-path switch; the replay driver passes capture via device_step) and G-2 (permute a checkpoint copy's
    soa__* / bio__* members with one seeded π, resume both copies, compare per particle_id).
  - v1.97 rows table.
- **Q6:** VG1a accepted.

## F-OFF layout (VG5a (f))
- **Groups:**
  - (1) W10, ids 0-9999.
  - (2) F-E, ids 10000-10107.
  - (3) coastal-adjacent, from 10108, in element order.
  - (4) dry-ring starts, after group (3).
- **release.npz** (id order, allow_pickle=False):
  - particle_id int64;
  - lon / lat / z / t_release_s float64;
  - group int8;
  - subgroup unicode;
  - elem_start int64;
  - ring_start bool.
- **PROVENANCE.json, top level:**
  - n_total, n_w10, n_fe;
  - n_coastal_adjacent, n_coastal_adjacent_elements;
  - n_dry_ring_starts (≥ 50), n_dry_ring_elements;
  - id_ranges.
- **PROVENANCE.json, per cpu / cuda:**
  - n_dry_ring_starts_in_ring_t0 and n_dry_ring_starts_in_ring_s72 (both ≥ 50, equal to n_dry_ring_starts);
  - n_s7_in_dry_ring_s72 (≥ 3);
  - n_coastal_adjacent_in_ring_any (recorded only);
  - n_outside_by_edge {S, N, W}, n_out_of_bounds;
  - n_beached 0, n_dead 0;
  - ring_count_method; commit, configuration and launch counts.
- **Key map for the draft test:**
  - n_arrivals → n_coastal_adjacent;
  - n_arrivals_in_dry_ring → n_dry_ring_starts_in_ring_s72;
  - n_s7_in_dry_ring → n_s7_in_dry_ring_s72.

## Not done / for the conductor
- IF4 follow-up: parcels/kelp/io/interfaces.py and parcels/gpu/device/interfaces.py comments are outside the write set.
  To be assigned at the latest with B2.
- YAML parse not run.
- Test alignment (test-engineer).
- F-OFF r2 build (oracle-keeper).
- Q7 (not a contract edit).
- The ORCHESTRA draft was edited ("v1.82-v1.96" → "v1.82-v1.97" ×3; new G6.4b table row). The section is already in
  ORCHESTRA.md (bc26abd1), so these edits now reach the human only as text (conductor note).

## Conductor checks
- Diff scope: the 5 files above.
- Stub change docstring-only.
- Stub imports: 31 / 16 names; `import parcels` OK.
- The only new abs / rel lines are the G6.4b nulls.
- Guard log: my read-only YAML parse was refused (its text names a contract file). It was not redone: no read exception
  covers a parse. The parse is left to check.py in the suite run.

Cost: 300,548 tokens, 149 tool uses, 772.8 s (agent usage).
