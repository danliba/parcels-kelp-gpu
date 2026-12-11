# P5-T4l — test-engineer (sonnet, medium) — legacy-checkpoint tests (D-209 (P3)) + re-freeze

**Goal.** Main checkout /home/danliba/parcels-gpu, no commit. Add the human-requested test (D-209): a checkpoint written
by a build without the built-in lifetime loads with lifetime_s = None and resumes bit-identically.
1. tests/contract/runloop/test_g31b_builtin_lifetime.py: new test(s) for tolerance P5b.G3.1b legacy_checkpoint
   (tolerances.yaml; MERGE_SPEC v1.79 BL7 and v1.34 CK7 notes of 2026-12-11, P5-T1x): resume F-C's
   ~/data/golden/p4/cpu_ref/resume/ck_day5.npz on the CPU build to day 10; compare with F-C traj/w10_10k.npz at the 30
   four-hour times after day 5, bitwise per particle_id (as P5a.G2.1c / P4.G4.1 cpu_to_gpu_resume do: reuse their
   loaders); assert lifetime_s of the resumed set is None (read with getattr, as the file's helper does).
2. tests/contract/stream/test_g42d_builtin_lifetime_gpu.py: new test(s) for P5b.G4.2d legacy_checkpoint: F-G's
   ~/data/golden/p5/gpu_ref/restart_i/i1_ckpt.npz resumed as i2 with the ck13_driver (steps 360 -> 720), compared with
   F-G's i2_s720.npz member by member and the rows of i2_call0.parquet (reuse test_g42b_reference_identity.py's /
   _streamlib's machinery; do not edit those files); lifetime_s None asserted (in the child, reported back).
   Expect CK11 (i)'s WARNING (checkpoints predate `forcing`); the resume pclass as saved (CK11 (2)).
3. Expected on today's code: the bitwise parts pass, the lifetime_s-is-None assertion fails because KelpRunConfig has no
   lifetime_s field (stated mode, D-205). Structure the tests so the failure is that assertion (e.g. check bitwise first,
   then the field), and say so. Any other failure (golden missing, pclass mismatch, ImportError) is a defect: fix it.
4. `orchestra/bin/run python tests/check.py freeze-ids runloop stream`; proofs, one command each:
   `ORCHESTRA_LOCK_TIMEOUT=21600 orchestra/bin/run python tests/check.py suite runloop --task P5-T4l -k legacy`,
   `ORCHESTRA_LOCK_TIMEOUT=21600 orchestra/bin/run python tests/check.py suite stream --gpu --task P5-T4l -k legacy`.
   (A PW10 engineer may hold the GPU / machine lock; your runs wait.)
5. `python3 -I orchestra/bin/verify_manifests.py freeze tests`, then `... check` -> manifests OK (covers P5-T1w and
   P5-T1x contract changes).
**Files to read.** tolerances.yaml P5b.G3.1b / P5b.G4.2d legacy_checkpoint; MERGE_SPEC BL7, CK7, CK11, CK12, CK13
(grep); orchestra/reports/P5-T1x-architect.md (contract issue 5); the two test files and their helpers (_bl.py,
_bllib.py); tests/contract/stream/test_g42b_reference_identity.py and its helpers; the P4.G4.1 cpu_to_gpu_resume test
(grep "cpu_to_gpu_resume" tests/contract).
**Files you may write.** the two test files (additions only), helpers runloop/_bl.py, stream/_bllib.py,
stream/scripts/g42d_child.py (additions only), expected_ids/{runloop,stream}.json (freeze-ids), tests/MANIFEST.sha256.
**Attempt budget.** 5 per signature. **Rules.** One command per Bash call; Write / Edit only; Python via orchestra/bin/run;
no lock.py; no probes or temporary test files; a refused command: stop and report. Never kill.
**Report.** Final message = section 8 report (new test ids, failure messages on today's code, bitwise parts' result,
freeze / check output). Saved as orchestra/reports/P5-T4l-test-engineer.md.
