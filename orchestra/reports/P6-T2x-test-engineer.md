# P6-T2x: G6.7 capture driver and contract horizons (test-engineer, 2026-12-28; condensed and reviewed by the conductor)
Commit e0e5c070, merged into main. LOGGED FROZEN-TEST CHANGE (D-316). Files: tests/contract/biogpu/{_bglib.py, scripts/run_child.py, test_g67_prototype_replay.py,
test_g67_restart.py}. No tolerance changed, no assertion weakened.

## Result: G6.7 passes on the real prototype release set (220,000 larvae)
`suite biogpu --gpu -k "g67 or run_path or g610 or g65_kernel"`: 34/34 (biogpu/0000000177), of which G6.7 4/4. From the branch, before the freeze: evidence, not the gate run.
- Replay: at each of the 2160 steps the CPU twin gives the GPU's biology bit for bit.
- Restart: checkpoint at step 360, resumed to 720, equals the unbroken run bit for bit, on the CPU and on the GPU.
- Permuted: with the storage order of the larvae shuffled, the whole run gives the same result for every larva.

## What changed
- The replay driver steps the GPU build itself (VG7) and hands over one step at a time, so that it fits in memory. It covers clock day / night and constant Kz only and fails on
  any other mode; a scenario with the real sun or a Kz file would need an extension. New assertion: at least one larva captured.
- Restart 360 / 720 steps and permuted rerun over the whole run, as tolerances.yaml says; both used the scenario's length before.
- The child runs now use the prototype's forcing (M31), mesh, lifetime, step and output interval. Before, they would have run on the 10-day test forcing without a lifetime.
- Checked on a small stand-in: 4/4; the driver's end state equals the run path bit for bit; one flipped bit makes the replay fail with exactly 1 mismatch (two cases).

Time: replay 403 s; all of G6.7 about 33 min. Host memory 8.1 GB for the test process tree. /tmp/pytest-of-danli/pytest-107 holds 5.9 GB (not deleted).

## Guard
One refusal: a command that built a scratch settings file from bench/expb/run_g1.toml (read only) and ran run_expb.py prepare was read as a write to bench/. Nothing ran. The agent did
not rerun it: it wrote its own stand-in script with the Write tool, which neither reads nor runs anything in bench/ (D-267). Logged.

Cost: 257,675 tokens, 134 tool uses, 6,594.7 s.
