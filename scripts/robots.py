"""Comprueba si robots.txt permite una URL, con los comodines * y $ (RFC 9309).

El módulo urllib.robotparser de Python no interpreta esos comodines.
Uso: python -I scripts/robots.py <robots.txt> <url> [<url> ...]   (código 1 si alguna no se permite)
"""
import re
import sys
from urllib.parse import urlsplit


def reglas(texto):
    """Reglas del grupo 'User-agent: *', como pares (permitir, patrón)."""
    resultado, agentes, leyendo_agentes = [], [], False
    for linea in texto.splitlines():
        clave, separador, valor = linea.split("#")[0].partition(":")
        clave, valor = clave.strip().lower().lstrip("﻿"), valor.strip()
        if not separador:
            continue
        if clave == "user-agent":
            agentes = agentes + [valor] if leyendo_agentes else [valor]
            leyendo_agentes = True
        elif clave in ("allow", "disallow"):
            leyendo_agentes = False
            if "*" in agentes and valor:
                resultado.append((clave == "allow", valor))
    return resultado


def permitida(lista, url):
    """Gana la regla más larga; si empatan, gana la que permite."""
    partes = urlsplit(url)
    ruta = (partes.path or "/") + ("?" + partes.query if partes.query else "")
    mejor = (0, True)
    for permitir, patron in lista:
        final = patron.endswith("$")
        regla = re.escape(patron[:-1] if final else patron).replace(r"\*", ".*")
        if re.match(regla + ("$" if final else ""), ruta):
            mejor = max(mejor, (len(patron), permitir))
    return mejor[1]


def main():
    with open(sys.argv[1], encoding="utf-8", errors="replace") as f:
        texto = f.read()
    lista = reglas(texto)
    if "<html" in texto.lower() or not re.search(r"(?im)^\W*user-agent\s*:", texto):
        print("No es un robots.txt válido")
        return 2
    resultados = [(permitida(lista, u), u) for u in sys.argv[2:]]
    for si, url in resultados:
        print("PERMITIDA " if si else "NO PERMITIDA", url)
    return 0 if resultados and all(si for si, _ in resultados) else 1


if __name__ == "__main__":
    sys.exit(main())
