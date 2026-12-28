# P6-T1q architect: trilinear temperature and egg development in the contract (v2.02 proposal)
Read orchestra/briefs/_phase6.md first.

**Goal.** Put D-308 (orchestra/DECISIONS.md, the human's words) into the contract in ONE small pass, so that tests and code can follow the
same day. The science is decided: do not reopen it. Edit rows in place with the usual change note; no rewriting of history.

**Read.** D-308, D-307, D-285, D-273 M2 / M4, D-267; MERGE_SPEC BS3, BS4, BS8-BS12, BC1, TS1-TS6, GR1-GR6, LT1-LT5, BO1, BO2, BO8,
MB1-MB5, IF3, IF5, VG1, VG1a, VG5, VG8 and gate rows P6.G6.1, G6.2, G6.5; src/parcels/gpu/bio/_bcore.py (`_sample_t`, `_bio_b`), _bio.py;
gates.yaml, tolerances.yaml group P6.
**Write.** orchestra/contracts/ (MERGE_SPEC.md; gates.yaml / tolerances.yaml only if a row's text would be wrong), docstring notes in
src/**/interfaces.py only if D-205 practice needs them. No other file.

**What the contract must state**
1. Temperature: bilinear horizontal between the 4 surrounding T points (glamt, gphit are separable on this mesh: checked, spread 0),
   linear vertical between the two T levels, linear in time by TS3. Fix the operation order (bitwise CPU = GPU, MB rules). No T-cell
   option. Same end position as today.
2. Boundaries: design nothing. Say in one or two sentences what falls out of the simplest code: land T points are NaN after `read_tsw`,
   so a stencil that touches one gives NaN; what an index at the edge of the levels gives above the first T point and below the last.
   Keep TS4's existing failure state (counted, larva unchanged by temperature rules) for a NaN T. No tests of boundary behaviour. The run
   must let us count the LARVAE that reach a case (coast, surface, floor): say where that number comes from (output columns or counts).
3. Eggs: D(T), F, hatching, L = 0, the hatching step (L = length at hatch, then GR1's growth in that same step), settings a, b, c, d,
   i and the length at hatch; which old keys go (length_init_mm, ...). BC1 forms. G1's settings (C1 + C2·T_thres = 0) must be valid.
4. CPU = GPU bitwise for exp(b·T): T differs per larva and step, so it cannot come from the host per larva. Prefer the smallest way: the
   constant part (a, c, i, d) on the host, and one shared exp built from the `_rn` helpers with fixed coefficients; or a host table in T.
   State its accuracy, and that D(T) must match the nine values of D-308.
5. Bytes: the columns are at 24 of 24 B. Conductor's idea, yours to check: L is unused in eggs, so F can live in `bio_length`'s 8 bytes
   while stage = 1 (0 extra bytes); output and restart must then never show F as a length (L is written as 0). If that does not work, say
   what it costs.
6. Lethal rule unchanged, eggs included. Age from release unchanged.
7. "Beaching recorded, not a death": the smallest way to record it (for example cause code 2 while the stage stays > 0, and what a later
   death does to it). What a beached larva does next stays as today (`beaching` false: it stays in the ring).
8. Kernel parameters: limit 4,096 B on sm_61; main has less than task 4's 3,832 B, and task 4 will be merged on top. Give the new total
   with task 4.
9. v_max = 0 and Kz = 0 stay settings; no change to migration or mixing rows. Do not touch the open items S1, T1, T2, R1-R3.

**Tests.** List per clause what changes in the test map: which existing tests become wrong and why, and the few new ones (linear field
reproduced exactly up to rounding by an independent reference; constant-T hatching at 12-24 °C within one Δt; F and the lethal counter
independent; CPU = GPU bitwise). Prefer references computed in the test: no new golden data unless unavoidable (it needs the human's
sudo lock). Biology off must stay bit for bit as it is (BS14).

**If D-308 leaves something open or conflicts with a row:** do not choose silently. Write the simplest reading as PROPOSED, and list it.

**Out of scope.** Code, tests, bench/, tasks 3 and 4, recruitment, Ichthyop texts.
**Budget.** One pass.

**Report** (final message; saved as reports/P6-T1q-architect.md): rows changed; a list "for the human", at most 8 items, each one plain
sentence with your proposal; bytes per slot; parameter bytes; tests that change; anything larger than a small change.
