"""Crea la copia de la ficha que recibe el verificador, sin nada del criterio del extractor.

Se quitan las notas, las dudas y la valoración de si la documentación está completa.

Uso: python -I scripts/preparar_verificacion.py <ficha.json> <copia.json>
"""
import json
import os
import sys

PRIVADO = ("notas", "dudas_extractor", "documentacion")


def main():
    if len(sys.argv) != 3:
        print("Uso: preparar_verificacion.py <ficha.json> <copia.json>", file=sys.stderr)
        return 2
    origen, destino = sys.argv[1:]
    if os.path.realpath(origen) == os.path.realpath(destino):
        print("La copia no puede sobrescribir la ficha original", file=sys.stderr)
        return 2
    with open(origen, encoding="utf-8") as f:
        ficha = json.load(f)
    for clave in PRIVADO:
        ficha.pop(clave, None)
    os.makedirs(os.path.dirname(os.path.abspath(destino)), exist_ok=True)
    with open(destino, "w", encoding="utf-8") as f:
        json.dump(ficha, f, ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
