#!/bin/bash
export CELL=tt_um_epicalopensource_elad1
export CELLDIR=/foss/designs/ELAD-1/cells/tt_um_epicalopensource_elad1
export PDK_ROOT=${PDK_ROOT:-/foss/pdks}
export LIB=$PDK_ROOT/sky130A/libs.tech/ngspice/sky130.lib.spice
export SCLIB=$PDK_ROOT/sky130A/libs.ref/sky130_fd_sc_hd/spice/sky130_fd_sc_hd.spice
export MAGICRC=$PDK_ROOT/sky130A/libs.tech/magic/sky130A.magicrc
export GDS=$CELLDIR/layout/$CELL.gds
export SCH=$CELLDIR/netlist/$CELL.spice
export FLOW=$CELLDIR/_manual/flow
export RES=$CELLDIR/_manual/results_dc
export PEXC=$CELLDIR/_manual/pex
export PEXRC=$CELLDIR/_manual/pex_rc
# virtual ties, "net=target" pairs, e.g. TIES="VPWR=VDPWR". Fill only if pex_c.sh reports a power/bulk net that is not a pin.
export TIES=""
# test settings
export VDD=${VDD:-1.8} IREF_UA=${IREF_UA:-20} IB_UA=${IB_UA:-20} VQ=${VQ:-0.7} VCM=${VCM:-1.0} VDRAIN=${VDRAIN:-1.2} CPIN=${CPIN:-2p}
export TCLK_NS=${TCLK_NS:-100}                 # digital clock period
export TS_NS=$((20*TCLK_NS)) RAMP_NS=2000      # control settled at TS, analog ramps run TS .. TS+RAMP
export CONDS=${CONDS:-"tt:27 ss:85 ss:-20 ff:85 ff:-20"}   # CONDS=all for the 15 corner/temp points
[ -f "$FLOW/codes.env" ] && source "$FLOW/codes.env"       # CODE_MG ... written by probe_ctrl.sh
[ -f "$FLOW/ties.env" ] && source "$FLOW/ties.env"
export CODE_MG CODE_MC CODE_PG CODE_PC CODE_N CODE_HT CODE_IDLE
# ports = schematic subckt ports, plus VDPWR when the schematic header does not list it
P=$(awk -v c="$CELL" 'tolower($1)==".subckt" && toupper($2)==toupper(c){f=1; for(i=3;i<=NF;i++) p=p" "$i; next}
  f && /^\+/ {for(i=2;i<=NF;i++) p=p" "$i; next} f{exit} END{print p}' "$SCH" 2>/dev/null | tr ' ' '\n' | grep -v '=' | tr '\n' ' ')
echo " $P " | grep -q -i " VDPWR " || P="$P VDPWR"
export PINS="$P"
echo "CELL=$CELL"; echo "PINS=[$PINS]"; echo "CODES: MG=$CODE_MG MC=$CODE_MC PG=$CODE_PG PC=$CODE_PC N=$CODE_N HT=$CODE_HT IDLE=$CODE_IDLE"
ls -l "$GDS" "$SCH" "$LIB" "$SCLIB" "$MAGICRC"
cd "$FLOW" 2>/dev/null
