"""Ayuda con los documentos que el usuario descarga con su navegador. No usa la red.

Uso:
  python -I scripts/organizar_descargas.py lista
      Crea DESCARGAS_PENDIENTES.md, con los enlaces de los PDF que faltan.
  python -I scripts/organizar_descargas.py ordenar <carpeta>
      Busca esos PDF en la carpeta y los COPIA al proyecto. No mueve, borra ni
      sobrescribe nada. Si no está seguro de a qué licitación pertenece uno, no lo copia.
"""
import base64
import hashlib
import json
import re
import sys
from pathlib import Path

import pdfplumber
from lxml import etree

BASE = Path(__file__).resolve().parents[1]
PLIEGOS = BASE / "data/raw/pliegos"


def nombre_seguro(texto):
    return re.sub(r"[^A-Za-z0-9._-]", "_", texto)


def simplificar(texto):
    return re.sub(r"[^a-z0-9]", "", texto.lower())


def nombre_original(nombre):
    """Quita lo que añaden PLACSP ('DOC' + 14 cifras) y el navegador (' (1)')."""
    nombre = re.sub(r"^DOC\d{14}[ _-]*", "", nombre)
    return simplificar(re.sub(r" ?\(\d+\)(?=\.pdf$)", "", nombre, flags=re.I))


def huellas_oficiales(carpeta):
    """Huella SHA-1 que el registro de PLACSP da a cada documento: {nombre: huella}."""
    registro = carpeta / "ANUNCIO_ATOM.xml"
    if not registro.exists():
        return {}
    lector = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False)
    huellas = {}
    for nodo in etree.parse(str(registro), lector).iter("{*}DocumentHash"):
        referencia = nodo.getparent()
        while referencia is not None and not etree.QName(referencia).localname.endswith(
                "DocumentReference"):
            referencia = referencia.getparent()
        nombre = referencia.findtext("{*}ID") if referencia is not None else None
        if nombre and nodo.text:
            huellas[nombre] = nodo.text.strip()
    return huellas


def huella(datos):
    return base64.b64encode(hashlib.sha1(datos).digest()).decode()


def pendientes():
    """PDF con nombre asignado en documentos.json que todavía no están en el proyecto."""
    candidatas = json.loads((BASE / "data/listado.json").read_text(encoding="utf-8"))["candidatas"]
    faltan = []
    for c in candidatas:
        carpeta = PLIEGOS / nombre_seguro(c["expediente"])
        inventario = carpeta / "documentos.json"
        if not inventario.exists():
            continue
        huellas = huellas_oficiales(carpeta)
        for d in json.loads(inventario.read_text(encoding="utf-8")):
            destino = d.get("destino")
            if destino and not (carpeta / destino).exists():
                faltan.append({"candidata": c, "doc": d, "ruta": carpeta / destino,
                               "huella": huellas.get(d["nombre"])})
    return faltan


def crear_lista():
    faltan = pendientes()
    por_expediente = {}
    for f in faltan:
        por_expediente.setdefault(f["candidata"]["expediente"], []).append(f)
    lineas = ["# Documentos que faltan por descargar", "",
              "Abre cada enlace con tu navegador y guarda el PDF en **Descargas**, sin cambiarle",
              "el nombre. Si ves `Request Rejected`, no insistas y avisa.", "",
              f"**Pliegos con enlace directo: {len(faltan)} PDF de {len(por_expediente)} "
              "licitaciones.**", ""]
    for numero, (expediente, docs) in enumerate(por_expediente.items(), 1):
        c = docs[0]["candidata"]
        titulo = " ".join(c["titulo"].split())
        lineas += [f"## {numero}. {expediente}", "", f"{c['organo']}: {titulo}", ""]
        lineas += [f"- [ ] [{d['ruta'].stem}: {d['doc']['nombre']}]({d['doc']['url']})" for d in docs]
        lineas += [f"- Ficha, por si falla algún enlace: [abrir]({c['enlaces'][0]})", ""]
    candidatas = json.loads((BASE / "data/listado.json").read_text(encoding="utf-8"))["candidatas"]
    anuncios = sin_anuncio(candidatas)
    if anuncios:
        lineas += [f"# Anuncios de licitación ({len(anuncios)} PDF)", "",
                   "Abre cada ficha, baja hasta **Anuncios y Documentos** y, en la fila",
                   "**Anuncio de Licitación**, pulsa el icono **PDF**. Guárdalo en Descargas sin",
                   "cambiarle el nombre. Si hay varios anuncios o alguna rectificación, descárgalos",
                   "todos y avisa.", ""]
        lineas += [f"- [ ] [{c['expediente']}]({c['enlaces'][0]})" for c in anuncios] + [""]
    sin_enlace = [c for c in candidatas if not c["pcap"] and not c["ppt"]
                  and not (PLIEGOS / nombre_seguro(c["expediente"]) / "PCAP.pdf").exists()]
    if sin_enlace:
        lineas += ["# Sin enlaces a los pliegos", "",
                   "Abre la ficha y descarga el PCAP, el PPT y, si los hay, el cuadro, los anexos,",
                   "las correcciones y el anuncio. Avisa cuando los tengas: el script no los reconoce.", ""]
        for c in sin_enlace:
            lineas += [f"- [ ] [{c['expediente']}: {c['organo']}]({c['enlaces'][0]})"]
        lineas.append("")
    otros = pedidos_por_verificadores(candidatas)
    if otros:
        lineas += ["# Opcional: otros documentos citados en la verificación", "",
                   "No hacen falta para entregar: solo ayudarían a resolver dudas concretas. El script",
                   "no los copia, así que avisa si descargas alguno.", ""]
        for expedientes, nombre, url in otros:
            texto = f"[{nombre}]({url})" if url else f"{nombre} (sin enlace en la fuente)"
            lineas.append(f"- [ ] {' y '.join(expedientes)}: {texto}")
        lineas.append("")
    (BASE / "DESCARGAS_PENDIENTES.md").write_text("\n".join(lineas), encoding="utf-8")
    print(f"DESCARGAS_PENDIENTES.md: {len(faltan)} PDF de {len(por_expediente)} licitaciones; "
          f"{len(anuncios)} anuncios; {len(sin_enlace)} sin enlaces; "
          f"{len(otros)} pedidos por la verificación")


def pedidos_por_verificadores(candidatas):
    """Documentos que el verificador necesita para algún campo, sin repetir el mismo archivo."""
    pedidos = {}
    for c in candidatas:
        carpeta = nombre_seguro(c["expediente"])
        estado = BASE / "data/estado" / f"{carpeta}.json"
        inventario = PLIEGOS / carpeta / "documentos.json"
        if not estado.exists() or not inventario.exists():
            continue
        huellas = huellas_oficiales(PLIEGOS / carpeta)
        docs = json.loads(inventario.read_text(encoding="utf-8"))
        faltan = json.loads(estado.read_text(encoding="utf-8"))["faltan_segun_verificador"]
        for pedido in faltan["necesarios"]:
            texto = pedido["documento"]
            if texto.startswith("ANUNCIO"):  # ya está en la lista de anuncios
                continue
            doc = next((d for d in docs if d["nombre"] in texto), None)
            if doc and (doc.get("archivo") or doc.get("destino")):
                continue
            nombre = doc["nombre"] if doc else texto
            clave = huellas.get(nombre) or (c["expediente"], nombre)
            pedidos.setdefault(clave, ([], nombre, doc["url"] if doc else None))[0].append(c["expediente"])
    return list(pedidos.values())


def sin_anuncio(candidatas):
    """Candidatas de PLACSP a las que les falta el anuncio de licitación en PDF."""
    return [c for c in candidatas if "643" in c["fuentes"] and c["fechas_doc_cn"]
            and not (PLIEGOS / nombre_seguro(c["expediente"]) / "ANUNCIO.pdf").exists()]


def elegir_anuncio(contenido, candidatas):
    """El PDF tiene que ser un anuncio e indicar el expediente de una sola candidata."""
    if "anunciodelicitaci" not in contenido:
        return None
    posibles = [c for c in candidatas
                if re.search("expediente" + simplificar(c["expediente"]) + r"(?!\d)", contenido)]
    return posibles[0] if len(posibles) == 1 else None


def texto_pdf(ruta):
    with pdfplumber.open(ruta) as pdf:
        return simplificar(" ".join(p.extract_text() or "" for p in pdf.pages))


def elegir_por_huella(datos, faltan):
    """Documentos pendientes con la misma huella oficial que el PDF.

    Es la prueba más segura: el archivo es idéntico al publicado. Puede haber varios,
    porque dos licitaciones pueden compartir el mismo pliego.
    """
    calculada = huella(datos)
    return [f for f in faltan if f.get("huella") == calculada]


def elegir(nombre, contenido, faltan):
    """Sin huella oficial: devuelve el documento que corresponde, o None si no es seguro.

    El nombre no basta: muchas licitaciones usan "PCAP.pdf". El PDF tiene que contener
    el número de expediente, y solo puede coincidir con un documento pendiente.
    """
    faltan = [f for f in faltan if not f.get("huella")]
    posibles = [f for f in faltan
                if simplificar(f["doc"]["nombre"]) == nombre_original(nombre)
                and simplificar(f["candidata"]["expediente"]) in contenido]
    return posibles[0] if len(posibles) == 1 else None


def ordenar(carpeta):
    faltan = pendientes()
    nombres = {simplificar(f["doc"]["nombre"]) for f in faltan}
    candidatas = json.loads((BASE / "data/listado.json").read_text(encoding="utf-8"))["candidatas"]
    anuncios = sin_anuncio(candidatas)
    dudosos = 0
    for ruta in sorted(Path(carpeta).expanduser().glob("*.[pP][dD][fF]")):
        # Solo se abren los PDF con el nombre de un documento pendiente o con el que
        # PLACSP suele dar a los anuncios (DOC_CN2026-000123456.pdf).
        es_anuncio = re.match(r"DOC_CN\d{4}-\d+", ruta.name)
        if not es_anuncio and nombre_original(ruta.name) not in nombres:
            continue
        datos = ruta.read_bytes()
        if not datos.startswith(b"%PDF"):
            print(f"NO ES UN PDF: {ruta.name}")
            dudosos += 1
            continue
        if es_anuncio:
            candidata = elegir_anuncio(texto_pdf(ruta), anuncios)
            if candidata is None:
                print(f"ANUNCIO SIN IDENTIFICAR O YA COPIADO: {ruta.name}")
                dudosos += 1
                continue
            destino = PLIEGOS / nombre_seguro(candidata["expediente"]) / "ANUNCIO.pdf"
            destino.write_bytes(datos)
            anuncios.remove(candidata)
            print(f"COPIADO: {ruta.name} -> {candidata['expediente']} / ANUNCIO.pdf")
            continue
        elegidos = elegir_por_huella(datos, faltan)
        prueba = "huella oficial"
        if not elegidos:
            elegido = elegir(ruta.name, texto_pdf(ruta), faltan)
            elegidos = [elegido] if elegido else []
            prueba = "nombre y expediente"
        if not elegidos:
            print(f"SIN IDENTIFICAR O YA COPIADO: {ruta.name}")
            dudosos += 1
            continue
        for e in elegidos:
            e["ruta"].write_bytes(datos)
            faltan.remove(e)
            print(f"COPIADO ({prueba}): {ruta.name} -> {e['candidata']['expediente']} / {e['ruta'].name}")
    print(f"Faltan {len(faltan)} PDF y {len(anuncios)} anuncios; {dudosos} sin identificar")


def main():
    if sys.argv[1:] == ["lista"]:
        crear_lista()
    elif len(sys.argv) == 3 and sys.argv[1] == "ordenar":
        ordenar(sys.argv[2])
    else:
        print(__doc__, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
