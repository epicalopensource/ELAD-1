#!/bin/bash
source ./env.sh >/dev/null
rm -rf $PEXC; mkdir -p $PEXC && cd $PEXC
cat > run.tcl <<TCL
gds read $GDS
load $CELL
select top cell
port makeall
flatten ${CELL}_flat
load ${CELL}_flat
select top cell
extract do local
extract all
ext2spice cthresh 0
ext2spice -o ${CELL}_pex.spice
quit -noprompt
TCL
magic -dnull -noconsole -rcfile $MAGICRC run.tcl > magic.log 2>&1
{ echo ".subckt $CELL $PINS"
  grep -v '^\*' ${CELL}_pex.spice | grep -v -i '^\.end' | grep -v -i '^\.subckt' | sed 's/\*\*[Ff][Ll][Oo][Aa][Tt][Ii][Nn][Gg].*$//'
  echo ".ends"; } > ${CELL}_pex_sub.spice
tie() { cp "$1" "${1%.spice}_raw.spice"; i=0
  for pair in $TIES; do n=${pair%%=*}; to=${pair##*=}
    if grep -q -F " $n " "$1" || grep -q -F " $n$" "$1"; then i=$((i+1)); sed -i "/^\.ends/i Vtie$i $n $to 0" "$1"; echo "virtual tie: $n -> $to"
    else echo "tie: $n not found in this netlist"; fi
  done; }
tie ${CELL}_pex_sub.spice
echo "devices: $(grep -c '^X' ${CELL}_pex_sub.spice)  caps: $(grep -c '^C' ${CELL}_pex_sub.spice)"
echo "ports missing from the extracted netlist (label/name mismatch):"
awk -v pins="$PINS" 'BEGIN{n=split(pins,a," "); for(i=1;i<=n;i++) want[a[i]]=1}
  /^\.subckt/ {next} {for(i=1;i<=NF;i++) if($i in want) seen[$i]=1}
  END{m=0; for(p in want) if(!(p in seen)){print "  MISSING: " p; m=1} if(!m) print "  none - OK"}' ${CELL}_pex_sub.spice
echo "bulk nets (count):"; awk '/^X/ && /fet/ {print $5}' ${CELL}_pex_sub.spice | sort | uniq -c | sort -rn | head -8
echo "bulk nets that are NOT pins:"
awk '/^X/ && /fet/ {print $5}' ${CELL}_pex_sub.spice | sort -u | grep -v -x -F -f <(printf '%s\n' $PINS $(for p in $TIES; do echo ${p%%=*}; done)) | head -20 || true
