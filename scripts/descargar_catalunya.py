"""Descarga todas las filas catalanas cuya fecha de anuncio es la indicada.

Uso:    python -I scripts/descargar_catalunya.py 2026-11-24
Salida: data/raw/catalunya/anuncis_<fecha>.json (respuesta cruda de la API).
Si el fichero ya existe se reutiliza y no se hace ninguna petición.
"""
import json
import sys
import time
from datetime import date, timedelta
from pathlib import Path

import httpx

RAIZ = Path(__file__).resolve().parent.parent
URL = "https://analisi.transparenciacatalunya.cat/resource/ybgg-dgi6.json"
LIMITE = 1000        # filas por página
PAUSA = 3.5          # segundos entre peticiones (mínimo acordado: 3)


def pedir_pagina(cliente, dia, desplazamiento):
    siguiente = (date.fromisoformat(dia) + timedelta(days=1)).isoformat()
    respuesta = cliente.get(URL, params={
        "$where": f"data_publicacio_anunci >= '{dia}T00:00:00' "
                  f"and data_publicacio_anunci < '{siguiente}T00:00:00'",
        "$order": ":id",                 # orden estable: sin él la paginación no es fiable
        "$limit": LIMITE,
        "$offset": desplazamiento,
    })
    # Un 200 no basta: también se comprueba el tipo y la forma del contenido.
    if respuesta.status_code != 200:
        sys.exit(f"Rechazo de la API ({respuesta.status_code}): {respuesta.text[:300]}")
    if "json" not in respuesta.headers.get("content-type", ""):
        sys.exit("La respuesta no es JSON: " + respuesta.headers.get("content-type", "?"))
    filas = respuesta.json()
    if not isinstance(filas, list) or not all(isinstance(f, dict) for f in filas):
        sys.exit("La respuesta JSON no es una lista de filas")
    return filas


def main():
    dia = date.fromisoformat(sys.argv[1]).isoformat()
    destino = RAIZ / "data" / "raw" / "catalunya" / f"anuncis_{dia}.json"
    if destino.exists():
        print("Ya existe, se reutiliza:", destino)
        return
    filas = []
    # httpx verifica los certificados TLS por defecto.
    with httpx.Client(timeout=60) as cliente:
        while True:
            pagina = pedir_pagina(cliente, dia, len(filas))
            filas += pagina
            if len(pagina) < LIMITE:     # página incompleta = última
                break
            time.sleep(PAUSA)
    if not filas:
        sys.exit("La API no ha devuelto ninguna fila: no se guarda nada")
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(filas, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(filas), "filas guardadas en", destino)


if __name__ == "__main__":
    main()
