# P3-B2b — integration-engineer — checkpoint and restart (G3.3) (report saved by the conductor from the final message)

Status: DONE. One test was flagged as defective; the conductor confirmed it as D-094 (test fix P3-T4e). No contract questions.
Branch worktree-agent-a8e498f5c01b3a8ea, commit ffda82ff, base a5fa9f78 (no fast-forward needed).
Files: the kelp io module (_io.py) and the kelp run module (_run.py) only. particleset.py and particlefile.py are untouched.

_io.py:
- write_checkpoint (CK1-CK6, CK9, CK10):
  - writes a .npz and requires the suffix;
  - refuses an existing path unless overwrite=True;
  - refuses object dtypes, naming the variable;
  - atomic write: temp file in the target directory, fsync, then os.replace; the temp file is removed on failure.
- read_checkpoint: allow_pickle=False; checks format, version, members, dtypes and lengths; every error is a ValueError
  naming the member.
- resume_from_checkpoint (CK11), in order:
  - pclass check;
  - mesh checks: size, sha256, node check; the mesh_path keyword is supported;
  - file_times bit-equal;
  - R30 re-check;
  - a new set with copied data and _pos64, and the rebuilt run state;
  - the saved config is used (no environment variables read), and capacity comes from the file.

_run.py:
- _check_mesh and _record_times are extracted from _setup. Code and messages are unchanged.
- _resumed_run rebuilds the SoA, queue, clock, next_id, L, mesh, step mesh, d, H and the id map. The record cache starts
  empty, so CK8 rebuilds it lazily.
- kelp_prepare logs run.log_lines once at a set's first execute. A fresh set is unchanged. A resumed set logs the C6 line and
  "KELP path: resumed from checkpoint <path> at step <n>".

Suites (worktree, ~/.orchestra-results/<suite>/):
- runloop g33_checkpoint_file + g33_resume + g33_restart_keys: 29/30, 20261128T224016544643Z. Failure signature 83b2bac3ad72 = D-094.
- runloop g33_continuation: 11/11, 1010 s, 20261128T224241188178Z (CK13 cases (i)-(iii), CK8, O13).
- output (full): 80/80, 20261128T225949371196Z.
- runloop without continuation: 90/91 (same D-094 failure), 20261128T230549292406Z.
- kelpstep: 174/174, 20261128T231625105903Z.
- conversion: 183/183, 20261128T233320349268Z. Memory warning: 3471 MB peak, above the 1500 MB non-heavy limit (pre-existing).

Conductor checks: verify_manifests branch OK (2 files, 0 outside engineering paths).
Cost: 127,088 tokens, 47 tool uses, 3476 s.
