#!/bin/bash
export CELL=ELAD1_ANALOG_CORE
export CELLDIR=/foss/designs/ELAD-1/cells/ELAD1_ANALOG_CORE
export PDK_ROOT=${PDK_ROOT:-/foss/pdks}
export LIB=$PDK_ROOT/sky130A/libs.tech/ngspice/sky130.lib.spice
export MAGICRC=$PDK_ROOT/sky130A/libs.tech/magic/sky130A.magicrc
export GDS=$CELLDIR/layout/$CELL.gds
export SCH=$CELLDIR/netlist/$CELL.spice
export FLOW=$CELLDIR/_manual/flow
export RES=$CELLDIR/_manual/results_dc
export PEXC=$CELLDIR/_manual/pex
export PEXRC=$CELLDIR/_manual/pex_rc
# virtual ties for nets Magic names separately, as "net=target" pairs. Leave empty until pex_c.sh reports a bulk net that is not a pin,
# e.g. TIES="VSUBS=VGND w_338_2400#=VDPWR"
export TIES=""
export VDD=${VDD:-1.8} IREF_UA=${IREF_UA:-20} IB_UA=${IB_UA:-20} VQ=${VQ:-0.7} VCM=${VCM:-1.0} VDRAIN=${VDRAIN:-1.2} CPIN=${CPIN:-2p}
export PINS=$(awk -v c="$CELL" 'tolower($1)==".subckt" && toupper($2)==toupper(c){f=1; for(i=3;i<=NF;i++) p=p" "$i; next}
  f && /^\+/ {for(i=2;i<=NF;i++) p=p" "$i; next} f{exit} END{print p}' "$SCH" 2>/dev/null | tr ' ' '\n' | grep -v '=' | tr '\n' ' ')
echo "CELL=$CELL"; echo "PINS=[$PINS]"
ls -l "$GDS" "$SCH" "$LIB" "$MAGICRC"
cd "$FLOW" 2>/dev/null
