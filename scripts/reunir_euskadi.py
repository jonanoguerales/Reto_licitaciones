"""Reúne documentos oficiales de las licitaciones de Euskadi.

Uso:
  python -I scripts/reunir_euskadi.py documentos <expediente> [<expediente> ...]
      De cada candidata: la ficha oficial en PDF (ANUNCIO.pdf) y, si la página los
      enlaza, el cuadro, los anexos y las correcciones. Actualiza documentos.json.
  python -I scripts/reunir_euskadi.py cpv <enlaces.json> <salida.json>
      Lee los CPV de la ficha oficial de cada licitación ({id: enlace}). El feed de
      PLACSP solo suele traer el CPV principal de las licitaciones de Euskadi.

Antes de cada petición comprueba la copia de robots.txt. Pausa: 10 s.
"""
import html
import importlib.util
import json
import re
import ssl
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

import certifi
import httpx
import pdfplumber

BASE = Path(__file__).resolve().parents[1]
SERVIDOR = "www.contratacion.euskadi.eus"
PAUSA = 10
FICHAS = BASE / "data/raw/euskadi_fichas"
# Es la dirección que usa la función descargarFichero() de la página oficial.
DESCARGA = (f"https://{SERVIDOR}/ac70cPublicidadWar/downloadDokusiREST/"
            "descargaFicheroPorIdFichero?idFichero={}&R01HNoPortal=true")


def cargar(nombre):
    spec = importlib.util.spec_from_file_location(nombre, Path(__file__).with_name(nombre + ".py"))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


robots = cargar("robots")
REGLAS = robots.reglas((BASE / f"data/raw/robots/{SERVIDOR}.txt").read_text(encoding="latin-1"))


def pedir(cliente, url):
    if not REGLAS or urlsplit(url).hostname != SERVIDOR or not robots.permitida(REGLAS, url):
        sys.exit(f"No permitido: {url}")
    r = cliente.get(url)
    time.sleep(PAUSA)
    if r.status_code != 200:
        sys.exit(f"HTTP {r.status_code} en {url}. Paro.")
    return r.content


def codigo(enlace):
    m = re.search(r"/anuncio_contratacion/(exp[a-zA-Z0-9_-]+)/", enlace)
    if not m:
        sys.exit(f"Enlace de Euskadi no reconocido: {enlace}")
    return m.group(1)


def ficha_pdf(cliente, enlace):
    """Descarga una sola vez la ficha oficial en PDF."""
    FICHAS.mkdir(parents=True, exist_ok=True)
    destino = FICHAS / f"{codigo(enlace)}.pdf"
    if not destino.exists():
        contenido = pedir(cliente, f"https://{SERVIDOR}/contenidos/anuncio_contratacion/"
                                   f"{codigo(enlace)}/es_doc/adjuntos/fichaExpediente.pdf")
        if not contenido.startswith(b"%PDF"):
            sys.exit(f"{enlace}: la ficha no es un PDF. Paro.")
        destino.write_bytes(contenido)
    return destino


def texto(ruta):
    with pdfplumber.open(ruta) as pdf:
        return "\n".join(p.extract_text() or "" for p in pdf.pages)


def documentos(cliente, expedientes):
    anuncio = cargar("reunir_anuncio")
    candidatas = json.loads((BASE / "data/listado.json").read_text(encoding="utf-8"))["candidatas"]
    for expediente in expedientes:
        candidata = next(c for c in candidatas if c["expediente"] == expediente)
        enlace = next(e for e in candidata["enlaces"] if SERVIDOR in e)
        carpeta = BASE / "data/raw/pliegos" / anuncio.pliegos.nombre_seguro(expediente)
        ficha = ficha_pdf(cliente, enlace)
        if expediente not in texto(ficha):
            sys.exit(f"{expediente}: la ficha oficial es de otro expediente. Paro.")
        (carpeta / "ANUNCIO.pdf").write_bytes(ficha.read_bytes())

        inventario = json.loads((carpeta / "documentos.json").read_text(encoding="utf-8"))
        inventario = [d for d in inventario if d["destino"] != "ANUNCIO.pdf"]
        inventario.append({"grupo": "anuncio", "nombre": "fichaExpediente.pdf (ficha oficial)",
                           "url": enlace, "destino": "ANUNCIO.pdf", "archivo": "ANUNCIO.pdf"})
        pagina = pedir(cliente, enlace).decode("iso-8859-1")
        for numero, nombre in re.findall(r"descargarFichero\('(\d+)'\)\">\s*<i>(.*?)</i>", pagina):
            nombre = html.unescape(nombre).strip()
            if any(d["nombre"] == nombre for d in inventario):
                continue
            destino = anuncio.nombre_complementario(nombre)
            if destino and any(d["destino"] == destino for d in inventario):
                print(f"AVISO: hay más de un {destino}: {nombre}")
                destino = None
            url = DESCARGA.format(numero)
            if destino and not (carpeta / destino).exists():
                contenido = pedir(cliente, url)
                if not contenido.startswith(b"%PDF"):
                    sys.exit(f"{nombre} no es un PDF. Paro.")
                (carpeta / destino).write_bytes(contenido)
            inventario.append({"grupo": "página oficial", "nombre": nombre, "url": url,
                               "destino": destino, "archivo": destino})
        (carpeta / "documentos.json").write_text(
            json.dumps(inventario, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\n{expediente}:")
        for d in inventario:
            print(f"  [{d['archivo'] or 'NO DESCARGADO'}] {d['nombre']}")


def cpv(cliente, entrada, salida):
    resultado = {}
    for identificador, enlace in json.loads(Path(entrada).read_text(encoding="utf-8")).items():
        contenido = texto(ficha_pdf(cliente, enlace))
        resultado[identificador] = {
            "cpv": sorted(set(re.findall(r"CPV:\s*(\d{8})-\d", contenido))),
            "publicacion": (re.findall(r"Fecha de publicación:\s*(\S+ \S+)", contenido) or [None])[0]}
    Path(salida).write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(resultado)} licitaciones guardadas en {salida}")


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ("documentos", "cpv"):
        print(__doc__, file=sys.stderr)
        return 2
    contexto = ssl.create_default_context(cafile=certifi.where())
    with httpx.Client(verify=contexto, timeout=60) as cliente:
        if sys.argv[1] == "documentos":
            documentos(cliente, sys.argv[2:])
        else:
            cpv(cliente, *sys.argv[2:4])
    return 0


if __name__ == "__main__":
    sys.exit(main())
