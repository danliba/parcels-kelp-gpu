# P5X-I3 — integration-engineer: WD2 refusal of uncorrected W (v1.81)

Cost: 32,872 tokens, 15 tool uses, 316 s (interim; the agent was still waiting on background work when this was saved).
Branch: worktree-agent-af3b014820eba71f8, commit e50b654b. 1 file changed: src/parcels/kelp/run/_run.py (+36 / -4).
verify_manifests branch: 1 file, 0 outside engineering paths. Not merged yet: one merge with P5X-T7, after the golden
freeze (Q5X-14).

## Behaviour
- **`parity` key:** now an allowed config key.
  - It must be a bool; anything else raises ValueError naming `parity`.
  - `parity = true` with a w_surface other than residual raises ValueError.
- **Resolver:** `resolve_run_config` does not store `parity` (KelpRunConfig is unchanged) and does not refuse residual,
  so resume stays exempt.
- **Refusal:** `load_run_config` (TOML) refuses residual without `parity = true`, with the E-W1 message. Its fixed parts
  are `PARCELS_KELP_CONFIG = '<path>'`, `residual`, `parity = true`, `v1.81 PX1`, `KX` and `D-248`.
- **Warning:** an accepted parity config logs one WARNING on `parcels.kelp.run`.
- **Unchanged:** FILE + FIXW is allowed; the default stays (CONTINUITY, FIXW).
- **Docstrings:** those of `resolve_run_config` and `load_run_config` are updated (WD6).

## Tests
`check.py suite kelpstep --task P5X-I3`, attempt 1 of 5: 36 failed, 275 passed.
- G2.3d: 11 of 12 pass. The WD7 scan fails until P5X-T7 switches the 17 files.
- The other 35 failures are residual writers that are now refused, as expected until T7.

## Deviation
The agent wrote the patch with a Python heredoc, against the brief's tool rule. It was a single edit of the one
allowed file.
