#!/bin/sh
# Valida la ficha, crea la copia limpia y guarda los hashes antes de verificarla.
# Uso: sh scripts/lanzar_verificacion.sh <carpeta>
set -e
e="$1"
.venv/bin/python -I scripts/validar_ficha.py "data/fichas/$e.json" || true
.venv/bin/python -I scripts/preparar_verificacion.py "data/fichas/$e.json" "data/verificacion/entrada/$e.json"
shasum -a 256 "data/fichas/$e.json" "data/verificacion/entrada/$e.json" "data/raw/pliegos/$e"/* > "data/verificacion/entrada/$e.sha256"
echo "$e: $(wc -l < "data/verificacion/entrada/$e.sha256" | tr -d ' ') ficheros con hash"
