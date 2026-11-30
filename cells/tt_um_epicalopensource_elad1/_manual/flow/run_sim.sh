#!/bin/bash
# usage: ./run_sim.sh <pre|postC|postRC> <netlist>   (pre: the schematic netlist; a patched copy is made)
source ./env.sh >/dev/null
STAGE=$1; NET=$(readlink -f "$2"); OUT=$RES/$STAGE
command -v ngspice >/dev/null || { echo "ngspice not found"; exit 1; }
[ -f "$NET" ] || { echo "netlist not found: $NET"; exit 1; }
for p in ui_in[0] ui_in[7] ua[0] ua[5] ena clk rst_n uo_out[0] VDPWR VGND; do
  echo " $PINS " | grep -q -F " $p " || { echo "pin $p not in [$PINS]"; exit 1; }; done
for v in CODE_MG CODE_MC CODE_PG CODE_PC CODE_N CODE_HT CODE_IDLE; do [ -n "${!v}" ] || { echo "$v not set - check codes.env"; exit 1; }; done
rm -rf $OUT; mkdir -p $OUT/sweeps
if [ "$STAGE" = "pre" ]; then
  python3 patch_top.py "$NET" $OUT/${CELL}_pre.spice $CELL || exit 1; NET=$OUT/${CELL}_pre.spice
else
  tied=$(awk '/^Vtie/ {print $2}' $NET)
  bad=$(awk '/^X/ && /fet/ {print $5}' $NET | sort -u | grep -v -E '^(VDPWR|VGND)\.t[0-9]+$' | grep -v -x -F -f <(printf '%s\n' $PINS $tied))
  if [ -n "$bad" ] && [ -z "$FORCE" ]; then
    echo "WARNING: device bulk on non-pin net(s): $(echo $bad | cut -c1-200)"
    echo "Add them to TIES in env.sh (e.g. TIES=\"$(echo $bad | awk '{print $1}')=VGND\"), re-run the PEX script, or use FORCE=1."; exit 1
  fi
fi
python3 gen.py $STAGE $NET || exit 1
ls $OUT/tb_*.spice | xargs -P ${JOBS:-$(nproc)} -n1 sh -c 'f=$0; ngspice -b "$f" > "${f%.spice}.log" 2>&1'
python3 collect.py $STAGE
