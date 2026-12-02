"""Tests del prototipo. No usan la red ni Claude."""
import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "automatizar", Path(__file__).with_name("automatizar.py"))
modulo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(modulo)


@pytest.fixture
def red(monkeypatch):
    """Descargador que falla si intenta pedir algo, con un robots.txt de ejemplo."""
    d = modulo.Descargador()
    d.reglas = {modulo.WEB: [(False, "/privado")], modulo.DATOS: [(False, "/")]}

    def sin_red(url):
        raise AssertionError("No debía pedir " + url)
    monkeypatch.setattr(d, "_pedir", sin_red)
    return d


@pytest.mark.parametrize("url", [
    "https://contrataciondelestado.es/a",
    "https://contrataciondelsectorpublico.gob.es/a",
    f"http://{modulo.WEB}/a",
    f"https://{modulo.WEB}.otra.example/a",
    f"https://{modulo.WEB}@otra.example/a",
    f"https://{modulo.WEB}/privado/a",
    f"https://{modulo.DATOS}/a",
])
def test_no_pide_nada_de_otros_servidores_ni_lo_que_prohibe_robots(red, url):
    with pytest.raises(SystemExit):
        red.bajar(url)


def test_acepta_una_ruta_permitida(red):
    red.comprobar(f"https://{modulo.WEB}/publico/a")


def test_rechaza_un_robots_que_no_es_valido(monkeypatch):
    d = modulo.Descargador()
    monkeypatch.setattr(d, "_pedir", lambda url: b"<html>Request Rejected</html>")
    with pytest.raises(SystemExit):
        d.comprobar(f"https://{modulo.WEB}/a")


def test_no_vuelve_a_pedir_lo_descargado_ni_guarda_otro_tipo(red, monkeypatch, tmp_path):
    hecho = tmp_path / "a.pdf"
    hecho.write_bytes(b"%PDF hecho")
    assert red.bajar(f"https://{modulo.WEB}/a", hecho) == b"%PDF hecho"
    monkeypatch.setattr(red, "_pedir", lambda url: b"<html>error</html>")
    with pytest.raises(SystemExit):
        red.bajar(f"https://{modulo.WEB}/b", tmp_path / "b.pdf", b"%PDF")
    assert not (tmp_path / "b.pdf").exists()


def test_lee_los_datos_de_la_ficha():
    texto = ("Presupuesto del contrato sin IVA: 44.628,09\n"
             "Presupuesto del contrato con IVA: 54.000\nCPV's: : CPV: 48218000-9 - Paquetes")
    assert modulo.leer_ficha(texto) == {"cpv": ["48218000"], "pbl_sin_iva": 44628.09,
                                        "pbl_con_iva": 54000.0}
    assert modulo.leer_ficha("")["pbl_sin_iva"] is None


def test_reconoce_los_documentos():
    esperado = {"5994839_CO_Pliego_Prescripciones_Tecnicas_Particulares.pdf": "PPT.pdf",
                "5994610_CO_SSUM_Pliego_Clausulas_Administrativas_Particulare.pdf": "PCAP.pdf",
                "Agiri teknikoa.pdf": "PPT.pdf", "PCAP.pdf": "PCAP.pdf",
                "Carátula.pdf": "CUADRO.pdf", "Anexos PCAP.pdf": "ANEXOS.pdf",
                "5994054_CO_Informe_Inicio_Ser-Sum.pdf": None, "PCAP.docx": None}
    assert {n: modulo.tipo_documento(n) for n in esperado} == esperado


def test_la_respuesta_tiene_que_ser_solo_json():
    assert modulo.extraer_json('```json\n{"a": 1}\n```') == {"a": 1}
    for mala in ("[1]", 'Aquí está: {"a": 1}', ""):
        with pytest.raises(ValueError):
            modulo.extraer_json(mala)


def test_completa_el_enlace_y_recoloca_los_puntos_sin_inventar():
    lic = {"enlace": f"https://{modulo.WEB}/anuncio_contratacion/exp1/es_doc/index.html"}
    ficha = {"enlace": None, "citas_basicas": {"enlace": None},
             "dudas_extractor": [{"campo": "enlace", "motivo": "Se deja en null."}],
             "baremo": {"criterios": []}, "total_puntos": {"valor": 100, "cita": {"doc": "PCAP", "pagina": 11}}}
    nueva = modulo.completar(ficha, lic)
    assert nueva["enlace"] == lic["enlace"]
    assert nueva["citas_basicas"]["enlace"]["doc"] == modulo.LISTADO
    assert [d["campo"] for d in nueva["dudas_extractor"]] == ["enlace"]
    assert "null" not in nueva["dudas_extractor"][0]["motivo"]
    assert nueva["baremo"]["total_puntos"]["valor"] == 100 and "total_puntos" not in nueva
    assert len(nueva["notas"]) == 3
    assert ficha["enlace"] is None   # no cambia la ficha original


def test_no_toca_lo_que_ya_estaba_bien():
    ficha = {"enlace": "https://a.example/x", "baremo": {"total_puntos": {"valor": 100}},
             "total_puntos": {"valor": 90}}
    nueva = modulo.completar(ficha, {"enlace": "https://b.example/y"})
    assert nueva["enlace"] == "https://a.example/x"
    assert nueva["baremo"]["total_puntos"]["valor"] == 100 and nueva["notas"] == []
