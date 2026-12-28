# P6-B8t: Exp B prototype G1 on the CPU, comparison with the GPU, quiet run times (2026-12-28)
Attempt 1 (perf-runner): STOPPED, no result. The agent put `lock.py machine --exclusive` around run_expb.py, which takes the same lock itself: the run waited for its own parent for 47 min. The
brief gave the command without the wrapper, but did not say why. The conductor stopped the two processes (94969, 94878; both started by this task). No data lost; the
folder proto_g1/run_cpu holds only the copied inputs and is not used.
Attempt 2: started by the conductor without the wrapper, output proto_g1/run_cpu_full (DONE 12:44: computing 2,056 s, host 5.8 GB; comparison in
report_proto_cpu_gpu; results in P6-G6.8-exp-ab-prototype.md). Quiet GPU times (step 3), run by the conductor at 12:57 to 13:01,
code f3623bae: G1 88.4 s, G2 86.5 s; output identical to the first runs.

Cost of attempt 1: 22,223 tokens, 6 tool uses, 2,884.7 s.
