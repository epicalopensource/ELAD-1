gds read /foss/designs/ELAD-1/cells/tt_um_epicalopensource_elad1/layout/tt_um_epicalopensource_elad1.gds
load tt_um_epicalopensource_elad1
select top cell
port makeall
flatten tt_um_epicalopensource_elad1_flat
load tt_um_epicalopensource_elad1_flat
select top cell
extract do local
extract all
ext2spice cthresh 0
ext2spice -o tt_um_epicalopensource_elad1_pex.spice
quit -noprompt
