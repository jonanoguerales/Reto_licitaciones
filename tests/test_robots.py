"""Tests de la lectura de robots.txt, con reglas ficticias."""
import importlib.util
from pathlib import Path

RUTA = Path(__file__).resolve().parents[1] / "scripts" / "robots.py"
spec = importlib.util.spec_from_file_location("robots", RUTA)
modulo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(modulo)


def test_comodines_y_regla_mas_larga():
    r = modulo.reglas("User-agent: *\nDisallow: /privado/\nAllow: /privado/si\n"
                      "Disallow: /*Cmd*\nDisallow: /*.zip$\nDisallow:\n"
                      "User-agent: otro\nDisallow: /\n")
    def ok(ruta):
        return modulo.permitida(r, "https://example.org" + ruta)
    assert ok("/") and ok("/privado/si") and ok("/a.zip?x=1")
    assert not ok("/privado/no") and not ok("/a?b=MiCmd1") and not ok("/a.zip")
