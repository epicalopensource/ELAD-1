gds read /foss/designs/ELAD-1/cells/tt_um_epicalopensource_elad1/layout/tt_um_epicalopensource_elad1.gds
load tt_um_epicalopensource_elad1
select top cell
port makeall
flatten tt_um_epicalopensource_elad1_flat
load tt_um_epicalopensource_elad1_flat
select top cell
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
ext2spice -o tt_um_epicalopensource_elad1_rc.spice
quit -noprompt
