# P5-P0d Part C re-run perf-runner report (stock Parcels, D-193, report only)

Brief: orchestra/briefs/P5-P0d-perf-runner-ladder.md (addendum 6). Saved by the conductor from the hand-back (condensed).

Cost: 35,122 tokens, 14 tool uses, 155 s. Attempt 1 of 2 on the 1k month.

Result: stock (a) 1k month (tag r2, main 6655a2b4, fix fd871ca8 included — conductor checked ancestry) ended
error_grid_edge (R-007) at particle 150, step 626, t 751,200 s (x -93.958336, y -6.269714, z 170.095169). Per D-193
Part C stops: 10k / 100k / 1M not run, no retry. execute 38.897 s (partial), wall 103.599 s, peak RSS 5,869,740 kB,
8,874 rows, 205,502 B, n_deleted 0. Figure re-run: no stock point; caption names the error run. Our GPU 1k / 10k
(after tuning) plotted. The conductor appended the perf section and the JSON key ladder_layout_a_stock (the
perf-runner has no Edit tool).

Contract issues (agent): (1) wrapper exit 1 vs JSON exit_code 0 (W2 design: exit 1 on error_grid_edge; recorded);
(2) commit 6655a2b4 vs fd871ca8: 6655a2b4 is the later main HEAD containing the fix (checked); (3) the 1-day stock
test file is skipped by the figure (as designed). Out of scope: the internal figure labels the comparison fork
"Wyatt fork GPU (comparison candidate)", the public one "WY GPU (comparison)" (D-172: as intended).
