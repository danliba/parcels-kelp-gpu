# P4-I1a _device.py + kelp_device — integration-engineer

Brief: orchestra/briefs/P4-I1a-integration-device-module.md. Branch worktree-agent-a1dd3815507bb09c5, commit cfdea965.
NOT merged yet (D-128).
Cost: 161,165 tokens, 83 tool uses, 6,456 s. It hit the 80-turn limit before a report, then handed back after its
runloop run.

## Result (agent)
The seven D-121 tests are green, and output is 80/80.

Files written: gpu/device/_device.py (new), kelp/io/_io.py, kelp/run/_run.py (under the src parcels package).
- **_device.py:**
  - all 11 names;
  - module tables SLOT_BYTE_TABLE (DS7) and SLOT_RESERVATIONS {output_staging 68, biology 24}, read per call;
  - resolve_device, the dry plan_device_memory, season_capacity, the dataclasses, and read_record_host;
  - the accessors raise ValueError on a CPU set, and NotImplementedError (naming P4-I1b) on a GPU set;
  - a plan with device_free reads the name and total memory lazily via numba.cuda (parcels.gpu.cuda has no function
    for this).
- **_io.py:**
  - kelp_device in every output file;
  - build.device in checkpoints (numba / numba_cuda versions from package metadata);
  - the CK11 (1b) checks.
- **_run.py:**
  - resolve_device at K3 and at resume;
  - the C6 line ends with device=;
  - "cuda" raises NotImplementedError naming P4-I1b;
  - SB2 (1) and (3); SB2 (2) not done.

## Suites (agent)
- output seq 19: 80/80. This ran before the CK11 / SB2 changes and was not re-run.
- runloop seq 25 at cfdea965: 114/116. SB3 x2 fail on the decode_land copy (_conversion.py:261).
- kelpstep seq 24, dirty tree with the same code: 209/218.
  - 6 stale C6 endswith tests;
  - MX1 x2 (out of scope);
  - cx2 (P4-B2 module).
- gpu test_g44_plan: 18/22.
  - AS2 digits test bug;
  - device_memory_usage stub;
  - 2 need a GPU set.

## Conductor review (D-128)
Compared with main's frozen stub runs (kelpstep seq 6, runloop seq 7):
- **Fixed:** kelpstep cx1_a, dm5 x2; runloop ck12, g33a x4.
- **NEW failures:** the 6 kelpstep C6 tests. They are test defects (DM5 puts device= at the end) -> P4-T4i.
- **Other test defects:** the resume line (test_g33_resume.py:73, CK11 gains device=) and the AS2 digits bug ->
  P4-T4i.
- **Not new:** SB3 x2 failed on main too -> P4-I1a2 (decode_land copy).
- **Scope:** the SB2 (1), (3) and CK11 (1b) work is accepted.
- **Budget:** runloop was run 3 times (limit 2).
- **Next:**
  1. P4-T4i;
  2. P4-I1a2 (resume line device=, the SB3 copy);
  3. the conductor merge check: output, runloop and kelpstep on the final branch.
