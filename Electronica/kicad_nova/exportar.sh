#!/usr/bin/env bash
# Exporta los esquemáticos: PDF de 3 hojas, SVG y PNG por hoja, lista de materiales, netlist y ERC.
set -euo pipefail
cd "$(dirname "$0")"
python3 generar_esquematicos.py
kicad-cli sch erc -o erc.rpt nova.kicad_sch >/dev/null
kicad-cli sch export pdf -o Esquematicos_Nova_Spot_Micro.pdf nova.kicad_sch >/dev/null
mkdir -p svg png
kicad-cli sch export svg -o svg nova.kicad_sch >/dev/null
pdftoppm -r 300 -png Esquematicos_Nova_Spot_Micro.pdf png/hoja
kicad-cli sch export bom -o lista_materiales.csv --group-by Value --ref-range-delimiter "" \
  --fields 'Reference,Value,${QUANTITY}' --labels 'Referencias,Valor,Cantidad' nova.kicad_sch >/dev/null
kicad-cli sch export netlist -o nova.net nova.kicad_sch >/dev/null
rm -f nova.pdf
echo "ERC: $(grep -c '; error' erc.rpt || true) errores"
