"""Tests de la identificación de los PDF descargados, con datos ficticios."""
import importlib.util
from pathlib import Path

RUTA = Path(__file__).resolve().parents[1] / "scripts" / "organizar_descargas.py"
spec = importlib.util.spec_from_file_location("organizar_descargas", RUTA)
modulo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(modulo)


def pendiente(expediente, nombre="PCAP.pdf"):
    return {"candidata": {"expediente": expediente}, "doc": {"nombre": nombre}}


def test_quita_los_prefijos_del_nombre():
    assert modulo.nombre_original("DOC20261123130926PCAP (1).pdf") == modulo.simplificar("PCAP.pdf")


def test_exige_el_expediente_y_una_sola_coincidencia():
    a, b = pendiente("10/2026"), pendiente("77/2026")
    texto = modulo.simplificar("Expediente 77/2026")
    assert modulo.elegir("PCAP.pdf", texto, [a, b]) is b
    assert modulo.elegir("PCAP.pdf", "sinexpediente", [a, b]) is None
    assert modulo.elegir("Otro.pdf", texto, [a, b]) is None
    assert modulo.elegir("PCAP.pdf", modulo.simplificar("10/2026 77/2026"), [a, b]) is None


def test_identifica_el_anuncio_por_su_contenido():
    a, b = {"expediente": "10/2026"}, {"expediente": "77/2026"}
    texto = modulo.simplificar("Anuncio de licitación. Número de Expediente 77/2026")
    assert modulo.elegir_anuncio(texto, [a, b]) is b
    assert modulo.elegir_anuncio(modulo.simplificar("Número de Expediente 77/2026"), [a, b]) is None
    assert modulo.elegir_anuncio(texto + "5", [a, b]) is None      # sería 77/20265


def test_la_huella_oficial_identifica_el_archivo():
    a, b, c = pendiente("10/2026"), pendiente("77/2026"), pendiente("88/2026")
    a["huella"] = b["huella"] = modulo.huella(b"%PDF uno")
    # Dos licitaciones pueden compartir el mismo pliego: se asigna a las dos.
    assert modulo.elegir_por_huella(b"%PDF uno", [a, b, c]) == [a, b]
    assert modulo.elegir_por_huella(b"%PDF otro", [a, b, c]) == []
    # Si hay huella oficial y no coincide, no basta con el nombre y el expediente.
    assert modulo.elegir("PCAP.pdf", modulo.simplificar("10/2026"), [a]) is None
