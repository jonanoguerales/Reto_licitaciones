"""El filtro y el registro de descartes deben usar los textos completos."""
import importlib.util
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "scripts"))
spec = importlib.util.spec_from_file_location("recolectar", BASE / "scripts" / "recolectar.py")
modulo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(modulo)

RELLENO = "Servicio de apoyo general a la entidad. " * 50  # unos 2.000 caracteres


def licitacion(titulo="", objeto="", lotes=()):
    return {"fuentes": [{"titulo": titulo, "objeto": objeto, "lotes": list(lotes)}],
            "cpv": [], "cpv_antiguos": []}


def test_encuentra_la_palabra_clave_al_final_de_un_texto_largo():
    largo = RELLENO + "Incluye software"
    for lic in (licitacion(titulo=largo), licitacion(objeto=largo), licitacion(lotes=["1", largo])):
        assert modulo.senales_materia(lic)
    assert modulo.senales_materia(licitacion(titulo=RELLENO)) == []


def test_ia_es_una_palabra_completa():
    assert modulo.senales_materia(licitacion(titulo="Asistente con IA"))
    assert modulo.senales_materia(licitacion(titulo="Servicio de VIGILANCIA")) == []


def test_los_descartes_guardados_no_se_recortan():
    log = (BASE / "data/descartes.log").read_text(encoding="utf-8")
    descartes = json.loads((BASE / "data/descartes_completos.json").read_text(encoding="utf-8"))
    lineas = {l.split(" | ")[1]: l for l in log.splitlines() if not l.startswith("#")}
    assert len(lineas) == len(descartes)
    for d in descartes:
        titulos = [" ".join((t["titulo"] or "").split()).replace("|", "/") for t in d["textos"]]
        assert any(t in lineas[d["id"]] for t in titulos), d["id"]


def test_fecha_oficial_de_euskadi():
    base = {"expediente": "33/2026", "organo": "AMVISA-Gerencia", "titulo": "Soporte de los equipos Fortinet"}
    fila = {"expediente": "33/2026", "entidad": "AMVISA", "titulo": "Otro", "fecha": "11/11/2026", "menor": ""}
    assert modulo.fechas_euskadi([fila], base) == ["2026-11-11"]
    # El mismo número de expediente en otra entidad no sirve.
    otra = {**fila, "entidad": "Ayuntamiento de Getxo", "titulo": "Limpieza"}
    assert modulo.fechas_euskadi([otra], base) == []
    # Una entidad o un título vacíos no cuentan como coincidencia.
    assert modulo.fechas_euskadi([{**fila, "entidad": "", "titulo": ""}], base) == []


def importe(pbl, con_iva=None):
    fuente = {"feed": "643", "pbl_sin_iva": pbl, "pbl_con_iva": con_iva, "valor_estimado": None}
    lic = {"fuentes": [fuente], "versiones": [fuente], "base": fuente, "avisos": [], "cpv_antiguos": []}
    modulo.analizar_importe(lic)
    return lic["caso_limite"] or ""


def test_avisa_si_llega_a_70000_con_iva():
    assert "con IVA" in importe(57_953.80, 70_124.10)
    assert "estimado con un 21 %" in importe(58_000)
    assert "con IVA" not in importe(57_000)
    assert "con IVA" not in importe(58_000, 58_000)   # exenta: manda el dato de la fuente


def test_listado_guardado():
    datos = json.loads((BASE / "data/listado.json").read_text(encoding="utf-8"))
    expedientes = {c["expediente"] for c in datos["candidatas"]}
    assert "0098-26" in expedientes      # sin DOC_CN, pero con pliegos del 24/11
    assert not expedientes & {c["expediente"] for c in datos["apartadas_por_fecha"]}
    for c in datos["apartadas_por_fecha"]:
        assert c["fechas_oficiales_euskadi"] and modulo.FECHA not in c["fechas_oficiales_euskadi"]
