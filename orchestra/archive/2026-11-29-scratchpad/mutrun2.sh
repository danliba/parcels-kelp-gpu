#!/usr/bin/env bash
# Second batch: P3a tests that passed at the freeze (no stub to fail on). Scratch copies only.
S=/tmp/claude-1000/-home-danliba-parcels-gpu/6e1daeff-4d2c-4f41-8358-089a6cc877d7/scratchpad
export ORCHESTRA_PIXI_ENV=/home/danliba/parcels-gpu/.pixi/envs/default
LOG=$S/mutrun2.log
: > $LOG
run () { local d=$1; shift; local label=$1; shift
  echo "=== $label" >> $LOG
  ( cd $d && timeout 2400 ./orchestra/bin/run python -m pytest -q -p no:cacheprovider "$@" 2>&1 | tail -4 ) >> $LOG; }
mk () { rm -rf $S/m_$1; cp -r $S/base $S/m_$1
  (cd $S/m_$1 && /home/danliba/parcels-gpu/orchestra/bin/run python $S/mutate2.py $S/m_$1 $1) >> $LOG 2>&1; }
TP="tests/contract/kelpstep/test_g22a_step_pins.py"
TK="tests/contract/kelpstep/test_g23a_kernel_plugin.py"
run $S/base "BASE step_pins" $TP -k time_dir
run $S/base "BASE kernel_plugin" $TK -k "refused_kernel_lists or pk3"
for m in timedir_accept kelp_twice pk3_plant; do mk $m; done
run $S/m_timedir_accept "MUT timedir_accept" $TP -k time_dir
run $S/m_kelp_twice "MUT kelp_twice" $TK -k refused_kernel_lists
run $S/m_pk3_plant "MUT pk3_plant" $TK -k pk3
run $S/m_eager_free "MUT eager_free (slot_states sl4)" tests/contract/runloop/test_g31_slot_states.py -k sl4
run $S/m_writer_drops_outside "MUT writer_drops_outside (rows, all)" tests/contract/output/test_g32a_rows.py
echo "=== DONE" >> $LOG
