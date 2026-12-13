# Phase 6 notes (larval biology)

Record only, no action until Phase 6. Written 2026-12-13 from the human's text.

## Design input (for the Phase 6 contract)

- Biology runs on the GPU inside the kernel path (built-in or GPU plug-ins), never as Python user kernels: no host round
  trip per step.
- Per-particle variables: stage (0 = dead, 1 = egg, 2 = yolk-sac, 3 = feeding larva; 4 reserved), age, stage_age, length.
  Every biology kernel starts with `if stage <= 0 or stage == 4: return`. Parcels' own particle state stays untouched.
- Random processes (vertical mixing, mortality) use the existing counter-based RNG.
- Clean-room: implement from published equations, not from Ichthyop's Java. Ichthyop is a black-box comparison only.
- Validation: against Ichthyop, statistical comparison on October 2013 (dispersal, survival, depth distributions,
  connectivity); bitwise only CPU vs GPU within the fork.
- Scope: growth, lethal temperature, vertical migration, dispersion. Recruitment only if added.
- Biology parameter values are run-config settings, not hard-coded; only the equation structure is fixed in the contract.

## Open decisions

1. Delete dead larvae, or keep them with stage = 0 (death locations)?
2. Growth law form?
3. Vertical migration type (diel, ontogenetic, both) and threshold?
4. Lethal temperature instant or after exposure?
5. Recruitment in scope?
6. Ichthyop isn't installed: install it in Phase 6 via pixi (Java plus the official release), no sudo; confirm its licence.
7. Ichthyop must run with Wc (the notebook-corrected W, W_fixed), like every code (D-248, D-250): part of its Phase 6 setup.

See also ORCHESTRA.md section 6, plan inconsistency 4 (Ichthyop reference runs deferred to Phase 6).
