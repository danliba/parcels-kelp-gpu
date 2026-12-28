# P6-B8s: scripts of the SOFTWARE TEST, arbitrary values (integration-engineer, 2026-12-28; condensed and reviewed by the conductor)
Commit cb47d442, merged into main (f3623bae). bench/expb only; 33 tests pass. D-317.

- Loop: the fork's own setting on_exhausted = "cycle". No data copied, no src change. New optional key [run] on_exhausted (default "stop"; existing settings give the same config
  text as before). After day 31 the sun is that of November.
- softtest/{passive,swim,mix,both}.toml and softtest/check_softtest.py (`swim1`: the instrumented swim run; `report`: all checks, figures, one PASS / FAIL line each).
- Nursery: every land / sea face of the mesh, widened by 5 nautical miles, cut at 15 and 20 degS (130 polygons). Recruitment is also counted independently.
- Small runs (200 larvae, 33 days): passive and swim pass the loop check on the GPU; `both` ran past the restart on the CPU (20 larvae). When reported, `mix`, `both` and the
  instrumented check had not yet run on the GPU (proof script waiting for the lock); no full run before they have.

## A flaw in the conductor's rule SWIM-1, found before any result
The rule says abs(dz) <= 1.2 m. The code computes the new depth as the rounded z + 1.2 (DV4); the rounded difference can exceed 1.2 by about 3e-15 m. The rule will probably print FAIL for this
alone. It was not changed: the result line counts the rounding-only cases and all others separately. The human decides (STATUS).

## Readings fixed before any result
Loop: "days 1 to 30" = elapsed days. A feeding larva away from its target that does not move counts as a violation. Noon and midnight = outputs of 18 and 06 UTC.

## Incidents
- Machine lock: the P6-B8t run was blocked by its own lock wrapper for 47 min (see P6-B8t); this agent found it and did not touch it.
- The worktree guard refused a read of the given worktree and told the agent to work in its own; it committed there on p6-b8s-integ. Nothing written elsewhere.
- A stray `sed -i.bak` on /dev/null (forbidden by the brief); no file changed.

Cost: 220,473 tokens, 78 tool uses, 6,746.7 s (plus 18,548 tokens of the first start, stopped because its worktree was old).
