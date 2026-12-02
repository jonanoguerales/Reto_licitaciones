"""Fase 1: listado de licitaciones de software, web o IA de un día, por menos de 70.000 €.

Uso:  python -I scripts/recolectar.py
Antes: python -I scripts/descargar_catalunya.py 2026-11-24

Pasos: 1) leer las fuentes  2) unir duplicados  3) clasificar la fecha
       4) materia (filtro automático + revisión manual)  5) importe
       6) fecha oficial de Euskadi  7) comprobar y guardar

El criterio es el enunciado del reto: "relacionadas con desarrollo web, software e
inteligencia artificial". Incluye licencias, SaaS y mantenimiento de software.

La revisión manual está en data/revision_materia.json. Si falta alguna decisión, el
programa escribe data/preseleccion.json y se detiene: nunca decide por su cuenta.
"""
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

import openpyxl

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))      # necesario porque "python -I" no la añade
from leer_fuentes import (extraer_catalana, instante, leer_catalunya,  # noqa: E402
                          leer_placsp)

FECHA = "2026-11-24"
LIMITE = 70_000           # PBL sin IVA del expediente completo: tiene que ser MENOR
CERCA_POR_DEBAJO = 60_000
CERCA_POR_ENCIMA = 75_000
DATOS = RAIZ / "data"
ZIPS = {
    "643": DATOS / "raw/placsp/licitacionesPerfilesContratanteCompleto3_202611.zip",
    "1044": DATOS / "raw/placsp/PlataformasAgregadasSinMenores_202611.zip",
}
CATALUNYA = DATOS / f"raw/catalunya/anuncis_{FECHA}.json"
EUSKADI = DATOS / "raw/euskadi/contratos_2026.xlsx"      # datos abiertos, CC BY 4.0
SEGUNDA_VUELTA = DATOS / "segunda_vuelta/decisiones_unidas.json"
IVA = 1.21                # solo para avisar si la fuente no da el importe con IVA

# Palabras clave (castellano, catalán, euskera y gallego), sobre texto en minúsculas
# y sin tildes. \b = límite de palabra. En euskera se admite la declinación (\w*).
PALABRAS = {
    "web": r"\b(webs?|webgune\w*|weborri\w*)\b",
    "software": r"\b(software\w*|programari|soporte loxico)\b",
    "aplicación": r"\b(aplicacion(es|s)?|aplicacions?|aplicacio|aplikazio\w*|apps?)\b",
    "inteligencia artificial": r"\b(inteligencia artificial|intel[^a-z0-9]?l?igencia artificial"
                               r"|intelixencia artificial|adimen artifizial\w*)\b",
    "desarrollo": r"\b(desarrollos?|desenvolupaments?|desenvolvementos?|garapen\w*|garatze\w*)\b",
    "plataforma digital": r"\bplataform(a|as|es) d(igital|ixital|ixitai|igitai)\w*\b",
}
# Las siglas solo en mayúsculas y sobre el texto original (IA; AA en euskera).
SIGLAS_IA = re.compile(r"\b(IA|AA)\b(?!\.? ?PP)")


# ---------- Utilidades ----------

def sin_tildes(cadena):
    cadena = (cadena or "").replace("ŀ", "l·").replace("Ŀ", "L·")
    descompuesta = unicodedata.normalize("NFD", cadena)
    return "".join(c for c in descompuesta if not unicodedata.combining(c)).lower()


def normalizar(cadena):
    """Solo letras y números, para comparar expedientes y órganos."""
    return re.sub(r"[^a-z0-9]", "", sin_tildes(cadena))


def clave(registro):
    return normalizar(registro["expediente"]), normalizar(registro["organo"])


def euros(valor):
    return "no consta" if valor is None else f"{valor:,.2f} EUR"


# ---------- 2. Unir duplicados ----------

def unir_fuentes(versiones, catalanas):
    """Una licitación = {"id", "versiones" (PLACSP, por antigüedad), "api", "union", "avisos"}.

    Cataluña se une por el UUID de la publicación. El resto, por expediente + órgano, y
    solo entre fuentes distintas y sin ambigüedad: lo dudoso se avisa, no se une.
    """
    licitaciones, por_uuid, por_clave = [], {}, {}
    for atom_id, lista in sorted(versiones.items()):
        ultima = lista[-1]
        lic = {"id": ultima["feed"] + ":" + atom_id.rsplit("/", 1)[-1],
               "versiones": lista, "api": None, "union": [], "avisos": []}
        iguales = por_clave.setdefault(clave(ultima), [])
        if len(iguales) == 1 and all(v["feed"] != ultima["feed"] for v in iguales[0]["versiones"]):
            existente = iguales[0]
            existente["versiones"] = sorted(existente["versiones"] + lista,
                                            key=lambda v: (instante(v["updated"]), v["orden"]))
            existente["union"].append("643 + 1044 por expediente y órgano")
            lic = existente
        else:
            for otra in iguales:
                otra["avisos"].append("Posible duplicado no unido: " + lic["id"])
                lic["avisos"].append("Posible duplicado no unido: " + otra["id"])
            iguales.append(lic)
            licitaciones.append(lic)
        if ultima["id_catalan"]:
            por_uuid[ultima["id_catalan"]] = lic

    for uuid, filas in sorted(catalanas.items()):
        registro = extraer_catalana(uuid, filas)
        iguales = por_clave.setdefault(clave(registro), [])
        if uuid in por_uuid:
            lic, metodo = por_uuid[uuid], "UUID de la publicación"
        elif len(iguales) == 1 and iguales[0]["api"] is None:
            lic, metodo = iguales[0], "expediente y órgano"
        else:
            lic, metodo = {"id": "cat:" + uuid, "versiones": [], "union": [], "avisos": []}, None
            for otra in iguales:
                otra["avisos"].append("Posible duplicado no unido: " + lic["id"])
                lic["avisos"].append("Posible duplicado no unido: " + otra["id"])
            iguales.append(lic)
            licitaciones.append(lic)
        lic["api"] = registro
        if metodo:
            lic["union"].append("PLACSP + API catalana por " + metodo)
    return licitaciones


def completar(lic):
    """Elige los datos vigentes: última versión de cada fuente; manda la de PLACSP."""
    ultimas = {}
    for version in lic["versiones"]:           # van por antigüedad: queda la última
        ultimas[version["feed"]] = version
    fuentes = sorted(ultimas.values(), key=lambda v: (instante(v["updated"]), v["orden"]),
                     reverse=True)
    if lic["api"]:
        fuentes.append(lic["api"])
    lic["fuentes"], lic["base"] = fuentes, fuentes[0]
    lic["cpv"] = list(dict.fromkeys(c for f in fuentes for c in f["cpv"]))
    lic["cpv_antiguos"] = sorted({c for v in lic["versiones"] for c in v["cpv"]} - set(lic["cpv"]))
    lic["doc_cn"] = sorted({par for v in lic["versiones"] for par in v["doc_cn"]})


# ---------- 3. Fecha ----------

def clasificar_fecha(lic, borrados):
    """Grupo A (limpia), B (DOC_CN anterior) o C (incoherencia). C pesa más que B."""
    avisos = lic["avisos"]
    fechas = [f for f, _ in lic["doc_cn"]]
    grupo = "A"
    anteriores = [f"{f} ({m})" for f, m in lic["doc_cn"] if f < FECHA]
    posteriores = [f"{f} ({m})" for f, m in lic["doc_cn"] if f > FECHA]
    if anteriores:
        grupo = "B"
        avisos.append("DOC_CN anterior: " + ", ".join(anteriores)
                      + ". Posible rectificación o republicación")
    if posteriores:
        avisos.append("DOC_CN posterior (posible rectificación): " + ", ".join(posteriores))

    # Cualquiera de estas incoherencias la pasa al grupo C.
    conflictos = []
    if not fechas and not lic["api"]:
        conflictos.append(f"No tiene anuncio DOC_CN: solo pliegos (DOC_CD) del {FECHA}. "
                          "Comprobar si fue una convocatoria pública")
    if lic["api"] and lic["versiones"] and FECHA not in fechas:
        conflictos.append(f"La API catalana da {FECHA} y el feed 1044 no tiene DOC_CN de ese día "
                          f"({', '.join(fechas) or 'ninguno'})")
    if not lic["api"] and lic["base"]["plataforma"] == "Generalitat de Catalunya":
        conflictos.append(f"El feed 1044 da {FECHA}, pero la API catalana no la devuelve ese día")
    for fuente in lic["fuentes"]:
        cierre = fuente["cierre"]
        if cierre and cierre[:10] <= FECHA:
            cuando = "el mismo día de" if cierre[:10] == FECHA else "anterior a"
            conflictos.append(f"Cierre {cuando} la publicación del {FECHA}: {cierre} "
                              f"({fuente['feed']})")
    if lic["api"] and "Anunci de licitació" not in lic["api"]["estado"]:
        conflictos.append("En la API ya está en otra fase: " + lic["api"]["estado"])
    if any(v["updated"][:10] < FECHA and v["estado"] != "PRE" and not v["doc_cn"]
           for v in lic["versiones"]):
        conflictos.append(f"Había versiones sin DOC_CN antes del {FECHA} y no eran anuncio previo")
    for atom_id in sorted({v["atom_id"] for v in lic["versiones"]}):
        ultima = max(instante(v["updated"]) for v in lic["versiones"] if v["atom_id"] == atom_id)
        for cuando, motivo in sorted(borrados.get(atom_id, ()), key=str):
            lugar = "después" if instante(cuando) > ultima else "antes"
            lic["borrados"].append({"cuando": cuando, "motivo": motivo,
                                    "respecto_ultima_version": lugar})
            conflictos.append(f"Entrada borrada ({motivo}) el {cuando}, {lugar} de la última versión")
    if conflictos:
        grupo = "C"
        avisos.extend(conflictos)
    lic["grupo"] = grupo


# ---------- 4. Materia ----------

def senales_materia(lic):
    """Motivos de la preselección automática (lista vacía = no se preselecciona)."""
    original = " | ".join(t for f in lic["fuentes"] for t in [f["titulo"], f["objeto"], *f["lotes"]] if t)
    limpio = sin_tildes(original)
    senales = []
    cpv72 = [c for c in lic["cpv"] if c.startswith("72")]
    if cpv72:
        senales.append("CPV 72: " + ", ".join(cpv72))
    for nombre, patron in PALABRAS.items():
        hallada = re.search(patron, limpio)
        if hallada:
            senales.append(f"Palabra clave {nombre}: «{hallada.group(0)}»")
    hallada = SIGLAS_IA.search(original)
    if hallada:
        senales.append(f"Sigla de IA: «{hallada.group(0)}»")
    antiguos72 = [c for c in lic["cpv_antiguos"] if c.startswith("72")]
    if antiguos72:
        senales.append("CPV 72 solo en una versión antigua: " + ", ".join(antiguos72))
    cpv48 = [c for c in lic["cpv"] if c.startswith("48")]
    if cpv48 and not senales:
        senales.append("Solo CPV 48, sin 72 ni palabra clave: " + ", ".join(cpv48))
    return senales


def cargar_revision(preseleccion):
    """Lee la revisión manual y se detiene si falta una decisión o ha cambiado el título."""
    resumen = [{"id": l["id"], "expediente": l["base"]["expediente"], "organo": l["base"]["organo"],
                "titulo": l["base"]["titulo"], "objeto": [f["objeto"] for f in l["fuentes"]],
                "lotes": [x for f in l["fuentes"] for x in f["lotes"]],
                "cpv": l["cpv"], "senales": l["senales"]} for l in preseleccion]
    guardar_json(DATOS / "preseleccion.json", resumen)
    ruta = DATOS / "revision_materia.json"
    revision = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}
    pendientes = [l["id"] for l in preseleccion
                  if revision.get(l["id"], {}).get("relevancia") not in ("clara", "dudosa", "no")
                  or not revision[l["id"]].get("motivo")
                  or revision[l["id"]].get("titulo") != l["base"]["titulo"]]
    if pendientes:
        sys.exit(f"Faltan {len(pendientes)} decisiones en {ruta.name} "
                 f"(ver data/preseleccion.json): {', '.join(pendientes)}")
    return revision


# ---------- 5. Importe ----------

def analizar_importe(lic):
    """Fija el PBL del expediente y añade los avisos. No descarta nada."""
    avisos = lic["avisos"]
    # 0 no es un presupuesto real: se trata igual que si faltara.
    conocidos = [(f["feed"], f["pbl_sin_iva"]) for f in lic["fuentes"] if (f["pbl_sin_iva"] or 0) > 0]
    lic["pbl"] = conocidos[0][1] if conocidos else None
    lic["conflicto_importe"] = False
    if not conocidos:
        avisos.append("PBL sin IVA ausente o 0: revisar en el pliego")
    elif conocidos[0][0] != lic["base"]["feed"]:
        avisos.append(f"PBL tomado de {conocidos[0][0]}: falta en {lic['base']['feed']}")
    valores = [v for _, v in conocidos]
    if valores and max(valores) - min(valores) > 0.02:
        avisos.append("PBL distinto según la fuente: "
                      + "; ".join(f"{f} = {euros(v)}" for f, v in conocidos))
        if min(valores) < LIMITE <= max(valores):
            lic["conflicto_importe"] = True
            avisos.append("La diferencia cruza los 70.000 EUR: no se descarta, revisar")
    for campo, nombre in (("pbl_sin_iva", "PBL"), ("valor_estimado", "valor estimado")):
        historia = []
        for v in lic["versiones"]:
            if not historia or historia[-1] != v[campo]:
                historia.append(v[campo])
        if len(historia) > 1:
            avisos.append(f"Cambia el {nombre} entre versiones: "
                          + " -> ".join(euros(h) for h in historia))
    if lic["cpv_antiguos"]:
        avisos.append("CPV que ya no aparecen en la última versión: " + ", ".join(lic["cpv_antiguos"]))

    lic["valor_estimado"] = next((f["valor_estimado"] for f in lic["fuentes"]
                                  if (f["valor_estimado"] or 0) > 0), None)
    lic["pbl_con_iva"] = next((f["pbl_con_iva"] for f in lic["fuentes"]
                               if (f["pbl_con_iva"] or 0) > 0), None)
    # El valor estimado nunca puede ser menor que el presupuesto sin IVA.
    if lic["pbl"] and lic["valor_estimado"] and lic["pbl"] > lic["valor_estimado"] + 0.02:
        avisos.append(f"Incoherencia: el PBL sin IVA ({euros(lic['pbl'])}) supera el valor estimado "
                      f"({euros(lic['valor_estimado'])}); podría incluir IVA. Comprobar en el pliego")
    motivos = []
    if lic["pbl"] and CERCA_POR_DEBAJO <= lic["pbl"] < LIMITE:
        motivos.append(f"PBL cercano al límite ({euros(lic['pbl'])})")
    if lic["valor_estimado"] and lic["valor_estimado"] >= LIMITE:
        motivos.append(f"valor estimado >= 70.000 ({euros(lic['valor_estimado'])})")
    # El enunciado no dice si los 70.000 EUR llevan IVA: se avisa, pero no se descarta.
    if lic["pbl"] and lic["pbl"] < LIMITE:
        con_iva = lic["pbl_con_iva"] or round(lic["pbl"] * IVA, 2)
        if con_iva >= LIMITE:
            origen = "según la fuente" if lic["pbl_con_iva"] else "estimado con un 21 %"
            motivos.append(f"con IVA llega a 70.000 ({euros(con_iva)}, {origen})")
    lic["caso_limite"] = "; ".join(motivos) or None


# ---------- 6. Fecha oficial de Euskadi ----------

def coincide_euskadi(fila, base):
    """Mismo expediente y, además, el mismo inicio del título o la misma entidad."""
    titulo, entidad = normalizar(fila["titulo"])[:25], normalizar(fila["entidad"])[:12]
    return (normalizar(fila["expediente"]) == normalizar(base["expediente"])
            and ((titulo and titulo == normalizar(base["titulo"])[:25])
                 or (entidad and entidad in normalizar(base["organo"]))))


def leer_euskadi(ruta, expedientes):
    """Filas oficiales, sin contratos menores, de los expedientes indicados."""
    hoja = openpyxl.load_workbook(ruta, read_only=True).worksheets[0]
    hoja.reset_dimensions()               # el fichero declara mal su tamaño
    filas = hoja.iter_rows(values_only=True)
    cabecera = next(filas)
    # Se buscan por el principio: las tildes de la cabecera pueden venir mal codificadas.
    columnas = {nombre: next(i for i, c in enumerate(cabecera) if c and c.startswith(inicio))
                for nombre, inicio in (("titulo", "Titulo del Contrato"), ("expediente", "Expediente"),
                                       ("entidad", "Entidad que impulsa"),
                                       ("fecha", "Fecha de publicac"), ("menor", "Contrato menor"))}
    buscados, encontradas = {normalizar(e) for e in expedientes}, []
    for fila in filas:
        dato = {n: str(fila[i] or "").strip() if i < len(fila) else "" for n, i in columnas.items()}
        if dato["menor"].lower() != "true" and normalizar(dato["expediente"]) in buscados:
            encontradas.append(dato)
    return encontradas


def fechas_euskadi(filas, base):
    """Fechas oficiales (AAAA-MM-DD) de la licitación. Vacío = no se puede comprobar."""
    fechas = set()
    for fila in filas:
        m = re.match(r"(\d\d)/(\d\d)/(\d{4})", fila["fecha"])
        if m and coincide_euskadi(fila, base):
            fechas.add("-".join(reversed(m.groups())))
    return sorted(fechas)


# ---------- 7. Salida ----------

def guardar_json(ruta, contenido):
    ruta.write_text(json.dumps(contenido, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def ficha_candidata(lic, revision):
    base = lic["base"]
    cierres = [{"fuente": f["feed"], "fecha_hora": f["cierre"],
                "zona": "no declarada en la fuente", "nota": f["cierre_nota"]}
               for f in lic["fuentes"] if f["cierre"]] or None
    if cierres and len({c["fecha_hora"][:16] for c in cierres}) > 1:
        lic["avisos"].append("El cierre difiere entre fuentes")
    return {
        "id": lic["id"],
        "expediente": base["expediente"],
        "organo": base["organo"],
        "titulo": base["titulo"],
        "objeto": list(dict.fromkeys(f["objeto"] for f in lic["fuentes"])),
        "lotes": base["lotes"],
        "enlaces": list(dict.fromkeys(f["enlace"] for f in lic["fuentes"] if f["enlace"])),
        "fuentes": [f["feed"] for f in lic["fuentes"]],
        "union_de_fuentes": lic["union"],
        "plataforma": base["plataforma"],
        "cpv": lic["cpv"],
        "pbl_sin_iva": lic["pbl"],
        "pbl_con_iva": lic["pbl_con_iva"],
        "valor_estimado": lic["valor_estimado"],
        "conflicto_importe": lic["conflicto_importe"],
        # Los pliegos pueden revelar un caso límite que no sale en el feed.
        "caso_limite": "; ".join(filter(None, [lic["caso_limite"],
                                               revision.get("caso_limite_pliego")])) or None,
        "estado": {f["feed"]: f["estado"] for f in lic["fuentes"]},
        "historial_versiones": [{"feed": v["feed"], "updated": v["updated"], "estado": v["estado"]}
                                for v in lic["versiones"]],
        "fechas_doc_cn": [{"fecha": f, "medio": m} for f, m in lic["doc_cn"]],
        "fecha_anuncio_api": lic["api"]["publicacion"] if lic["api"] else None,
        "grupo_fecha": lic["grupo"],
        "fechas_oficiales_euskadi": lic.get("fechas_euskadi"),
        "borrados": lic["borrados"],
        "cierre": cierres,
        "pcap": base["pcap"],
        "ppt": base["ppt"],
        "otros_documentos": base["otros_documentos"],
        "relevancia": revision["relevancia"],
        "motivo_relevancia": revision["motivo"],
        "tipo": revision.get("tipo"),
        "motivo_inclusion": lic["senales"],
        "avisos": lic["avisos"],
    }


def main():
    # 1. Leer. Se agrupan todas las versiones, también las posteriores a la fecha.
    filas, catalanas = leer_catalunya(CATALUNYA)
    versiones, borrados, conteo = leer_placsp(ZIPS, FECHA, set(catalanas))

    # 2. Unir duplicados: este es el universo de licitaciones únicas del día.
    universo = unir_fuentes(versiones, catalanas)

    candidatas, descartes, preseleccion, textos_descartes = [], [], [], []

    def descartar(lic, etapa, motivo):
        base = lic["base"]
        campos = (etapa, lic["id"], base["expediente"], base["organo"], base["titulo"], motivo)
        # Texto completo, sin recortar: es el mismo en el que busca el filtro.
        textos_descartes.append({
            "id": lic["id"], "etapa": etapa, "expediente": base["expediente"],
            "organo": base["organo"], "cpv": lic["cpv"], "pbl_sin_iva": lic["pbl"],
            "textos": [{"titulo": f["titulo"], "objeto": f["objeto"], "lotes": f["lotes"]}
                       for f in lic["fuentes"]],
            "motivo": motivo})
        descartes.append((lic["id"], etapa, " | ".join(" ".join(str(c).split()).replace("|", "/")
                                                       for c in campos)))

    # Lo que detectó la revisión independiente también pasa a la revisión manual.
    segunda = json.loads(SEGUNDA_VUELTA.read_text(encoding="utf-8"))

    # 3 y 4a. Fecha y filtro automático de materia.
    for lic in universo:
        lic["borrados"] = []
        completar(lic)
        clasificar_fecha(lic, borrados)
        analizar_importe(lic)
        lic["senales"] = senales_materia(lic)
        otra = segunda.get(lic["id"], {}).get("relevancia", "no")
        if otra != "no":
            lic["senales"].append("Segunda vuelta: " + otra)
        if lic["senales"]:
            preseleccion.append(lic)
        else:
            descartar(lic, "materia", "sin CPV 72 ni 48 ni palabra clave (CPV "
                      + (", ".join(lic["cpv"]) or "ninguno") + ")")

    # 4b. Revisión manual, y 5. importe.
    revision = cargar_revision(preseleccion)
    cercanos, pasan = [], []
    for lic in preseleccion:
        decision = revision[lic["id"]]
        if decision["relevancia"] == "no":
            descartar(lic, "revision_materia", decision["motivo"])
        elif lic["pbl"] is not None and lic["pbl"] >= LIMITE and not lic["conflicto_importe"]:
            motivo = f"PBL sin IVA del expediente {euros(lic['pbl'])} >= 70.000"
            if lic["pbl"] <= CERCA_POR_ENCIMA:
                motivo += " [DESCARTE CERCANO]"
                cercanos.append(lic["id"])
            descartar(lic, "importe", motivo)
        else:
            pasan.append((lic, decision))

    # 6. Euskadi: si la fuente oficial da otra fecha, se aparta y se conserva la ficha.
    vascas = [lic for lic, _ in pasan if any("contratacion.euskadi.eus" in (f["enlace"] or "")
                                             for f in lic["fuentes"])]
    oficiales = leer_euskadi(EUSKADI, [lic["base"]["expediente"] for lic in vascas])
    apartadas = []
    for lic, decision in pasan:
        if lic in vascas:
            lic["fechas_euskadi"] = fechas_euskadi(oficiales, lic["base"])
            if not lic["fechas_euskadi"]:
                lic["avisos"].append("No está en los datos oficiales de Euskadi: fecha sin contrastar")
            elif FECHA not in lic["fechas_euskadi"]:
                apartadas.append(ficha_candidata(lic, decision))
                descartar(lic, "fecha_oficial", "Fecha de publicación en los datos oficiales de Euskadi: "
                          + ", ".join(lic["fechas_euskadi"]))
                continue
        candidatas.append(ficha_candidata(lic, decision))

    # 7. Comprobaciones: si falla alguna, no se guarda nada.
    candidatas.sort(key=lambda c: (c["grupo_fecha"], c["relevancia"], c["id"]))
    descartes.sort(key=lambda d: (d[1], d[0]))
    ids = [c["id"] for c in candidatas] + [d[0] for d in descartes]
    assert len(universo) == len(candidatas) + len(descartes), "Los totales no cuadran"
    assert len(ids) == len(set(ids)), "Hay identificadores repetidos"
    assert set(ids) == {lic["id"] for lic in universo}, "Falta o sobra alguna licitación"
    assert all(c["pbl_sin_iva"] is None or c["pbl_sin_iva"] < LIMITE or c["conflicto_importe"]
               for c in candidatas), "Hay una candidata que supera el límite"
    assert all(c["tipo"] for c in candidatas), "Falta el tipo de alguna candidata"

    placsp = [c for c in candidatas if c["fuentes"] != ["api_catalunya"]]
    resumen = {
        "fecha_objetivo": FECHA,
        "nota": "Datos estructurados: no sustituyen a los pliegos. Grupo A = primera fecha "
                "DOC_CN conocida en los ZIP de noviembre; puede haber fechas anteriores no incluidas.",
        "lectura": {**conteo, "api_catalunya": {"filas": len(filas), "expedientes": len(catalanas)}},
        "registros_antes_de_unir": len(versiones) + len(catalanas),
        "duplicados_unidos": sum(len(l["union"]) for l in universo),
        "metodos_de_union": dict(Counter(u for l in universo for u in l["union"])),
        "universo_unico": len(universo),
        "universo_por_grupo_fecha": dict(sorted(Counter(l["grupo"] for l in universo).items())),
        "universo_con_entradas_borradas": [{"id": l["id"], "expediente": l["base"]["expediente"],
                                            "borrados": l["borrados"]}
                                           for l in universo if l["borrados"]],
        "preseleccionadas": len(preseleccion),
        "descartes_por_etapa": dict(sorted(Counter(d[1] for d in descartes).items())),
        "descartes": len(descartes),
        "descartes_cercanos": cercanos,
        "candidatas": len(candidatas),
        "apartadas_por_fecha_oficial": len(apartadas),
        "candidatas_por_fuente": dict(sorted(Counter("+".join(c["fuentes"]) for c in candidatas).items())),
        "candidatas_por_grupo_fecha": dict(sorted(Counter(c["grupo_fecha"] for c in candidatas).items())),
        "candidatas_por_relevancia": dict(sorted(Counter(c["relevancia"] for c in candidatas).items())),
        "candidatas_por_grupo_y_relevancia": dict(sorted(Counter(
            c["grupo_fecha"] + "-" + c["relevancia"] for c in candidatas).items())),
        "casos_limite": sum(c["caso_limite"] is not None for c in candidatas),
        "pbl_ausente": sum(c["pbl_sin_iva"] is None for c in candidatas),
        "conflictos_de_importe": sum(c["conflicto_importe"] for c in candidatas),
        "placsp_candidatas": len(placsp),
        "placsp_con_pcap": sum(bool(c["pcap"]) for c in placsp),
        "placsp_con_ppt": sum(bool(c["ppt"]) for c in placsp),
        "placsp_con_pcap_y_ppt": sum(bool(c["pcap"] and c["ppt"]) for c in placsp),
    }
    guardar_json(DATOS / "listado.json", {"resumen": resumen, "candidatas": candidatas,
                                         "apartadas_por_fecha": apartadas})
    guardar_json(DATOS / "descartes_completos.json",
                 sorted(textos_descartes, key=lambda d: (d["etapa"], d["id"])))
    cabecera = "# etapa | id | expediente | organo | titulo | motivo\n"
    (DATOS / "descartes.log").write_text(
        cabecera + "".join(d[2] + "\n" for d in descartes), encoding="utf-8")
    print(json.dumps(resumen, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
