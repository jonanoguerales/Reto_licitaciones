"""Lectura de las fuentes: los dos ZIP de PLACSP y el JSON de Cataluña.

Aquí solo se lee y se extraen campos. Los filtros están en recolectar.py.
"""
import json
import re
import zipfile
from datetime import datetime

from lxml import etree

ATOM = "{http://www.w3.org/2005/Atom}"
BORRADA = "{http://purl.org/atompub/tombstones/1.0}deleted-entry"
NS = {
    "a": "http://www.w3.org/2005/Atom",
    "cbc": "urn:dgpe:names:draft:codice:schema:xsd:CommonBasicComponents-2",
    "cac": "urn:dgpe:names:draft:codice:schema:xsd:CommonAggregateComponents-2",
    "pcbc": "urn:dgpe:names:draft:codice-place-ext:schema:xsd:CommonBasicComponents-2",
    "pcac": "urn:dgpe:names:draft:codice-place-ext:schema:xsd:CommonAggregateComponents-2",
}


def instante(texto):
    """Convierte '2026-11-27T09:00:00.000+01:00' en un instante comparable."""
    momento = datetime.fromisoformat(texto.strip().replace("Z", "+00:00"))
    if momento.tzinfo is None:
        raise ValueError("Instante sin zona horaria: " + texto)
    return momento


def numero(texto):
    """Importe como número, o None si no consta."""
    try:
        return float(texto)
    except (TypeError, ValueError):
        return None


def recorrer_zip(ruta):
    """Recorre el ZIP fichero a fichero, en memoria y sin extraer nada al disco.

    Devuelve tuplas ("entrada", elemento, orden) y ("borrada", elemento, orden).
    `orden` (fecha del fichero y posición) solo sirve para desempatar.
    """
    with zipfile.ZipFile(ruta) as paquete:
        for nombre in sorted(paquete.namelist()):
            if not nombre.endswith(".atom"):
                continue
            with paquete.open(nombre) as fichero:
                # Datos no fiables: ni entidades, ni DTD, ni acceso a la red.
                lector = etree.iterparse(
                    fichero, events=("end",),
                    tag=[ATOM + "entry", BORRADA, ATOM + "updated"],
                    resolve_entities=False, load_dtd=False, no_network=True)
                fecha_fichero = None
                for posicion, (_, elemento) in enumerate(lector):
                    if elemento.tag == ATOM + "updated":
                        if elemento.getparent().tag == ATOM + "feed":
                            fecha_fichero = instante(elemento.text)
                        continue
                    tipo = "borrada" if elemento.tag == BORRADA else "entrada"
                    yield tipo, elemento, (fecha_fichero, -posicion)
                    elemento.clear()                       # libera memoria
                    while elemento.getprevious() is not None:
                        del elemento.getparent()[0]


def texto(nodo, ruta):
    return (nodo.findtext(ruta, namespaces=NS) or "").strip() or None


def textos(nodo, ruta):
    """Textos no vacíos y sin repetir, en el orden en que aparecen."""
    valores = [(n.text or "").strip() for n in nodo.findall(ruta, NS)]
    return list(dict.fromkeys(v for v in valores if v))


def anuncios(entrada, tipo="DOC_CN"):
    """Lista ordenada de (fecha, medio) de los anuncios del tipo pedido."""
    vistos = set()
    for aviso in entrada.iterfind(".//pcac:ValidNoticeInfo", NS):
        if texto(aviso, "pcbc:NoticeTypeCode") != tipo:
            continue
        for estado in aviso.iterfind("pcac:AdditionalPublicationStatus", NS):
            medio = texto(estado, "pcbc:PublicationMediaName") or "medio no indicado"
            for fecha in textos(estado, "pcac:AdditionalPublicationDocumentReference/cbc:IssueDate"):
                vistos.add((fecha[:10], medio))
    return sorted(vistos)


def tiene_aviso(entrada, tipo):
    """True si la entrada tiene un aviso de ese tipo, aunque no lleve fecha."""
    return any(texto(a, "pcbc:NoticeTypeCode") == tipo
               for a in entrada.iterfind(".//pcac:ValidNoticeInfo", NS))


def id_catalan(enlace):
    """UUID de la publicación catalana: es el `id_intern` de la API."""
    m = re.search(r"contractaciopublica\.cat/.*?/detall-publicacio/([0-9a-f-]{36})", enlace or "")
    return m.group(1) if m else None


def documentos(carpeta, etiqueta):
    return [{"nombre": texto(d, "cbc:ID"), "url": texto(d, ".//cbc:URI")}
            for d in carpeta.findall("cac:" + etiqueta, NS)]


def extraer_version(entrada, feed, orden):
    """Extrae los campos de una versión (una entrada Atom) de una licitación."""
    carpeta = entrada.find("pcac:ContractFolderStatus", NS)
    # Hijo directo de la carpeta: es el expediente completo, no un lote.
    proyecto = carpeta.find("cac:ProcurementProject", NS)
    lotes = carpeta.findall("cac:ProcurementProjectLot", NS)
    plazo = carpeta.find("cac:TenderingProcess/cac:TenderSubmissionDeadlinePeriod", NS)
    cpv = ".//cac:RequiredCommodityClassification/cbc:ItemClassificationCode"
    enlace = entrada.find("a:link", NS)
    enlace = enlace.get("href") if enlace is not None else None
    cierre = None
    if plazo is not None and texto(plazo, "cbc:EndDate"):
        cierre = " ".join(filter(None, [texto(plazo, "cbc:EndDate"), texto(plazo, "cbc:EndTime")]))
    partido = "pcac:LocatedContractingParty/cac:Party/"
    plataforma = texto(carpeta, partido + "cac:AgentParty/cac:PartyName/cbc:Name")
    return {
        "feed": feed,
        "atom_id": texto(entrada, "a:id"),
        "updated": texto(entrada, "a:updated"),
        "orden": orden,
        "expediente": texto(carpeta, "cbc:ContractFolderID"),
        "estado": texto(carpeta, "pcbc:ContractFolderStatusCode"),
        "organo": texto(carpeta, partido + "cac:PartyName/cbc:Name"),
        "plataforma": plataforma or ("PLACSP" if feed == "643" else "agregada sin identificar"),
        "enlace": enlace,
        "id_catalan": id_catalan(enlace),
        "titulo": texto(entrada, "a:title"),
        "objeto": " / ".join(textos(proyecto, "cbc:Name") + textos(proyecto, "cbc:Description")),
        "lotes": [" - ".join(filter(None, [texto(l, "cbc:ID"), texto(l, "cac:ProcurementProject/cbc:Name"),
                                     texto(l, "cac:ProcurementProject/cbc:Description")]))
                  for l in lotes],
        "cpv": list(dict.fromkeys(textos(proyecto, cpv) + [c for l in lotes for c in textos(l, cpv)])),
        "pbl_sin_iva": numero(texto(proyecto, "cac:BudgetAmount/cbc:TaxExclusiveAmount")),
        "pbl_con_iva": numero(texto(proyecto, "cac:BudgetAmount/cbc:TotalAmount")),
        "valor_estimado": numero(texto(proyecto, "cac:BudgetAmount/cbc:EstimatedOverallContractAmount")),
        "cierre": cierre,
        "cierre_nota": texto(plazo, "cbc:Description") if plazo is not None else None,
        "doc_cn": anuncios(entrada),
        "pcap": documentos(carpeta, "LegalDocumentReference"),
        "ppt": documentos(carpeta, "TechnicalDocumentReference"),
        "otros_documentos": documentos(carpeta, "AdditionalDocumentReference"),
    }


def leer_placsp(zips, fecha, ids_catalanes):
    """Versiones de las licitaciones que interesan, y borrados de todo el ZIP.

    Primera pasada: qué identificadores tienen un DOC_CN de la fecha en ALGUNA
    versión, o están en la API catalana. Segunda: todas sus versiones completas,
    también las posteriores a la fecha.

    También interesan las que NUNCA tienen DOC_CN pero publican los pliegos (DOC_CD)
    en la fecha: sin esta regla se perderían.
    """
    versiones, borrados, conteo = {}, {}, {}
    for feed, ruta in zips.items():
        interesan, todos, con_fecha, entradas = set(), set(), set(), 0
        con_anuncio, con_pliegos = set(), set()
        for tipo, elemento, _ in recorrer_zip(ruta):
            if tipo == "borrada":
                motivo = elemento.find("{http://purl.org/atompub/tombstones/1.0}comment")
                baja = (elemento.get("when"), motivo.get("type") if motivo is not None else None)
                borrados.setdefault(elemento.get("ref"), set()).add(baja)
                continue
            entradas += 1
            atom_id = texto(elemento, "a:id")
            todos.add(atom_id)
            if any(f == fecha for f, _ in anuncios(elemento)):
                con_fecha.add(atom_id)
            if tiene_aviso(elemento, "DOC_CN"):
                con_anuncio.add(atom_id)
            if any(f == fecha for f, _ in anuncios(elemento, "DOC_CD")):
                con_pliegos.add(atom_id)
            enlace = elemento.find("a:link", NS)
            if enlace is not None and id_catalan(enlace.get("href")) in ids_catalanes:
                interesan.add(atom_id)
        por_api = interesan - con_fecha
        solo_pliegos = con_pliegos - con_anuncio
        interesan |= con_fecha | solo_pliegos
        for tipo, elemento, orden in recorrer_zip(ruta):
            if tipo == "entrada" and texto(elemento, "a:id") in interesan:
                version = extraer_version(elemento, feed, orden)
                versiones.setdefault(version["atom_id"], []).append(version)
        conteo[feed] = {"entradas": entradas, "ids": len(todos),
                        "ids_con_doc_cn_en_fecha": len(con_fecha),
                        "ids_solo_por_api_catalana": len(por_api),
                        "ids_sin_doc_cn_con_pliegos_en_fecha": len(solo_pliegos)}
    for lista in versiones.values():       # de la más antigua a la más reciente
        lista.sort(key=lambda v: (instante(v["updated"]), v["orden"]))
    return versiones, borrados, conteo


def leer_catalunya(ruta):
    """Agrupa las filas de la API (una por lote) por publicación.

    Se usa el UUID del enlace y no `id_intern`, que en los lotes lleva un sufijo.
    """
    filas = json.loads(ruta.read_text(encoding="utf-8"))
    grupos = {}
    for fila in filas:
        grupos.setdefault(id_catalan(fila["enllac_publicacio"]["url"]), []).append(fila)
    if None in grupos:
        raise ValueError("Hay filas catalanas cuyo enlace no contiene el UUID")
    return filas, grupos


def unico(filas, campo):
    """Valor común a todas las filas (lotes) del expediente; None si falta o difiere."""
    valores = {f.get(campo) for f in filas}
    return valores.pop() if len(valores) == 1 else None


def extraer_catalana(uuid, filas):
    """Convierte las filas de un expediente catalán al mismo formato que PLACSP."""
    primera = filas[0]
    cpv = [c.split("-")[0].strip() for f in filas for c in (f.get("codi_cpv") or "").split("||")]
    return {
        "feed": "api_catalunya",
        "expediente": primera["codi_expedient"].strip(),
        "estado": " / ".join(sorted({f["fase_publicacio"] for f in filas})),
        "organo": primera["nom_organ"].strip(),
        "plataforma": "Generalitat de Catalunya",
        "enlace": primera["enllac_publicacio"]["url"],
        "id_catalan": uuid,
        "titulo": primera["denominacio"].strip(),
        "objeto": " / ".join(sorted({f["objecte_contracte"].strip() for f in filas})),
        "lotes": sorted({" - ".join(filter(None, [f.get("numero_lot"), f.get("descripcio_lot")]))
                         for f in filas if f.get("numero_lot")}),
        "cpv": list(dict.fromkeys(c for c in cpv if c)),
        # "_1" es el importe del EXPEDIENTE; sin el sufijo sería el del lote.
        "pbl_sin_iva": numero(unico(filas, "pressupost_licitacio_sense_1")),
        "pbl_con_iva": numero(unico(filas, "pressupost_licitacio_amb_1")),
        "valor_estimado": numero(unico(filas, "valor_estimat_expedient")),
        "cierre": (unico(filas, "termini_presentacio_ofertes") or "").replace("T", " ")[:19] or None,
        "cierre_nota": None,
        "publicacion": sorted({f["data_publicacio_anunci"] for f in filas}),
        "pcap": [], "ppt": [], "otros_documentos": [],
    }
