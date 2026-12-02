"""Tests de la unión de dudas y veredictos, con datos ficticios."""
import copy
import importlib.util
from pathlib import Path

RUTA = Path(__file__).resolve().parents[1] / "scripts" / "combinar_estado.py"
spec = importlib.util.spec_from_file_location("combinar_estado", RUTA)
modulo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(modulo)

FICHA = {"expediente": "TEST-1", "baremo": {"criterios": [{}, {}]}, "dudas_extractor": [],
         "documentacion": {"completa": True, "faltan": []}}


def veredicto():
    cita = {"doc": "PCAP", "pagina": 1}
    campos = {c: {"veredicto": "correcto", "motivo": "Coincide", "cita": cita}
              for c in modulo.campos_esperados(FICHA)}
    return {"expediente": "TEST-1", "campos": campos, "contradicciones": [], "global": "ok"}


def test_todo_correcto():
    v = veredicto()
    assert modulo.comprobar(FICHA, v) == []
    assert modulo.combinar(FICHA, v)["estado"] == "ok"


def test_se_conserva_la_duda_del_extractor_aunque_el_verificador_diga_correcto():
    ficha = {**FICHA, "dudas_extractor": [{"campo": "titulo", "motivo": "Ambiguo"}]}
    estado = modulo.combinar(ficha, veredicto())
    assert estado["estado"] == "revisar a mano"
    assert estado["campos_a_revisar"] == {"titulo": ["extractor: Ambiguo"]}


def test_duda_del_verificador_documento_que_falta_y_contradiccion():
    v = veredicto()
    v["campos"]["titulo"]["veredicto"] = "dudoso"
    assert modulo.comprobar(FICHA, v)  # el global ya no puede ser ok
    v["global"] = "dudoso"
    assert modulo.comprobar(FICHA, v) == []
    assert modulo.combinar(FICHA, v)["estado"] == "revisar a mano"
    sin_cuadro = {**FICHA, "documentacion": {"completa": False, "faltan": ["CUADRO"]}}
    assert modulo.combinar(sin_cuadro, veredicto())["estado"] == "revisar a mano"
    assert modulo.combinar(FICHA, {**veredicto(), "contradicciones": ["x"]})["estado"] == "revisar a mano"


def test_rechaza_veredictos_incompletos_o_mal_citados():
    v = veredicto()
    del v["campos"]["baremo.criterios[1]"]
    v["campos"]["baremo.criterios[0].puntos"] = copy.deepcopy(v["campos"]["titulo"])
    v["campos"]["enlace"]["cita"] = None
    v["campos"]["titulo"]["cita"] = {"doc": "ANUNCIO_JSON", "campo": "/titol"}
    errores = " ".join(modulo.comprobar(FICHA, v))
    for texto in ("falta el veredicto de baremo.criterios[1]", "inesperado",
                  "enlace: es correcto pero no tiene cita", "titulo: un registro"):
        assert texto in errores


def test_documentos_que_faltan_segun_el_verificador():
    otros = {**veredicto(), "documentos_que_faltan": ["Modelo de UTE"]}
    estado = modulo.combinar(FICHA, otros)
    assert estado["estado"] == "ok"
    assert estado["faltan_segun_verificador"]["otros_o_sin_clasificar"] == [{"documento": "Modelo de UTE"}]
    falta = {"documento": "Anuncio", "necesario_para": ["cierre.fecha_hora"]}
    estado = modulo.combinar(FICHA, {**veredicto(), "documentos_que_faltan": [falta]})
    assert estado["estado"] == "revisar a mano"
    assert estado["faltan_segun_verificador"]["necesarios"] == [falta]


def test_no_cuenta_dos_veces_el_mismo_campo():
    v = veredicto()
    v["campos"]["titulo"]["veredicto"] = "dudoso"
    v["global"] = "dudoso"
    ficha = {**FICHA, "dudas_extractor": [{"campo": "citas_basicas.titulo", "motivo": "Ambiguo"}]}
    revisar = modulo.combinar(ficha, v)["campos_a_revisar"]
    assert list(revisar) == ["titulo"] and len(revisar["titulo"]) == 2
