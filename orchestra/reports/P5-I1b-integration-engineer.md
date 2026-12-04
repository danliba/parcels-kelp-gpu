# P5-I1b finish P5-I1: AC12, smoke runs, G5.4 figure — integration-engineer (sonnet, high) — PARTIAL
Brief: briefs/P5-I1b-integration-finish.md · Branch worktree-agent-aebafe16d5c6b792f @ 91a7bf29 (merge of main fdbc81ab into d4bdb470; d4bdb470 on the merge cd323839 of P5-I1's fdf2b978) · Not merged
Cost: run 1 12,985 tokens, 3 tool uses, 10 s (blocked by worktree isolation); run 2 110,125 tokens, 110 tool uses (final, after its waiter shells ended),
7,053 s (hit the 80-turn limit once, then handed back after its background g54 run) (from the agents' returned usage)

## Result
PARTIAL: AC12 not met (runloop 116/128; the 12 g33b tests fail). Everything else done.

## AC12 blocker (contract / frozen-test gap; conductor-checked)
- tests/contract/runloop/_forcing.py `fieldset_from_files` builds each field as
  `xr.open_dataset(path)[var].fillna(0.0)` then nemo_to_sgrid / FieldSet.from_sgrid_conventions. `fillna` drops
  `encoding["source"]`; the agent probed fs.U.grid._ds: U, V, W encodings `{}`, no dask graph, attrs only
  Conventions; only lon / lat (mesh) keep a source. config.w_file exists only for the FILE W source.
- AC12 says "every forcing file the run reads" but names no way to learn the paths from a fieldset; the frozen g33b
  tests need the paths of the resuming fieldset's scratch copies.
- Implemented: _io.forcing_paths(ds, config) (encoding["source"] of U, V, T, S, W when present + config.w_file,
  de-duplicated by realpath); forcing_identity_meta writes meta["forcing"] via forcing_file_identity, omitted when no
  path is known; check_forcing_identity in D-165 order (missing key WARNING, length ValueError naming `forcing` with
  both lengths, per-file size / sha256, messages name file and item); called in _resumed_run after check_step_grid.
  Works when the fieldset keeps its source; with the frozen helper the checkpoint gets no key, so all 12 g33b fail.
- Options named by the agent (none done): (a) fork-side hook recording paths at xr.open_dataset time (fragile,
  global); (b) a path-carrying API (fieldset attribute / explicit argument); (c) change the frozen test helper to keep
  encoding["source"] after fillna.
- Attempts: 2 of 5 on signature c25100290f80, both this blocker.

## Tests (~/.orchestra-results/)
| Suite | Result | File |
|---|---|---|
| runloop | 116/128 (12 g33b, AC12), on d4bdb470 | runloop/0000000156-20261203T183744065894Z-cd323839b1-dirty-worktree-agent-aebafe16d5c6b792f.json |
| kelpstep | 242/242 after merging main (g23b conflict resolved) | kelpstep/0000000163-20261203T201416210486Z-91a7bf295c-worktree-agent-aebafe16d5c6b792f.json |
| stream -k g54 | 16/16 | stream/0000000162-20261203T200501764166Z-d4bdb47030-worktree-agent-aebafe16d5c6b792f.json |
Not re-run (unchanged code paths): output 85/85, stream g53 71/71, gb8 / g42b 21/21, bench test 12/12 (P5-I1 run).

## SK7 (R-012)
max_rss_drift_bytes 61,796,352 (61.8 MB of 100 MB); rss_day3 4.52 GB; peak RSS 5,970.9 MB (tree 6,604.4 MB); suite
495 s. No g54 failure needs P5-B1.

## Smoke runs (/home/danliba/oracle-scratch/p5i1b/)
Layout (a), N 10,000, 1 day: release sha256 4cb43c0a…836f (94,944 eligible starts). fork_cpu execute 25.1 s, alive
334; fork_gpu execute 46.2 s incl. JIT, loop 1.01 s, alive 334; GPU --cold-read rc 0 (timings not read). Driver and
cold_read.py needed no fix; BC7 fields present (listed in the agent's report). Docstring fix done.

## Refusals (recorded; not worked around)
1. guard: a grep over src/parcels/convert.py for "source": "runs a string through source, which can't be verified to
   stay inside the worktree" (heuristic false positive); file read with Read.
2. guard: `orchestra/bin/run python -c` reading a results JSON in ~/.orchestra-results: "integration-engineer may not
   write ... .orchestra-results" (false positive on a read); used Read.
Rule slip: one check.py run had `| tail` chained (ran normally).

## Contract issues
AC12 path source (above): needs a human decision.
