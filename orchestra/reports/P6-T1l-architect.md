# P6-T1l architect: decision paper — biology kernel parameter space and the open B1+2 items (proposal, no edits)
Brief: briefs/P6-T1l-architect-param-space-proposal.md · Saved by the conductor (condensed; numbers as given).

## 1. Parameter space (limit 4096 B on sm_61; numba-cuda 0.30.4)
- An array argument costs 56 / 72 / 88 B for 1-D / 2-D / 3-D; a scalar costs 8 B.
- **Today, 4,914 B:**
  - skeleton 2,922;
  - biology columns 392; tables + kz_nsub_const 408; temp_a / temp_b 176; counter 56; scalars 168;
  - capture 792.
- **Later tasks:** B3 adds +184 (sun table); B4 adds +320 (Kz). Today's layout after B4 ≈ 5,418 B.
- **Options:**
  - **A. Fused kernel + uint8 arena** (typed views in the kernel) + a packed capture: ≈3,274 / ≈3,594 B, margin ≈500 B.
    - Conflicts with BS3's "no packing".
    - Needs an unverified in-kernel .view probe.
    - Keeps D-103 (1).
  - **B. A separate biology kernel right after the UNCHANGED step kernel**, same stream (the FK12 route):
    - ≈2,750 / ≈3,260 B (±150), margin ≈840 B (≈1.1 kB with packed tables);
    - the production kernel is unchanged;
    - per-particle order, bitwise CPU = GPU, M5, water-only T, float32 temperature and 24 B per slot are unchanged;
    - the BioCapture / BiologyLaunch fields are unchanged.

    Costs:
    - one more launch per step;
    - BS6 (3) becomes the invariant "OUTSIDE and 1 ≤ bio_stage ≤ 3", which needs a code check that only the kinematic
      step sets OUTSIDE;
    - D-103 (1) "same pass" → "same step".

    Rows touched: D-103 (1), BH1, BH4, BS6, TS5, FK12, MB1, MB2, VG7, IF3, IF5 (2).
  - **C. The engineer's packing (a)+(b)+(c):** 3,858 / ≈4,362 B. **Fails at B4 (−266 B).**
- **Recommendation: B.**

## 2. fmod
- Biology calls libdevice.fmod (not math.fmod, not _mathfn). The bio scan twin declares fmod external, like the FK8
  wrappers (an FK11 (1) note). Production __nv_fmod is covered by FK11 (2).
- Found: FK8's text lists cos / sin / acos / asin / log, but merged code has _mathfn.fmod and _twin.TWIN_EXTERNALS
  lists fmod (_mathfn.py:48, _twin.py:22-23). A text-vs-code mismatch; question for the human.

## 3. TS4 / BS8 (4) NaN store
- (i) Use one cvt.rn.f32.f64 of NAN64, CONDITIONAL on a device probe (added to MB3's test idea) showing bits 0x7FC00000
  on sm_61; NVIDIA's canonical f32 NaN is often 0x7FFFFFFF.
- (ii) If the probe fails: keep the wording and allow mov.f32 of 0f7FC00000 for this one store. This needs a logged
  change to a frozen scan test.

## 4. Counter and plan (with IF12 Q2 (b))
- The counter is an int64 (1,) allocated through device_alloc, tag "biology".
- With biology=True:
  - soa_bytes = 67·capacity (43 + 24);
  - static_bytes gains named entries: bio_nan_counter 8, the tables as allocated (with pads), bio_sunrise /
    bio_sunset 24·ny·nx each, and bio_kz_nsub_const 4·ny·nx (constant mode only);
  - ring_bytes adds temp and kz;
  - total_bytes is AS1's existing sum.
- DeviceMemoryPlan is unchanged and ledger == plan holds. BioCapture is a "probe" allocation outside the plan.
- Rows: AS1 / AS4 (1) notes, BS10, IF5 (1).

## 5. IF12
- Q1 yes: OUTPUT_BIOLOGY_ATTRS["bio_temperature"] gains BO2's long_name.
- Q3 yes: the "DRAFT r2 pending" comments become "approved 2026-12-17 (D-273)".
- Q4 yes: the checkpoint docstrings name the bio__ members; KelpCheckpoint.biology (Mapping or None) at the END, as a
  pending IF5 (4) amendment.

Cost: 165,863 tokens, 56 tool uses, 543.1 s (agent usage).
