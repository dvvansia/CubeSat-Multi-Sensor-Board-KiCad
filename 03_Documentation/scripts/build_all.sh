#!/bin/sh
# Rebuild everything from the scripts: library, schematics, ERC, netlist checks, PDF/SVG/BOM, PNG previews.
# Run from 03_Documentation/scripts:  sh build_all.sh
set -e
R=../..
CLI="/c/Program Files/KiCad/9.0/bin/kicad-cli.exe"
S=$R/00_Project/CubeSat_Multi_Sensor.kicad_sch
python gen_lib.py $R/01_Libraries
python check_lib.py $R > $R/05_Results/library_crosscheck.txt
python gen_board.py $R
"$CLI" sch erc --severity-all --format report -o $R/05_Results/ERC_report.rpt $S
"$CLI" sch erc --severity-all --format json -o $R/05_Results/ERC_report.json $S >/dev/null
"$CLI" sch export netlist -o $R/04_Exports/CubeSat_Multi_Sensor.net $S >/dev/null
python verify_nets.py $R > $R/05_Results/net_and_footprint_check.txt
"$CLI" sch export pdf -o $R/04_Exports/CubeSat_Multi_Sensor_Schematic.pdf $S >/dev/null
mkdir -p $R/04_Exports/svg && "$CLI" sch export svg -o $R/04_Exports/svg $S >/dev/null
"$CLI" sch export bom -o $R/04_Exports/CubeSat_Multi_Sensor_BOM.csv \
  --fields 'Reference,Value,Footprint,${QUANTITY},Manufacturer,MPN,Spec,${DNP}' \
  --labels 'Refs,Value,Footprint,Qty,Manufacturer,MPN,Spec,DNP' \
  --group-by 'Value,Footprint,MPN,Spec' --ref-range-delimiter '' $S >/dev/null
python render_sheets.py $R
tail -3 $R/05_Results/library_crosscheck.txt | tail -1
grep -E "ERC messages" $R/05_Results/ERC_report.rpt
grep -E "^nets checked|^components checked" $R/05_Results/net_and_footprint_check.txt
