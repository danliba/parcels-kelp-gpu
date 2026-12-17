# P6-A1 F-T self-checks vs TS2 / TS4 (analysis only) — architect (opus, high)
Brief: briefs/P6-A1-architect-ts2-vs-kelp.md · No files edited

## Result
The F-T data are right; the contract text is wrong. TS2 (DRAFT r2) calls its rule "KELP's rule" but writes
k = clip(searchsorted − 1, 0, nlev_e − 1); KELP's sample_field_nemo_cgrid (oracle env kelp/numerics/nemo_cgrid.py
l. 497-542) clips to K − 1 and reads values[k, cell] for every found element (dry ones included), writing NaN itself only
where no element is found. Levels use reference interfaces zw = [0, cumsum(e3t_1d)]; the true floor is H = zw[nlev−1] + e3b
(W6), and nothing requires e3b <= e3t_1d. So in a wet column KELP reads a land level (NaN from the file) at z = H of a full
bottom cell (half-open rule) and at z in [zw[nlev], H] of a thickened bottom cell (water points).

## The 68 points (checks 1-3 are the same set) — classified by the conductor from temperature_f_t.npz
(A) z == zw[nlev_e] == H_e, floor of a full cell: 39 (all partial_bottom).
(B) zw[nlev_e] <= z <= H_e, inside a thickened bottom cell, physically WET: 22 (partial_bottom 17, interior 2, coast 1,
    halo 1, on_edge 1).
(C) z > H_e of the element KELP found, below its floor: 7 (on_edge 6, node 1) — fixture design flaw: "wet" is group
    membership; edge / node depths are drawn from the designed element, KELP may find a shallower neighbour.
Every wet point at k < nlev_e is finite; KELP == float64(rec[k_kelp, j_e, i_e]) everywhere (0 differences, NaN by bits).

## Check 4 (land_handling): the expected text is wrong, not the data
outside 20: all NaN, as expected. below_floor 40: 35 at k = nlev − 1 read finite (bottom cell thinner than the reference
layer), 5 at z >= zw[nlev] read NaN — matches KELP; no criterion was set. dry 60: 59 NaN, 1 finite in both records —
most likely a rule-4 ring cell (derived land, raw-wet T file; R6 says finite raw values at derived land pass). Expected
text should read "dry: NaN except rule-4 cells". PROVENANCE open_points[0] ("identical at all wet points") is stale.

## TS2 / TS4 vs KELP
TS2 disagrees with KELP at the 68 points (finite vs NaN) and at 5 below_floor points; its test idea ("equals KELP bitwise
incl. partial bottom cells and z = H") is false there. TS2 is silent on dry elements: nlev_e = 0 gives clip(…, 0, −1) = −1
(NumPy reads level K−1 silently; the device reads out of bounds) — must be stated under every option. TS4 ("T is NaN only
in a dry element") follows TS2, not KELP. The cases are reachable: DV5 / RW6 keep z in [0, H_e]; RW6's fold lands in
[zw[nlev_e], H_e] with positive probability in thickened cells; z = H_e exactly is possible. Under KELP's rule such larvae
get NaN T and (TS4 (a)) stop growing / freeze their lethal counter: a biological artefact.

## Options for the human (CP2; r2 was the last draft, D-267)
(a) TS2 follows KELP exactly (clip K − 1, read every found element); TS4: NaN where the file is land at (k, j_e, i_e)
    (covers floor / thickened-cell / below-floor points; rule-4 ring cells finite). G6.1 bitwise vs F-T on all points;
    F-T data unchanged (self-check texts fixed). Exact oracle parity, simplest gate; but larvae in water at the floor or
    in thickened cells stop growing (artefact, reached via RW6 / DV, not rare); TS4 text rewritten.
(b) RECOMMENDED by the architect: explicit dry branch (nlev_e == 0 -> T = NaN, no read; NaN bit pattern stated), else
    clip to nlev_e − 1. A deliberate, recorded difference from KELP (like section 3 row 9): at z >= zw[nlev_e] in a wet
    element T = bottom wet cell's value; rule-4 ring cells NaN. Every z in [0, H_e] gets a wet value (matches W6, DV3,
    DV5, RW6); TS4 true by construction; matches rule-4 = land; no new static (nlev raster uploaded, FK5). G6.1 splits:
    (i) bitwise vs KELP's F-T where k_KELP < nlev_e and nlev_e > 0; (ii) bitwise vs an independent expression
    (read_tsw(rec)[nlev_e − 1, j_e, i_e], or NaN for dry) elsewhere; counts reported; tolerance numbers stay 0 / 0, reason
    text changes. F-T rebuilt (per-point class, wet defined by the found element, edge / node depths up to the shallowest
    neighbour, check texts fixed). Cost: TS2 differs from KELP at ~0.7 % of the designed points.
(c) Hybrid: clip to nlev_e − 1 in wet elements, KELP's read (K − 1) in dry ones. Deviates only where KELP's NaN is an
    artefact; but rule-4 ring cells give finite T (larvae grow on raw T in derived land), against row 9's choice; TS4's
    test needs a ring element outside R; G6.1 / fixture as (b) minus the rule-4 class.
Unverified risk under every option: NaN compared by bits after float32 -> float64 widening on the device; needs an
FK7-style probe.

## Conductor note
Conductor's view (not a decision): (b) is consistent with the rest of the draft (floor H_e in DV / RW, rule-4 = land) and
keeps a recorded parity exception; (a) would make the NaN rule a frequent biological artefact. The human decides at CP2;
F-T is rebuilt only after that answer; G6.1 tests wait for it.
Cost: 90,963 tokens, 37 tool uses, 317.7 s (agent usage).
