"""Descarga el PCAP y el PPT de las candidatas catalanas y vascas, de uno en uno.

Uso: python -I scripts/descargar_pliegos.py <expediente> [<expediente> ...]

Cataluña: solo de 19:00 a 07:00 (hora peninsular), por su robots.txt.
Euskadi: antes de cada descarga comprueba la copia de robots.txt de data/raw/robots/. Los pliegos de PLACSP los descarga el usuario: su web rechaza los scripts.
"""
import importlib.util
import json
import re
import ssl
import sys
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

import certifi
import httpx

BASE = Path(__file__).resolve().parents[1]
SERVIDOR = "contractaciopublica.cat"
PAUSA = 3  # segundos entre peticiones
EUSKADI = "www.contratacion.euskadi.eus"
PAUSA_EUSKADI = 10

_spec = importlib.util.spec_from_file_location("robots", Path(__file__).with_name("robots.py"))
robots = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(robots)


def nombre_seguro(texto):
    return re.sub(r"[^A-Za-z0-9._-]", "_", texto)


def en_horario():
    hora = datetime.now(ZoneInfo("Europe/Madrid")).hour
    return hora >= 19 or hora < 7


def main():
    candidatas = json.loads((BASE / "data/listado.json").read_text(encoding="utf-8"))["candidatas"]
    fallos = 0
    # Verificación TLS activa, con las raíces de certifi. No se siguen redirecciones.
    with httpx.Client(verify=ssl.create_default_context(cafile=certifi.where()),
                      timeout=60) as cliente:
        for expediente in sys.argv[1:]:
            encontradas = [c for c in candidatas if c["expediente"] == expediente]
            if len(encontradas) != 1:
                print(f"{expediente}: hay {len(encontradas)} candidatas con ese expediente")
                fallos += 1
                continue
            carpeta = BASE / "data/raw/pliegos" / nombre_seguro(expediente)
            carpeta.mkdir(parents=True, exist_ok=True)
            for tipo in ("pcap", "ppt"):
                documentos = encontradas[0][tipo]
                for i, doc in enumerate(documentos, 1):
                    sufijo = f"_{i}" if len(documentos) > 1 else ""
                    destino = carpeta / f"{tipo.upper()}{sufijo}.pdf"
                    if destino.exists():
                        print(f"{expediente} {destino.name}: ya estaba")
                        continue
                    url = urlparse(doc["url"])
                    if url.scheme != "https" or url.hostname not in (SERVIDOR, EUSKADI):
                        print(f"{expediente} {destino.name}: servidor no permitido ({url.hostname})")
                        fallos += 1
                        continue
                    if url.hostname == SERVIDOR and not en_horario():
                        sys.exit("Fuera del horario permitido (19:00-07:00)")
                    if url.hostname == EUSKADI:
                        copia = BASE / "data/raw/robots" / f"{EUSKADI}.txt"
                        lista = robots.reglas(copia.read_text(encoding="latin-1"))
                        if not lista or not robots.permitida(lista, doc["url"]):
                            sys.exit(f"robots.txt no permite {doc['url']}. Paro.")
                    r = cliente.get(doc["url"])
                    time.sleep(PAUSA if url.hostname == SERVIDOR else PAUSA_EUSKADI)
                    # Un código 200 no basta: puede ser una página de error.
                    if r.status_code != 200 or not r.content.startswith(b"%PDF"):
                        sys.exit(f"{expediente} {destino.name}: no es un PDF "
                                 f"(HTTP {r.status_code}, {r.headers.get('content-type')}). Paro.")
                    destino.write_bytes(r.content)
                    print(f"{expediente} {destino.name}: {len(r.content)} bytes")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
