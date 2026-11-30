# P4-B3b — integration-engineer (sonnet) — one row group per ParticleFile write (O1); merge-check suites for B3

Branch worktree-agent-a3fd7098e56342266: merge of P4-B3 (2cf61261, no conflict), then c7ce8900 "particlefile: one Parquet
row group per write (O1)". Only src/parcels/_core/particlefile.py touched.
Cost: 33,283 tokens, 47 tool uses, 4,429 s.

Change: ParticleFile.write builds the table once; a non-empty write uses write_table(table, row_group_size=table.num_rows)
(one row group per write; GS1's 2,000,000-row write no longer splits into 1,048,576 + 951,424); a 0-row write keeps the
old write_table(table) call.

Results at clean c7ce8900 (heavy suites under the memory cap):
- output 80/80: /home/danliba/.orchestra-results/output/0000000070-20261130T124148336608Z-c7ce89009b-worktree-agent-a3fd7098e56342266.json
- runloop 116/116 (1,938 s): /home/danliba/.orchestra-results/runloop/0000000071-20261130T125634418908Z-c7ce89009b-worktree-agent-a3fd7098e56342266.json
- kelpstep 218/218 (753 s): /home/danliba/.orchestra-results/kelpstep/0000000072-20261130T132805623955Z-c7ce89009b-worktree-agent-a3fd7098e56342266.json
- gpu 255/263 (908 s): /home/danliba/.orchestra-results/gpu/0000000073-20261130T134021374966Z-c7ce89009b-worktree-agent-a3fd7098e56342266.json
  Failures: OPEN-75 ptx_scan fk11_4; OPEN-76 source_scan hd3; OPEN-79 time_blend fk4_2; OPEN-78 g44_soa ds1; OPEN-80
  g45_jit su1 (cold files; "warm < cold" passed this time, it depends on the shared cache state); OPEN-81 lt1 72 steps,
  tm3 x2. test_g44_vram::test_gs1 passes.
Guard hook stopped two of its commands (orchestra/bin/run in a heredoc; a read of ~/.orchestra-results); re-issued.
