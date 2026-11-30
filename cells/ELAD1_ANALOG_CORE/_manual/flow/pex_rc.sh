#!/bin/bash
source ./env.sh >/dev/null
rm -rf $PEXRC; mkdir -p $PEXRC; cd $PEXRC
mk_tail() { cat <<TCL
extract do local
extract all
ext2sim labels on
ext2sim
extresist tolerance 0
extresist threshold 0
extresist mindelay 0
extresist minres 0
extresist all
ext2spice cthresh 0
ext2spice rthresh 0
ext2spice extresist on
ext2spice -o ${CELL}_rc.spice
quit -noprompt
TCL
}
{ echo "gds read $GDS"; echo "load $CELL"; echo "select top cell"; echo "port makeall"
  echo "flatten ${CELL}_flat"; echo "load ${CELL}_flat"; echo "select top cell"; mk_tail; } > runA.tcl
{ echo "gds read $GDS"; echo "load $CELL"; echo "select top cell"; echo "port makeall"; mk_tail; } > runB.tcl
best=""; bestn=-1
for m in A B; do
  mkdir -p m$m; cp run$m.tcl m$m/run.tcl
  ( cd m$m; magic -dnull -noconsole -rcfile $MAGICRC run.tcl > pex_rc.log 2>&1 )
  tot=$(grep -E "Total Nets" m$m/pex_rc.log | grep -o -E '[0-9]+' | head -1); tot=${tot:-0}
  ext=$(grep -E "Nets extracted" m$m/pex_rc.log | grep -o -E '[0-9]+' | head -1); ext=${ext:-0}
  echo "method $m: Total Nets $tot, Nets extracted $ext"
  if [ -f m$m/${CELL}_rc.spice ] && [ "$ext" -gt "$bestn" ]; then best=$m; bestn=$ext; fi
done
[ -z "$best" ] && { echo "no netlist produced - see mA/pex_rc.log"; exit 1; }
echo "using method $best"
cp m$best/pex_rc.log pex_rc.log
{ echo ".subckt $CELL $PINS"
  grep -v '^\*' m$best/${CELL}_rc.spice | grep -v -i '^\.end' | grep -v -i '^\.subckt' | sed 's/\*\*[Ff][Ll][Oo][Aa][Tt][Ii][Nn][Gg].*$//'
  echo ".ends"; } > ${CELL}_rc_sub.spice
tie() {
  cp "$1" "${1%.spice}_raw.spice"; i=0
  for pair in $TIES; do n=${pair%%=*}; to=${pair##*=}
    if grep -q -F " $n " "$1" || grep -q -F " $n$" "$1"; then i=$((i+1)); sed -i "/^\.ends/i Vtie$i $n $to 0" "$1"; echo "virtual tie: $n -> $to"
    else echo "tie: $n not found in this netlist"; fi
  done; }
tie ${CELL}_rc_sub.spice
echo "devices: $(grep -c '^X' ${CELL}_rc_sub.spice)"
for n in $PINS; do echo "wire resistors on $n: $(grep -E "^R[0-9]+ $n[. ]" ${CELL}_rc_sub.spice | wc -l)"; done
echo "largest wire R (ohm):"; grep '^R' ${CELL}_rc_sub.spice | sort -k4 -g | tail -2
echo "bulk nets that are NOT pins:"
awk '/^X/ && /fet/ {print $5}' ${CELL}_rc_sub.spice | sort -u | grep -v -x -F -f <(printf '%s\n' $PINS $(for p in $TIES; do echo ${p%%=*}; done)) || echo "  none - OK"
