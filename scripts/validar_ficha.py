"""Comprobaciones automáticas de una ficha (no mira el PDF, solo la coherencia).

Uso:    python -I scripts/validar_ficha.py data/fichas/<expediente>.json
Salida: lista JSON de {"campo", "error"}. Código 0 = sin errores, 1 = con errores,
        2 = no se ha podido leer la ficha.
"""
import json
import math
import re
import sys
from datetime import date, datetime
from urllib.parse import urlparse

FECHA_OBJETIVO = "2026-11-24"
IMPORTE_MAXIMO = 70_000      # presupuesto base sin IVA del expediente completo
TIPOS_IVA = (21, 10, 4)      # en %, los tipos habituales
TOLERANCIA = 0.02            # euros, por el redondeo a céntimos

# PDF (se citan por página) y registros oficiales sin páginas (se cita el campo exacto)
DOCUMENTOS = ("PCAP", "PPT", "CUADRO", "ANEXOS", "ANUNCIO", "RECTIFICACION")
REGISTROS = ("ANUNCIO_JSON", "ANUNCIO_ATOM")
CAMPOS_BASICOS = ("organo_contratacion", "titulo", "enlace", "fecha_publicacion")

# Campos con la forma {"valor": ..., "cita": {...}}
CAMPOS_CON_CITA = [
    "que_piden",
    "cuanto_pagan.importe_sin_iva",
    "cuanto_pagan.importe_con_iva",
    "cuanto_pagan.duracion",
    "cuanto_pagan.prorrogas",
    "cuanto_pagan.forma_pago",
    "baremo.formula_precio",
    "baremo.anormalidad",
    "cierre.fecha_hora",
    "cierre.lugar_presentacion",
]


def buscar(ficha, ruta):
    """Devuelve el dato de una ruta como 'cierre.fecha_hora', o None si no existe."""
    for clave in ruta.split("."):
        if not isinstance(ficha, dict):
            return None
        ficha = ficha.get(clave)
    return ficha


def valor(ficha, ruta):
    return buscar(ficha, ruta + ".valor")


def es_numero(x):
    # En Python True cuenta como número y json acepta NaN: se excluyen los dos.
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def es_texto(x):
    return isinstance(x, str) and bool(x.strip())


def una_cita_valida(cita):
    if not isinstance(cita, dict):
        return False
    if cita.get("doc") in REGISTROS:
        return es_texto(cita.get("campo"))
    pagina = cita.get("pagina")
    return cita.get("doc") in DOCUMENTOS and type(pagina) is int and pagina >= 1


def cita_valida(cita):
    """Vale una cita o una lista de citas, si el dato sale de varias páginas."""
    citas = cita if isinstance(cita, list) else [cita]
    return bool(citas) and all(una_cita_valida(c) for c in citas)


def solo_registro(cita):
    citas = cita if isinstance(cita, list) else [cita]
    return cita_valida(cita) and all(c["doc"] in REGISTROS for c in citas)


def validar(ficha):
    if not isinstance(ficha, dict):
        return [{"campo": "ficha", "error": "la ficha no es un objeto JSON"}]

    errores = []

    def error(campo, texto):
        errores.append({"campo": campo, "error": texto})

    # 1. Datos básicos
    for campo in ("organo_contratacion", "titulo"):
        if not es_texto(ficha.get(campo)):
            error(campo, "falta o está vacío")
    expediente = ficha.get("expediente")
    if not es_texto(expediente) or not re.search(r"\d", expediente) or len(expediente) > 100:
        error("expediente", "falta o no tiene un formato válido")
    try:
        url = urlparse(ficha.get("enlace") or "")
        enlace_ok = url.scheme in ("http", "https") and "." in (url.hostname or "")
    except (ValueError, TypeError, AttributeError):
        enlace_ok = False
    if not enlace_ok:
        error("enlace", "falta o no es una URL válida")
    if ficha.get("fecha_publicacion") != FECHA_OBJETIVO:
        error("fecha_publicacion", "no es " + FECHA_OBJETIVO)

    # 2. Todo dato presente lleva cita; todo dato ausente o sin PDF lleva una duda.
    #    La copia del verificador no incluye las dudas: ahí no se pueden exigir.
    completa = "dudas_extractor" in ficha or "notas" in ficha
    dudas = ficha.get("dudas_extractor")
    con_duda = set()
    if completa:
        if not isinstance(dudas, list) or not all(
                isinstance(d, dict) and es_texto(d.get("campo")) and es_texto(d.get("motivo"))
                for d in dudas):
            error("dudas_extractor", "debe ser una lista de {campo, motivo}")
        else:
            con_duda = {d["campo"] for d in dudas}
        documentacion = ficha.get("documentacion")
        if (not isinstance(documentacion, dict)
                or type(documentacion.get("completa")) is not bool
                or not isinstance(documentacion.get("faltan"), list)
                or documentacion["completa"] == bool(documentacion["faltan"])):
            error("documentacion", "debe indicar si está completa y qué falta")

    def revisar_cita(campo, cita):
        if not cita_valida(cita):
            error(campo, "falta una cita válida (documento y página, o campo del registro)")
        elif completa and solo_registro(cita) and campo not in con_duda:
            error(campo, "solo lo respalda un registro sin PDF: debe figurar en dudas_extractor")

    citas_basicas = ficha.get("citas_basicas")
    for campo in CAMPOS_BASICOS:
        if not isinstance(citas_basicas, dict) or campo not in citas_basicas:
            error(campo, "falta en citas_basicas (cita o null)")
        elif citas_basicas[campo] is not None:
            revisar_cita(campo, citas_basicas[campo])
        elif completa and campo not in con_duda:
            error(campo, "no tiene cita y no figura en dudas_extractor")
    for campo in CAMPOS_CON_CITA:
        dato = buscar(ficha, campo)
        if not isinstance(dato, dict) or "valor" not in dato:
            error(campo, "falta el campo o su 'valor'")
        elif dato["valor"] is None:
            if completa and campo not in con_duda:
                error(campo, "es null y no figura en dudas_extractor")
        elif dato["valor"] == "":
            error(campo, "está vacío: usa null y una nota")
        else:
            revisar_cita(campo, dato.get("cita"))

    # En el cierre, el PCAP puede confirmar la hora y el registro, la fecha. Si se usa un
    # registro y no hay anuncio en PDF, la fecha no está confirmada: hace falta una duda.
    cita = buscar(ficha, "cierre.fecha_hora.cita")
    docs = {c.get("doc") for c in (cita if isinstance(cita, list) else [cita]) if isinstance(c, dict)}
    if (completa and docs & set(REGISTROS) and "ANUNCIO" not in docs
            and not solo_registro(cita) and "cierre.fecha_hora" not in con_duda):
        error("cierre.fecha_hora", "usa un registro sin anuncio en PDF: debe figurar en dudas_extractor")

    # 3. Importes
    sin_iva = valor(ficha, "cuanto_pagan.importe_sin_iva")
    con_iva = valor(ficha, "cuanto_pagan.importe_con_iva")
    if not es_numero(sin_iva) or sin_iva <= 0:
        error("cuanto_pagan.importe_sin_iva", "no es un número positivo")
    elif sin_iva >= IMPORTE_MAXIMO:
        error("cuanto_pagan.importe_sin_iva", "no es inferior a 70.000 €")
    if not es_numero(con_iva) or con_iva <= 0:
        error("cuanto_pagan.importe_con_iva", "no es un número positivo")
    elif es_numero(sin_iva) and sin_iva > 0:
        if con_iva <= sin_iva:
            error("cuanto_pagan.importe_con_iva", "no es mayor que el importe sin IVA")
        elif not any(abs(sin_iva * (100 + t) / 100 - con_iva) <= TOLERANCIA for t in TIPOS_IVA):
            error("cuanto_pagan.importe_con_iva", "no cuadra con un IVA del 21, 10 o 4 %")

    # 4. Baremo: los puntos suman el total declarado (100 si no se declara)
    criterios = buscar(ficha, "baremo.criterios")
    if not isinstance(criterios, list) or not criterios:
        error("baremo.criterios", "no hay criterios")
    else:
        if not cita_valida(buscar(ficha, "baremo.cita")):
            error("baremo.cita", "falta la cita con documento y página")
        completos = True
        for i, c in enumerate(criterios):
            if (not isinstance(c, dict) or not es_texto(c.get("criterio"))
                    or not es_texto(c.get("como_se_calcula"))
                    or not es_numero(c.get("puntos")) or c["puntos"] < 0):
                error(f"baremo.criterios[{i}]", "faltan el nombre, los puntos o el cálculo")
                completos = False
            elif not cita_valida(c.get("cita")):
                error(f"baremo.criterios[{i}]", "falta la cita con documento y página")
        total = valor(ficha, "baremo.total_puntos")
        if total is None:
            # Se usa 100 solo para comprobar la suma: no se escribe en la ficha.
            if completa and "baremo.total_puntos" not in con_duda:
                error("baremo.total_puntos", "no consta y no figura en dudas_extractor")
            total = 100
        elif not cita_valida(buscar(ficha, "baremo.total_puntos.cita")):
            error("baremo.total_puntos", "falta la cita con documento y página")
        if not es_numero(total) or total <= 0:
            error("baremo.total_puntos", "no es un número positivo")
        elif completos:
            suma = sum(c["puntos"] for c in criterios)
            if abs(suma - total) > 0.01:
                error("baremo.criterios", f"los puntos suman {suma:g} y deberían sumar {total:g}")

    # 5. Cierre: hora peninsular, sin zona horaria, y posterior a la publicación
    cierre = valor(ficha, "cierre.fecha_hora")
    if not isinstance(cierre, str) or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d(:\d\d)?", cierre):
        error("cierre.fecha_hora", "falta o no tiene el formato AAAA-MM-DDTHH:MM")
    else:
        try:
            if datetime.fromisoformat(cierre).date() <= date.fromisoformat(FECHA_OBJETIVO):
                error("cierre.fecha_hora", "no es posterior a la fecha de publicación")
        except ValueError:
            error("cierre.fecha_hora", "la fecha o la hora no existen")

    return errores


def main():
    if len(sys.argv) != 2:
        print("Uso: python -I scripts/validar_ficha.py <ficha.json>", file=sys.stderr)
        return 2
    try:
        with open(sys.argv[1], encoding="utf-8") as f:
            ficha = json.load(f)
    except (OSError, ValueError) as e:
        print(f"No se puede leer la ficha: {e}", file=sys.stderr)
        return 2
    errores = validar(ficha)
    print(json.dumps(errores, ensure_ascii=False, indent=2))
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
