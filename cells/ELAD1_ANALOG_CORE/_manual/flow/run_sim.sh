#!/bin/bash
# usage: ./run_sim.sh <pre|postC|postRC> <netlist containing the subckt>
source ./env.sh >/dev/null
STAGE=$1; NET=$(readlink -f "$2"); OUT=$RES/$STAGE
command -v ngspice >/dev/null || { echo "ngspice not found"; exit 1; }
[ -f "$NET" ] || { echo "netlist not found: $NET"; exit 1; }
for p in UA0 UA1 UA2 UA3 UA4 UA5 EN_MG EN_MC EN_PG EN_PC EN_N CLR_MG CLR_MC CLR_PG CLR_PC CLR_N HEN AGG_CLK VDPWR VGND; do
  echo " $PINS " | grep -q " $p " || { echo "pin $p not in [$PINS]"; exit 1; }; done
if [ "$STAGE" != "pre" ]; then
  tied=$(awk '/^Vtie/ {print $2}' $NET)
  bad=$(awk '/^X/ && /fet/ {print $5}' $NET | sort -u | grep -v -x -F -f <(printf '%s\n' $PINS $tied))
  if [ -n "$bad" ] && [ -z "$FORCE" ]; then
    echo "WARNING: device bulk on non-pin net(s): $bad"
    echo "Add them to TIES in env.sh (e.g. TIES=\"$(echo $bad | awk '{print $1}')=VGND\"), re-run the PEX script, or use FORCE=1."; exit 1
  fi
fi
rm -rf $OUT; mkdir -p $OUT/sweeps
python3 gen.py $STAGE $NET || exit 1
ls $OUT/tb_*.spice | xargs -P ${JOBS:-$(nproc)} -n1 sh -c 'f=$0; ngspice -b "$f" > "${f%.spice}.log" 2>&1'
python3 collect.py $STAGE
