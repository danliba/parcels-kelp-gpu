# P2-T1a Contract v1 amendments from D-048 — architect (opus, high)
Brief: briefs/P2-T1a-architect-d048-amendments.md · Main checkout (no worktree) · Commits: none (draft, uncommitted until checkpoint 1)
Cost: 148,453 tokens, 96 tool uses, 628 s (conductor, from agent usage)
## Result
PASS (draft) — every D-048 / audit item written as DRAFT "pending human (checkpoint 1, Phase 2)"; no P0/P1/P2/P4/P4b
number, metric, subset, horizon, test path, gate membership or signature changed; no new stubs; DECISIONS.md untouched.
## What changed
1. Production W default (D-048 item 2): MERGE_SPEC OPEN-3 note :302; v1.5 header :397-400; W7 :409; W8 :410 rewritten
   (keyless config gets the default per key: w_source -> continuity, w_surface -> fixw; out-of-enum value -> ValueError
   naming the key; resolved pair in run metadata; continuity + residual set explicitly in P2.G2.1/G2.2, the KELP
   per-step / edge-case / bracket fixtures, any later G2.x KELP comparison, the G1.3 re-run, P4/P4b fixture comparisons;
   the production pair is gated at W-field level, P2a.G1.4a). gpu/interfaces.py WSource ~:77, WSurface ~:87, w_at_seam
   ~:278-291 docstrings (source/surface stay required; the run config applies the default). gates.yaml G1.3 note ~:210,
   tolerances.yaml :535-536 one sentence each. Run-config resolver stub left to P2-T1b.
2. G1.5 consequence: MERGE_SPEC v1.1 header :316-317, new row H8 :328 — general search is the reference; an
   analytic-index search only if the mesh passes the P1.G1.5 metrics computed at load, its index is a hint / candidate
   accepted by the general containment test (edges, corners, out-of-range -> general search), local coordinates from the
   general routine, fallback not switchable in a gated build; result bit-identical; gated in the phase that adds the
   fast path. gates.yaml G1.5 note ~:242.
3. Audit I2-1: MERGE_SPEC v1.5 W11 :412 (w_at_seam FIXW == surface_fix(w_src, d, H, nlev)[0] bitwise everywhere,
   RESIDUAL == w_src, for CONTINUITY and FILE; inputs not modified; id W10 skipped, it names the time window). New
   tolerances key P2a, entry P2a.G1.4a.seam_fixw_equals_surface_fix (tolerances.yaml:989; test
   tests/contract/wfield/test_g14a_seam_fixw.py; abs 0, rel 0, max, records {0, 10}). New gates group P2a gate G1.4a
   (gates.yaml:265; wfield, P, gpu false). v1.17 M6 :764: fixw on the production path; GPU w_at_seam(continuity, fixw)
   to be added to P4.G4.1 w_field by the Phase 4 contract step (text only).
4. Audit I6-1: MERGE_SPEC v1.7 L5 :468 — stored dtype must be float32/float64; scale_factor != 1 or add_offset != 0
   refused regardless of dtype (identity accepted). decode_land checks dtype; face_velocities and
   face_velocities_from_sgrid check dtype + attributes (.attrs and .encoding); the Phase 2 T/S/W reader (named by P2-T1b)
   both. ValueError containing "packed", the variable (kind) and dtype/attribute. Entry P2a.G1.1a.packed_forcing_refusal
   (tolerances.yaml:932; tests/contract/conversion/test_g11a_packed_refusal.py; boolean); gate P2a G1.1a (gates.yaml:252).
   kelp/interfaces.py docstrings decode_land :195-200, face_velocities :224-229, face_velocities_from_sgrid :236-240.
5. Audit I6-2: MERGE_SPEC v1.5 W9 :411 drafted as REFUSE (OPEN-21 (a)): w_from_continuity (flux_u, flux_v, area),
   surface_fix (w, d, H), column_depth / interface_depth (zw, e3b), w_at_seam (w_cont, d, H) must be float64, nlev an
   integer dtype, else ValueError naming the argument and "float64" before any arithmetic; w_file_up float32 or float64,
   widened once; fixw_* oracle functions not covered; no signature change. v1.17 M3 :761. Entry
   P2a.G1.4a.seam_w_input_dtypes (tolerances.yaml:1022; tests/contract/wfield/test_g14a_dtypes.py; FILE float32 vs
   float64 bit-identical). gpu/interfaces.py docstrings ~:155-160, ~:168, ~:176, ~:190-196, ~:288-291.
6. Audit I2-2: MERGE_SPEC v1.7 L3 :466 — exception only for V at row ny-1, k < face_levels_v[ny-1, i], raw NaN only;
   refused at U[:, ny-1, :], V[:, 0, :], U[:, :, 0] and every interior face; U/V[:, :, nx-1] have face level 0 (rule 4).
   Entry P2a.G1.1a.north_edge_exception_v_only (tolerances.yaml:960; tests/contract/conversion/test_g11a_north_edge_v_only.py).
   face_velocities docstring kelp/interfaces.py:218-222.
7. Text: I1-1 L3 now cites test_g11_land_decoding.py::test_north_edge_nan_to_zero_count_recorded (P1-T3b); I8-2
   gates.yaml G1.4 note ~:231 (W tests depend on G1.1's decode_land, also P2a G1.4a); gpu/interfaces.py module docstring
   :39-42 corrected.
Housekeeping: MERGE_SPEC status :5-6, change log :61-72, v1.7 header :455-458, v1.8 :480-484, v1.17 :749-751; new
v1.22 :837 (amendment index, OPEN-21, OPEN-22). Change logs tolerances.yaml :51-56; gates.yaml :38-43 (group comment
:44-47; naming rule :50-51 "[a|b]"); gpu/interfaces.py :31-37; kelp/interfaces.py :22-26.
## Tests
None run (architect has no Bash). YAML style checked by eye (">-" blocks).
Conductor checks after return: (1) P1 wfield tests pass float64 to the W9 functions (fixture contract float64,
p1lib.py:262 widens the file W; the float32 assert at test_g14_surface_floor.py:146 is fixw_reproduce, not covered by
W9) — OPEN-21 (a) does not break a closed P1 test. (2) check.py `gates <phase>` reads any gates.yaml key
(tests/check.py:291-294), so group P2a works.
## Attempts
n/a (no check.py runs).
## Contract issues
- OPEN-21 float32 / non-float64 input to the seam-W functions: (a) refuse, ValueError naming the argument
  (RECOMMENDED; inputs are float64 by contract, float32 means upstream float32 arithmetic, v1.17 M3); (b) widen
  exactly at entry (hides the upstream error; the audit probe showed results differ). If (b): W9 and seam_w_input_dtypes
  become "equals the float64 call bitwise".
- OPEN-22 where the D-048 checks are gated: (a) new group P2a (G1.1a, G1.4a), judged with the Phase 2 gate, runnable
  earlier (RECOMMENDED); (b) fold into P2; (c) reopen P1 (excluded, gate closed).
- Settled without OPEN: defaults per key; identity scale/offset accepted; ValueError for refusals; nlev any integer width.
Proposed DECISIONS text (D-050): see the conductor's DECISIONS entry.
## Out of scope, noticed
- Stale "CONTRACT ISSUE" docstring tests/contract/conversion/test_g11_land_decoding.py:125-127 (I1-1; test-engineer).
- src/parcels/gpu/_wfield.py:59,66 enum docstrings still "Default: none until the human decides" (numerics-engineer;
  imports unaffected).
- Not checked: tolerances P1.G1.5 text may still say "informative"; MERGE_SPEC v1.8/v1.9 text on W task parallel to G1.1.
- Reads beyond the listed ranges (MERGE_SPEC :299-318, :776-803; P1-AUDIT :293-306; PHASE-P1 :44-99; tolerances
  :60-77, :380-389, :450-539, :678-689, :834-848, :884-913; kelp/interfaces.py :1-40, :110-134) — needed to place edits.
- For P2-T1b: name the run-config resolver and the T/S/W reader (W8, L5); OPEN numbering from OPEN-23; parity keys
  explicit in every G2 entry; P2a separate from P2 unless OPEN-22 (b).
Test-engineer inputs: test_g14a_seam_fixw.py, test_g14a_dtypes.py, test_g11a_packed_refusal.py,
test_g11a_north_edge_v_only.py (details in the tolerances entries above); W8 resolver test waits for P2-T1b's stub.
