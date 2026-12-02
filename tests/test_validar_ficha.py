"""Tests del validador. Los datos son ficticios: no corresponden a ninguna licitación."""
import copy
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
spec = importlib.util.spec_from_file_location("validar_ficha", SCRIPTS / "validar_ficha.py")
modulo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(modulo)


def dato(v, pagina=1):
    return {"valor": v, "cita": {"doc": "PCAP", "pagina": pagina}}


FICHA = {
    "expediente": "TEST-001/2026",
    "organo_contratacion": "Órgano de prueba",
    "titulo": "Desarrollo web de prueba",
    "enlace": "https://example.org/licitacion/1",
    "fecha_publicacion": "2026-11-24",
    "cpv": ["72000000"],
    "que_piden": dato("Desarrollo de una web."),
    "cuanto_pagan": {
        "importe_sin_iva": dato(10000.0),
        "importe_con_iva": dato(12100.0),
        "duracion": dato("12 meses"),
        "prorrogas": dato("No"),
        "forma_pago": dato("Mensual"),
    },
    "baremo": {
        "criterios": [
            {"criterio": "Precio", "puntos": 60, "como_se_calcula": "Fórmula",
             "cita": {"doc": "PCAP", "pagina": 5}},
            {"criterio": "Memoria", "puntos": 40, "como_se_calcula": "Juicio de valor",
             "cita": [{"doc": "PCAP", "pagina": 5}, {"doc": "CUADRO", "pagina": 6}]},
        ],
        "total_puntos": dato(100),
        "formula_precio": dato("P = 60 * min / oferta"),
        "anormalidad": dato("Según el PCAP"),
        "cita": {"doc": "PCAP", "pagina": 5},
    },
    "cierre": {
        "fecha_hora": dato("2026-12-09T14:00"),
        "lugar_presentacion": dato("Plataforma electrónica"),
    },
    "citas_basicas": {c: {"doc": "ANUNCIO", "pagina": 1} for c in
                      ("organo_contratacion", "titulo", "enlace", "fecha_publicacion")},
    "documentacion": {"completa": True, "faltan": []},
    "dudas_extractor": [],
    "notas": [],
}


def con_cambio(ruta, nuevo):
    """Copia la ficha válida y cambia un solo dato."""
    ficha = copy.deepcopy(FICHA)
    *padres, ultima = ruta.split(".")
    nodo = ficha
    for clave in padres:
        nodo = nodo[clave]
    nodo[ultima] = nuevo
    return ficha


def campos_con_error(ficha):
    return {e["campo"] for e in modulo.validar(ficha)}


def test_ficha_valida():
    assert modulo.validar(FICHA) == []


@pytest.mark.parametrize("ruta, nuevo, campo", [
    ("expediente", "", "expediente"),
    ("enlace", "no-es-una-url", "enlace"),
    ("enlace", 123, "enlace"),
    ("fecha_publicacion", "2026-11-23", "fecha_publicacion"),
    ("cuanto_pagan.importe_con_iva.valor", 9000, "cuanto_pagan.importe_con_iva"),
    ("cuanto_pagan.importe_con_iva.valor", 11500, "cuanto_pagan.importe_con_iva"),
    ("cuanto_pagan.importe_sin_iva.valor", 70000, "cuanto_pagan.importe_sin_iva"),
    ("cuanto_pagan.importe_sin_iva.valor", "10.000 €", "cuanto_pagan.importe_sin_iva"),
    ("cuanto_pagan.importe_sin_iva.valor", float("nan"), "cuanto_pagan.importe_sin_iva"),
    ("baremo.total_puntos.valor", 90, "baremo.criterios"),
    ("baremo.criterios", [], "baremo.criterios"),
    ("baremo.cita", {}, "baremo.cita"),
    ("cierre.fecha_hora.valor", "2026-12-09", "cierre.fecha_hora"),
    ("cierre.fecha_hora.valor", "2026-12-09T22:59Z", "cierre.fecha_hora"),
    ("cierre.fecha_hora.valor", "2026-12-09T25:00", "cierre.fecha_hora"),
    ("cierre.fecha_hora.valor", "2026-11-20T14:00", "cierre.fecha_hora"),
    ("cuanto_pagan.duracion.cita", {}, "cuanto_pagan.duracion"),
    ("que_piden.cita", {"doc": "PPT", "pagina": 0}, "que_piden"),
    ("cuanto_pagan", None, "cuanto_pagan.importe_sin_iva"),
])
def test_detecta_el_fallo(ruta, nuevo, campo):
    assert campo in campos_con_error(con_cambio(ruta, nuevo))


def test_justo_por_debajo_del_limite():
    ficha = con_cambio("cuanto_pagan.importe_sin_iva.valor", 69999.99)
    ficha["cuanto_pagan"]["importe_con_iva"]["valor"] = 84699.99
    assert modulo.validar(ficha) == []


def duda(campo):
    return [{"campo": campo, "motivo": "No consta en el pliego"}]


@pytest.mark.parametrize("ruta, nuevo, campo", [
    ("cuanto_pagan.prorrogas", {"valor": None, "cita": {}}, "cuanto_pagan.prorrogas"),
    ("baremo.total_puntos", {"valor": None, "cita": {}}, "baremo.total_puntos"),
    ("citas_basicas.enlace", None, "enlace"),
    ("cierre.fecha_hora.cita", {"doc": "ANUNCIO_JSON", "campo": "/a/b"}, "cierre.fecha_hora"),
])
def test_lo_que_no_esta_en_un_pdf_necesita_una_duda(ruta, nuevo, campo):
    ficha = con_cambio(ruta, nuevo)
    assert campos_con_error(ficha) == {campo}
    ficha["dudas_extractor"] = duda(campo)
    assert modulo.validar(ficha) == []


def test_cierre_con_pdf_y_registro_necesita_duda_si_no_hay_anuncio():
    cita = [{"doc": "PCAP", "pagina": 1}, {"doc": "ANUNCIO_JSON", "campo": "/plazo"}]
    ficha = con_cambio("cierre.fecha_hora.cita", cita)
    assert campos_con_error(ficha) == {"cierre.fecha_hora"}
    ficha["dudas_extractor"] = duda("cierre.fecha_hora")
    assert modulo.validar(ficha) == []
    con_anuncio = con_cambio("cierre.fecha_hora.cita", cita + [{"doc": "ANUNCIO", "pagina": 2}])
    assert modulo.validar(con_anuncio) == []


@pytest.mark.parametrize("cita, valida", [
    ([{"doc": "PCAP", "pagina": 1}, {"doc": "PPT", "pagina": 2}], True),
    ([{"doc": "PCAP", "pagina": 1}, {"doc": "ANUNCIO_ATOM", "campo": "EndDate"}], True),
    ([], False),
    ([{"doc": "PCAP", "pagina": 1}, {"doc": "PPT"}], False),
    ({"doc": "OTRO", "pagina": 1}, False),
    ({"doc": "ANUNCIO_JSON", "pagina": 1}, False),
])
def test_citas(cita, valida):
    assert (modulo.validar(con_cambio("que_piden.cita", cita)) == []) is valida


def test_criterio_sin_cita_y_documentacion_incoherente():
    ficha = copy.deepcopy(FICHA)
    del ficha["baremo"]["criterios"][0]["cita"]
    ficha["documentacion"] = {"completa": True, "faltan": ["CUADRO"]}
    assert campos_con_error(ficha) == {"baremo.criterios[0]", "documentacion"}


def test_ficha_que_no_es_un_objeto():
    assert campos_con_error([]) == {"ficha"}


def ejecutar(script, *args):
    return subprocess.run([sys.executable, "-I", str(SCRIPTS / script), *map(str, args)],
                          capture_output=True, text=True)


def test_linea_de_comandos(tmp_path):
    ruta = tmp_path / "ficha.json"
    ruta.write_text(json.dumps(FICHA), encoding="utf-8")
    r = ejecutar("validar_ficha.py", ruta)
    assert r.returncode == 0 and json.loads(r.stdout) == []

    ruta.write_text(json.dumps(con_cambio("expediente", "")), encoding="utf-8")
    r = ejecutar("validar_ficha.py", ruta)
    assert r.returncode == 1 and json.loads(r.stdout)[0]["campo"] == "expediente"

    ruta.write_text("esto no es JSON", encoding="utf-8")
    assert ejecutar("validar_ficha.py", ruta).returncode == 2


def test_copia_sin_notas_y_original_intacto(tmp_path):
    origen, copia = tmp_path / "ficha.json", tmp_path / "entrada" / "ficha.json"
    ficha = {**FICHA, "notas": ["nota interna"], "dudas_extractor": duda("titulo")}
    origen.write_text(json.dumps(ficha), encoding="utf-8")
    antes = origen.read_bytes()
    assert ejecutar("preparar_verificacion.py", origen, copia).returncode == 0
    limpia = json.loads(copia.read_text(encoding="utf-8"))
    assert not {"notas", "dudas_extractor", "documentacion"} & set(limpia)
    assert modulo.validar(limpia) == []
    assert ejecutar("preparar_verificacion.py", origen, origen).returncode == 2
    assert origen.read_bytes() == antes
