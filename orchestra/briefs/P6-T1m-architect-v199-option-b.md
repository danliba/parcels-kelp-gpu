# P6-T1m — architect — MERGE_SPEC v1.99 + interface diff for the D-291 decisions (option B etc.)

Read orchestra/briefs/_phase6.md first (incl. the D-285 MISMATCH RULE: any mismatch with the human's approved wording,
numbers included, goes in your report as a question; never "correct" it yourself).

## Goal
Write the texts the human approved in D-291 (orchestra/DECISIONS.md), following your own proposal in
orchestra/reports/P6-T1l-architect.md. No new content beyond D-291.

1. **P1, option B** — rows BH1, BH4, BS6 (incl. (3) in the invariant form "OUTSIDE and 1 ≤ bio_stage ≤ 3"), TS5,
   FK12, MB1, MB2, VG7, IF3, IF5 (2). D-103 (1) reads "in the same step" instead of "in the same pass".
   - Biology is a second kernel right after the unchanged production step kernel, on the same stream.
   - The production kernel's arguments and arithmetic are unchanged.
   - BioCapture / BiologyLaunch fields are unchanged.
   - Write the human's condition into BS6 (3): the invariant holds only if the kinematic step is the only writer of
     OUTSIDE, and the engineer verifies that in code before building.
2. **P2** — MB2 / MB4 / FK11 (1) note: biology calls libdevice.fmod; the bio scan twin declares fmod external.
   FK8's wrapper list gains fmod, matching src/parcels/gpu/cuda/_mathfn.py:48 and _twin.py:22-23.
3. **P3** — TS4, BS8 (4), MB3 with the (i) wording and the device NaN-bits probe in MB3's test idea, plus the (ii)
   fallback as a conditional clause (if the probe shows other bits: TS4 / BS8 (4) keep the constant-store wording, and
   MB3 allows mov.f32 / mov.b32 of 0f7FC00000 for the bio_temperature store only, with a logged frozen-test change).
4. **P4** — AS1 / AS4 (1) notes, BS10, IF5 (1):
   - the counter goes through device_alloc (tag "biology");
   - with biology=True: soa_bytes = 67·capacity, named static_bytes entries (bio_nan_counter, the tables as allocated
     incl. pads, bio_sunrise / bio_sunset, bio_kz_nsub_const in constant mode), ring_bytes adds temp / kz;
   - total_bytes is AS1's sum; BioCapture is a "probe" allocation outside the plan.
5. **P6** — the G6.10 test idea: identity ignores only the checkpoint path in "KELP path: resumed from checkpoint
   <path>"; everything else is exact.
6. **P7** — the suite-policy text (ORCHESTRA drafts are not yours; only the MERGE_SPEC Milestones / suite-policy
   paragraph from P6-T1k): kernel-changing merges also run the `gpu` suite.
7. **D-288 Q8** — the OPEN-P6-17 note agreed for the next contract edit (see D-288 in DECISIONS.md).
8. **Version** — MERGE_SPEC v1.99, with a changelog line citing D-291. gates.yaml / tolerances.yaml only where a test
   idea text lives there; NO abs / rel / threshold value changes.

**Interface diff (D-205 practice)** — edit ONLY in the worktree /home/danli/bench-runs/p6-if12/wt (branch
p6-if12-stubs, at 186f05ba, already holds the IF12 amendments):
- P5:
  - Q1: OUTPUT_BIOLOGY_ATTRS["bio_temperature"] = {"long_name": "temperature used by the larva's last biology step",
    "units": "degC"} (copy BO2's strings exactly from MERGE_SPEC);
  - Q3: "DRAFT r2, pending the human's final OK" → "approved 2026-12-17 (D-273)";
  - Q4: the checkpoint docstrings name the bio__<column> members; KelpCheckpoint gains
    `biology: Mapping[str, np.ndarray] | None = None` at the END.
- P1 / P4: docstrings of the option-B objects (cuda/bio/interfaces.py BiologyLaunch / DeviceBiology / IF3;
  plan_device_memory's biology keyword per IF5 (1)).
- No signature change beyond the KelpCheckpoint field. Keep the binding rules in mind: every name the stubs export
  must remain implementable.

## Files you may write
- orchestra/contracts/MERGE_SPEC.md, gates.yaml, tolerances.yaml (text / test ideas only);
- under /home/danli/bench-runs/p6-if12/wt/src/: interfaces.py files only.
- Not main's src/, not tests/.

## Tests / budget / out of scope
- Tests: none (the conductor checks the diffs; the test-engineer refreezes after you).
- Budget: 1 pass; a second only for a conductor-found defect.
- Out of scope: implementation, test files, tolerance values, anything not in D-291 / D-288 Q8.

## Rules / report
- A guard refusal means stop and report it to the conductor; never work around it (no other tool, script, heredoc,
  wrapper or agent).
- Final message = report for orchestra/reports/P6-T1m-architect.md: rows changed (id → one line), interface
  changes, questions (D-285).
