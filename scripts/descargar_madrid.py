"""Descarga el feed oficial de licitaciones de la Comunidad de Madrid, página a página.

Uso: python -I scripts/descargar_madrid.py

Es el feed que PLACSP usa para recoger los datos de Madrid. Su robots.txt lo permite.
Condiciones: citar la fuente y la fecha de actualización, y no alterar los datos.
Solo sigue los enlaces "next" del propio feed. Si recibe otra cosa, se detiene.
"""
import ssl
import sys
import time
from pathlib import Path

import certifi
import httpx
from lxml import etree

BASE = Path(__file__).resolve().parents[1]
CARPETA = BASE / "data/raw/madrid"
INICIO = "https://contratos-publicos.comunidad.madrid/feed/licitaciones2"
ATOM = "{http://www.w3.org/2005/Atom}"
PAUSA = 5        # segundos entre peticiones
MAX_PAGINAS = 60


def main():
    CARPETA.mkdir(parents=True, exist_ok=True)
    lector = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False,
                             huge_tree=True)
    url, vistas, total = INICIO, set(), 0
    contexto = ssl.create_default_context(cafile=certifi.where())
    with httpx.Client(verify=contexto, timeout=90) as cliente:
        while url and len(vistas) < MAX_PAGINAS:
            if url in vistas or not url.startswith(INICIO):
                sys.exit(f"Enlace inesperado: {url}")
            destino = CARPETA / f"pagina_{len(vistas):02d}.atom"
            if destino.exists():
                contenido = destino.read_bytes()
            else:
                r = cliente.get(url)
                time.sleep(PAUSA)
                if r.status_code != 200:
                    sys.exit(f"HTTP {r.status_code} en {url}. Paro.")
                contenido = r.content
            try:
                feed = etree.fromstring(contenido, lector)
            except etree.XMLSyntaxError as e:
                sys.exit(f"{url} no es XML válido ({e}). Paro.")
            if feed.tag != ATOM + "feed":
                sys.exit(f"{url} no es un feed Atom. Paro.")
            destino.write_bytes(contenido)
            vistas.add(url)
            entradas = len(feed.findall(ATOM + "entry"))
            total += entradas
            if not entradas:
                # El feed sigue enlazando páginas vacías después de la última: aquí acaba.
                url = None
                break
            siguiente = [e.get("href") for e in feed.findall(ATOM + "link")
                         if e.get("rel") == "next"]
            url = siguiente[0] if siguiente else None
    print(f"{len(vistas)} páginas, {total} entradas"
          + ("" if url is None else " (INCOMPLETO: quedan páginas)"))
    return 0 if url is None else 1


if __name__ == "__main__":
    sys.exit(main())
