"""Lee páginas de un PDF sin el sello vertical del margen, o las convierte en imagen.

Uso (las páginas se cuentan desde 1):
  python -I scripts/leer_pdf.py texto  <pdf> [<página> ...]        muestra el texto
  python -I scripts/leer_pdf.py todo   <pdf> <carpeta>             guarda p001.txt, p002.txt...
  python -I scripts/leer_pdf.py imagen <pdf> <página> <salida.png> para fórmulas y tablas
"""
import sys
from pathlib import Path

import pdfplumber

IMAGEN_GRANDE = 0.02  # una imagen de más del 2 % de la página puede ser una tabla o fórmula
MARGEN = 0.10  # el sello solo se quita si está en el 10 % exterior de la página


def texto_sin_sello(pagina):
    """Quita el texto girado de los márgenes. El girado del resto se conserva y se avisa."""
    def en_margen(c):
        return c["x1"] <= pagina.width * MARGEN or c["x0"] >= pagina.width * (1 - MARGEN)

    girados = [c for c in pagina.chars if not c["upright"]]
    quitados = sum(1 for c in girados if en_margen(c))
    limpia = pagina.filter(lambda o: o.get("object_type") != "char" or o["upright"]
                           or not en_margen(o))
    avisos = []
    if quitados:
        avisos.append(f"{quitados} caracteres de sello quitados")
    if len(girados) > quitados:
        avisos.append("hay texto girado fuera del margen: mira la imagen")
    grandes = [i for i in pagina.images
               if i["width"] * i["height"] > IMAGEN_GRANDE * pagina.width * pagina.height]
    if grandes:
        avisos.append(f"{len(grandes)} imagen(es) grande(s): puede haber tablas o fórmulas, mírala")
    texto = limpia.extract_text() or ""
    if not texto.strip():
        avisos.append("sin texto: puede estar escaneada")
    return texto, avisos


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ("texto", "todo", "imagen"):
        print(__doc__, file=sys.stderr)
        return 2
    modo, ruta, resto = sys.argv[1], sys.argv[2], sys.argv[3:]
    with pdfplumber.open(ruta) as pdf:
        if modo == "imagen":
            if len(resto) != 2:
                print(__doc__, file=sys.stderr)
                return 2
            pdf.pages[int(resto[0]) - 1].to_image(resolution=150).save(resto[1])
            return 0
        if modo == "todo":
            carpeta = Path(resto[0])
            carpeta.mkdir(parents=True, exist_ok=True)
            numeros = range(1, len(pdf.pages) + 1)
        else:
            numeros = [int(n) for n in resto] or range(1, len(pdf.pages) + 1)
        for n in numeros:
            texto, avisos = texto_sin_sello(pdf.pages[n - 1])
            for aviso in avisos:
                print(f"[p{n}] {aviso}", file=sys.stderr)
            if modo == "todo":
                (carpeta / f"p{n:03d}.txt").write_text(texto, encoding="utf-8")
            else:
                print(f"===== página {n} =====\n{texto}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
