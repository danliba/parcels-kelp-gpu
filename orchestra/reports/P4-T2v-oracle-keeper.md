# P4-T2v — oracle-keeper (read-only) — the F-C blend fixture's positions (time_blend fk4_2)

Verdict: the claim is correct; nothing changed. Cost: recorded in STATUS when the agent's usage arrives.

1. oracle/p4_cpu_reference.py step_once (:207-217) copies lon/lat/z/elem from the p2 start fixture (:209-214), calls
   si.kelp_rk4_step in place, returns dict(lon, lat, z, ..., elem, u, v, w) (:216): lon/lat/z/elem are AFTER the step;
   u/v/w are KELP's first-stage diagnostics at the START positions (src/parcels/gpu/step/interfaces.py:205). Part 2
   (:305-323) writes start_h000_a037.npz with vel = _blend_record(r0, r1, 0.37); keys alpha, dt, dt_to_next, elem,
   failure_reason, kelp_status, lat, lon, particle_id, u, v, w, z: no start-position field.
   ~/data/golden/p4/cpu_ref/blend/start_h000_a037.npz vs ~/data/golden/p2/kelp_step/start_h000.npz: lon differs 9982,
   lat 9990, z 10000 of 10000. (u/v/w at start positions: from code and docstring, not checked numerically.)
2. tests/contract/gpu/test_g43_time_blend.py _host_from_fixture (:144-145) builds the device input from the after-step
   f["lon"/"lat"/"z"]; :155 steps from there; :156 find_elements on after-step positions; :163-164 compare to start-position
   u/v/w. A correct GPU build fails it. test_fk4_3 (:168 on) uses the same wrong start state but compares GPU vs GPU only.
3. Fix options (not applied):
   (a) oracle-keeper adds lon0, lat0, z0, elem0, kelp_status0, failure_reason0 to the F-C file (copied from the p2
       start before step_once), notes the convention in PROVENANCE.json; test-engineer reads the *0 fields (and may add
       an after-step comparison).
   (b) no fixture change: the test loads the start state from p2/kelp_step/start_h000.npz (F-C was generated from it)
       and uses F-C only for alpha, dt, dt_to_next, u, v, w; the fixture-freeze manifest must cover that file.
