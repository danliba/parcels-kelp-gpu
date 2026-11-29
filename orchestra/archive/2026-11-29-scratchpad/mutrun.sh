#!/usr/bin/env bash
# Mutation runs on scratch copies (outside the repository). Writes only under the scratchpad.
S=/tmp/claude-1000/-home-danliba-parcels-gpu/6e1daeff-4d2c-4f41-8358-089a6cc877d7/scratchpad
export ORCHESTRA_PIXI_ENV=/home/danliba/parcels-gpu/.pixi/envs/default
LOG=$S/mutrun.log
: > $LOG
T_RESUME="tests/contract/runloop/test_g33_resume.py::test_saved_config_is_used_the_variables_are_not_read_and_the_log_lines tests/contract/runloop/test_g33_restart_keys.py::test_two_releases_of_three_then_restart_then_add_three_gives_ids_6_7_8"
T_ATOM="tests/contract/runloop/test_g33_checkpoint_file.py::test_ck10_failing_replace_leaves_no_file_and_an_existing_checkpoint_unchanged"
T_ROWS="tests/contract/output/test_g32a_rows.py"
T_AU1="tests/contract/kelpstep/test_g21a_math_mode.py::test_parallel_true_only_on_the_allow_list_no_fastmath_no_fma_no_accumulator_reduction_or_atomic"
T_SL4="tests/contract/runloop/test_g31_releases.py tests/contract/runloop/test_g31_slot_states.py"

run () {   # dir label tests...
  local d=$1; shift; local label=$1; shift
  echo "=== $label" >> $LOG
  ( cd $d && timeout 2400 ./orchestra/bin/run python -m pytest -q -p no:cacheprovider -x "$@" 2>&1 | tail -6 ) >> $LOG
}
mk () {   # name -> fresh copy with the mutation
  rm -rf $S/m_$1; cp -r $S/base $S/m_$1
  (cd $S/m_$1 && /home/danliba/parcels-gpu/orchestra/bin/run python $S/mutate.py $S/m_$1 $1) >> $LOG 2>&1
}

# baselines on the unmodified copy
run $S/base "BASE resume+keys" $T_RESUME
run $S/base "BASE atomic" $T_ATOM
run $S/base "BASE au1" $T_AU1
run $S/base "BASE sl4" $T_SL4
run $S/base "BASE rows" $T_ROWS

for m in r30_last_only resume_capacity nonatomic au1_plant eager_free writer_drops_outside; do mk $m; done
run $S/m_r30_last_only "MUT r30_last_only" tests/contract/runloop/test_g31_step_grid.py
run $S/m_resume_capacity "MUT resume_capacity (test 1)" tests/contract/runloop/test_g33_resume.py::test_saved_config_is_used_the_variables_are_not_read_and_the_log_lines
run $S/m_resume_capacity "MUT resume_capacity (test 2)" tests/contract/runloop/test_g33_restart_keys.py::test_two_releases_of_three_then_restart_then_add_three_gives_ids_6_7_8
run $S/m_nonatomic "MUT nonatomic" $T_ATOM
run $S/m_au1_plant "MUT au1_plant" $T_AU1
run $S/m_eager_free "MUT eager_free" $T_SL4
run $S/m_writer_drops_outside "MUT writer_drops_outside" $T_ROWS
echo "=== DONE" >> $LOG
