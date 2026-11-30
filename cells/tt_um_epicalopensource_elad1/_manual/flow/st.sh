#!/bin/bash
source ./env.sh >/dev/null; cd $RES/${1:-pre}
watch -n 30 'for f in tb_*_tt_27.log; do t=$(grep -o "Reference value : *[0-9.e+-]*" $f | tail -1 | awk "{print \$NF}"); echo "$f $(awk -v t="${t:-0}" "BEGIN{printf \"%.0f\", t/4.3e-6*100}")%"; done; echo "jobs: $(pgrep -c ngspice) sweeps: $(ls sweeps/*.txt 2>/dev/null | wc -l)/14"; ls -l dc.csv 2>/dev/null'
