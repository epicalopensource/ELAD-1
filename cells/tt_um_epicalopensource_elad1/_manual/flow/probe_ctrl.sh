#!/bin/bash
# decodes ui_in 0..255 on the schematic control block and writes codes.env
source ./env.sh >/dev/null
OUT=$RES/probe; rm -rf $OUT; mkdir -p $OUT
python3 patch_top.py "$SCH" $OUT/net.spice $CELL || exit 1
python3 probe.py gen $OUT/net.spice || exit 1
ngspice -b $OUT/tb_probe.spice > $OUT/tb_probe.log 2>&1
python3 probe.py read
