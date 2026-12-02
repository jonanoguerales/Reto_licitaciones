"""Reúne el anuncio oficial de una candidata y hace inventario de sus documentos.

Uso: python -I scripts/reunir_anuncio.py <expediente> [<expediente> ...]

Cataluña: descarga el JSON oficial de la publicación (ANUNCIO_JSON.json) y, si existe,
          el PDF del anuncio (ANUNCIO.pdf). Mismo horario y pausas que los pliegos.
PLACSP:   no usa la red. Copia del ZIP la última versión del registro (ANUNCIO_ATOM.xml).
          Si el usuario tiene el anuncio en PDF, se guarda a mano como ANUNCIO.pdf.

En los dos casos escribe documentos.json: qué documentos oficiales hay y si están aquí.
"""
import importlib.util
import json
import re
import ssl
import sys
import time
import zipfile
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

import certifi
import httpx
from lxml import etree

BASE = Path(__file__).resolve().parents[1]
ATOM = "{http://www.w3.org/2005/Atom}"
ZIPS = {"643": "licitacionesPerfilesContratanteCompleto3_202611.zip",
        "1044": "PlataformasAgregadasSinMenores_202611.zip"}

# Reutiliza el horario, la pausa y el servidor permitido del otro script.
_spec = importlib.util.spec_from_file_location(
    "descargar_pliegos", Path(__file__).with_name("descargar_pliegos.py"))
pliegos = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pliegos)


def nombre_complementario(nombre):
    """Nombre local de un PDF complementario que puede hacer falta para la ficha."""
    if not nombre.lower().endswith(".pdf"):
        return None
    for patron, destino in ((r"anunci", "ANUNCIO.pdf"),
                            (r"cuadro|quadre|car[aá]tula|^ccc\.pdf$", "CUADRO.pdf"),
                            (r"esmena|rectifica|correcci[oó]n", "RECTIFICACION.pdf"),
                            (r"anexo|annex", "ANEXOS.pdf")):
        if re.search(patron, nombre, re.I):
            return destino
    return None


def pedir(cliente, url):
    partes = urlparse(url)
    if partes.scheme != "https" or partes.hostname != pliegos.SERVIDOR:
        sys.exit(f"Servidor no permitido: {partes.hostname}")
    if not pliegos.en_horario():
        sys.exit("Fuera del horario permitido (19:00-07:00)")
    r = cliente.get(url)
    time.sleep(pliegos.PAUSA)
    if r.status_code != 200:
        sys.exit(f"HTTP {r.status_code}. Paro.")
    return r.content


def documentos_del_json(nodo, grupo=""):
    """Busca en todo el JSON los objetos con id, título y hash: son los documentos."""
    if isinstance(nodo, dict):
        if nodo.get("titol") and nodo.get("hash") and nodo.get("id"):
            yield grupo, nodo
        else:
            for clave, hijo in nodo.items():
                # Dentro de cada grupo hay una clave por idioma ("ca", "es"...).
                yield from documentos_del_json(hijo, grupo if len(clave) == 2 else clave)
    elif isinstance(nodo, list):
        for hijo in nodo:
            yield from documentos_del_json(hijo, grupo)


def anuncio_catalan(candidata, carpeta):
    filas = json.loads((BASE / "data/raw/catalunya/anuncis_2026-11-24.json")
                       .read_text(encoding="utf-8"))
    urls = {f["url_json_licitacio"]["url"] for f in filas
            if f.get("url_json_licitacio") and f["enllac_publicacio"]["url"] in candidata["enlaces"]}
    if len(urls) != 1:
        sys.exit(f"{candidata['expediente']}: hay {len(urls)} JSON posibles del anuncio")
    inventario = []
    with httpx.Client(verify=ssl.create_default_context(cafile=certifi.where()),
                      timeout=60) as cliente:
        destino = carpeta / "ANUNCIO_JSON.json"
        if not destino.exists():
            contenido = pedir(cliente, urls.pop())
            json.loads(contenido)  # falla si no es JSON
            destino.write_bytes(contenido)
        publicacion = json.loads(destino.read_text(encoding="utf-8"))
        vistos = set()
        for grupo, doc in documentos_del_json(publicacion):
            if doc["id"] in vistos:
                continue
            vistos.add(doc["id"])
            url = (f"https://{pliegos.SERVIDOR}/portal-api/descarrega-document/"
                   f"{doc['id']}/{doc['hash']}")
            archivo = None
            for tipo in ("pcap", "ppt"):
                for i, d in enumerate(candidata[tipo], 1):
                    if f"/{doc['id']}/" in d["url"]:
                        sufijo = f"_{i}" if len(candidata[tipo]) > 1 else ""
                        archivo = f"{tipo.upper()}{sufijo}.pdf"
            if archivo is None and grupo == "altresDocuments":
                archivo = nombre_complementario(doc["titol"])
                if archivo and archivo in {d["destino"] for d in inventario}:
                    print(f"AVISO: hay más de un {archivo}; no se descarga {doc['titol']}")
                    archivo = None
                if archivo and not (carpeta / archivo).exists():
                    contenido = pedir(cliente, url)
                    if contenido.startswith(b"%PDF"):
                        (carpeta / archivo).write_bytes(contenido)
            destino_local = archivo
            if archivo and not (carpeta / archivo).exists():
                archivo = None
            inventario.append({"grupo": grupo, "nombre": doc["titol"], "url": url,
                               "destino": destino_local, "archivo": archivo})
    return inventario


def registro_atom(candidata, carpeta):
    feed, numero = candidata["id"].split(":")
    ultima = None
    lector = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False)
    with zipfile.ZipFile(BASE / "data/raw/placsp" / ZIPS[feed]) as z:
        for nombre in z.namelist():
            contenido = z.read(nombre)
            if not nombre.endswith(".atom") or f"/{numero}<".encode() not in contenido:
                continue
            for entrada in etree.fromstring(contenido, lector).findall(ATOM + "entry"):
                if entrada.findtext(ATOM + "id").rsplit("/", 1)[-1] == numero:
                    texto = entrada.findtext(ATOM + "updated")
                    # Python 3.9 solo lee fracciones de 3 o 6 cifras: se completan a 6.
                    texto = re.sub(r"\.(\d{1,6})\d*", lambda m: "." + m.group(1).ljust(6, "0"), texto)
                    fecha = datetime.fromisoformat(texto)
                    if ultima is None or fecha > ultima[0]:
                        ultima = (fecha, entrada)
    if ultima is None:
        sys.exit(f"{candidata['expediente']}: no está en el ZIP")
    (carpeta / "ANUNCIO_ATOM.xml").write_bytes(
        etree.tostring(ultima[1], pretty_print=True, encoding="utf-8"))
    grupos = (("pcap", candidata["pcap"]), ("ppt", candidata["ppt"]),
              ("otros", candidata["otros_documentos"]))
    inventario = []
    for grupo, docs in grupos:
        for i, doc in enumerate(docs, 1):
            archivo = grupo.upper() + (f"_{i}" if len(docs) > 1 else "") + ".pdf"
            if grupo == "otros":
                archivo = nombre_complementario(doc["nombre"])
            # Un mismo fichero puede figurar como PCAP y como PPT: basta con guardarlo una vez.
            if any(d["nombre"] == doc["nombre"] and d["destino"] for d in inventario):
                archivo = None
            if archivo in {d["destino"] for d in inventario if d["destino"]}:
                print(f"AVISO: hay más de un {archivo}: {doc['nombre']}")
                archivo = None
            existe = bool(archivo) and (carpeta / archivo).exists()
            inventario.append({"grupo": grupo, "nombre": doc["nombre"], "url": doc["url"],
                               "destino": archivo or None, "archivo": archivo if existe else None})
    return inventario


def main():
    candidatas = json.loads((BASE / "data/listado.json").read_text(encoding="utf-8"))["candidatas"]
    for expediente in sys.argv[1:]:
        encontradas = [c for c in candidatas if c["expediente"] == expediente]
        if len(encontradas) != 1:
            sys.exit(f"{expediente}: hay {len(encontradas)} candidatas con ese expediente")
        candidata = encontradas[0]
        carpeta = BASE / "data/raw/pliegos" / pliegos.nombre_seguro(expediente)
        carpeta.mkdir(parents=True, exist_ok=True)
        if "api_catalunya" in candidata["fuentes"]:
            inventario = anuncio_catalan(candidata, carpeta)
        else:
            inventario = registro_atom(candidata, carpeta)
        if (carpeta / "ANUNCIO.pdf").exists() and not any(
                d["archivo"] == "ANUNCIO.pdf" for d in inventario):
            # Sin DOC_CN no hay anuncio de licitación: el PDF es el «Documento de Pliegos».
            nombre = ("Anuncio descargado por el usuario" if candidata["fechas_doc_cn"]
                      else "Documento de Pliegos (DOC_CD) descargado por el usuario")
            inventario.append({"grupo": "anuncio", "nombre": nombre,
                               "url": None, "destino": "ANUNCIO.pdf", "archivo": "ANUNCIO.pdf"})
        (carpeta / "documentos.json").write_text(
            json.dumps(inventario, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\n{expediente}:")
        for d in inventario:
            print(f"  [{d['archivo'] or 'NO DESCARGADO'}] {d['grupo']}: {d['nombre']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
