gds read /foss/designs/ELAD-1/cells/ELAD1_ANALOG_CORE/layout/ELAD1_ANALOG_CORE.gds
load ELAD1_ANALOG_CORE
select top cell
port makeall
flatten ELAD1_ANALOG_CORE_flat
load ELAD1_ANALOG_CORE_flat
select top cell
extract do local
extract all
ext2spice cthresh 0
ext2spice -o ELAD1_ANALOG_CORE_pex.spice
quit -noprompt
