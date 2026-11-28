# P3-T4e — test-engineer — D-094 restart_keys capacity fix (report saved by the conductor from the final message)

Status: DONE. Contract unchanged.
Change: tests/contract/runloop/test_g33_restart_keys.py::test_two_releases_of_three_then_restart_then_add_three_gives_ids_6_7_8,
first segment `_rl.run_env(tmp_path)` -> `_rl.run_env(tmp_path, 10)` (capacity >= 9 for the post-resume add of 3; D-094). One line.
Freeze: freeze-ids runloop 102 ids (no diff); verify_manifests freeze tests 96 files; check: manifests OK.
Stub run on main (no P3-B2b yet): runloop -k test_two_releases_of_three 0/1, fails at write_checkpoint with
NotImplementedError "write_checkpoint is P3-B2b", as the brief expected. Record
~/.orchestra-results/runloop/20261128T233608389642Z-a5fa9f78e4-dirty-main.json. One of the two allowed runs used.
Cost: 15,794 tokens, 9 tool uses, 50 s.
