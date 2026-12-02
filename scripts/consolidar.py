"""Fase 5: une el listado, las fichas y las verificaciones en el Excel y el README.

Uso: python -I scripts/consolidar.py

Se puede repetir cuando haya fichas nuevas. No inventa datos:
- con ficha: los valores salen de la ficha; si un campo es null, "No consta";
- sin ficha: solo se ponen los datos de las fuentes oficiales, marcados como tales.
"""
import hashlib
import json
import re
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

BASE = Path(__file__).resolve().parents[1]
DATOS = BASE / "data"
EXCEL = BASE / "licitaciones_2026-11-24.xlsx"
SIN_PLIEGO = "Pendiente: faltan los pliegos"
NO_CONSTA = "No consta (ver hoja Revisar)"
# Verde: ok. Amarillo: revisar. Naranja: sin verificar. Rojo: documentación incompleta.
COLORES = {"Verificada: ok": "C6EFCE", "Verificada: revisar a mano": "FFF2CC",
           "Extraída: pendiente de verificar": "F8CBAD", "Documentación incompleta": "FFC7CE"}


def leer(ruta):
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else None


def nombre_seguro(texto):
    return re.sub(r"[^A-Za-z0-9._-]", "_", texto)


def ficha_sin_cambios(nombre):
    """True si la ficha es la misma que se verificó (compara su hash)."""
    registro = DATOS / f"verificacion/entrada/{nombre}.sha256"
    if not registro.exists():
        return False
    actual = hashlib.sha256((DATOS / f"fichas/{nombre}.json").read_bytes()).hexdigest()
    return actual == registro.read_text(encoding="utf-8").split()[0]


def cita_texto(cita):
    partes = []
    for c in cita if isinstance(cita, list) else [cita]:
        if isinstance(c, dict) and c.get("doc"):
            lugar = f"p. {c['pagina']}" if c.get("pagina") else c.get("campo", "")
            partes.append(f"{c['doc']} {lugar}".strip())
    return "; ".join(partes)


def fecha_es(texto):
    """2026-12-09T13:00:59 -> 09/12/2026 13:00:59"""
    m = re.match(r"(\d{4})-(\d\d)-(\d\d)[T ](\d\d:\d\d(?::\d\d)?)", texto or "")
    return f"{m[3]}/{m[2]}/{m[1]} {m[4]}" if m else texto


def cargar(candidata):
    """Reúne en un solo registro todo lo que se sabe de una licitación."""
    nombre = nombre_seguro(candidata["expediente"])
    ficha = leer(DATOS / f"fichas/{nombre}.json")
    estado = leer(DATOS / f"estado/{nombre}.json")
    dudas = {}
    if ficha is None or ficha.get("documentacion", {}).get("faltan"):
        situacion = "Documentación incompleta"
    elif estado is None or not ficha_sin_cambios(nombre):
        situacion, estado = "Extraída: pendiente de verificar", None
    else:
        situacion = "Verificada: " + estado["estado"]
    if estado:
        dudas = estado["campos_a_revisar"]
    elif ficha:
        for d in ficha["dudas_extractor"]:
            dudas.setdefault(d["campo"], []).append("extractor: " + d["motivo"])
    # Principal: materia clara y sin indicios de que se publicara otro día.
    principal = candidata["relevancia"] == "clara" and candidata["grupo_fecha"] == "A"
    # Avisos escritos al revisar las fichas: se muestran en el Excel y en el README.
    avisos = (leer(DATOS / "avisos_revision.json") or {}).get(candidata["expediente"], [])
    return {"c": candidata, "ficha": ficha, "estado": estado, "situacion": situacion,
            "avisos": avisos, "dudas": dudas, "lista": "Principal" if principal else "Dudosa"}


def por_que_dudosa(r):
    motivos = []
    if r["c"]["relevancia"] != "clara":
        motivos.append("Materia: " + r["c"]["motivo_relevancia"])
    if r["c"]["grupo_fecha"] != "A":
        motivos.append("Fecha: " + "; ".join(r["c"]["avisos"]))
        esmena = leer(DATOS / f"raw/pliegos/{nombre_seguro(r['c']['expediente'])}/ANUNCIO_JSON.json")
        if ((esmena or {}).get("publicacio", {}).get("tipusEsmena") or {}).get("ca") == "Esmena":
            motivos.append("el registro oficial del 24/11 es una corrección («Esmena»)")
    return "; ".join(motivos)


def fila(r):
    c, f = r["c"], r["ficha"]
    avisos = ([c["caso_limite"]] if c["caso_limite"] else []) + r["avisos"]
    if f:
        def v(grupo, campo):
            valor = f[grupo][campo]["valor"]
            return NO_CONSTA if valor is None else valor
        criterios = "\n".join(f"{x['criterio']} | {x['puntos']} | {x['como_se_calcula']}"
                              for x in f["baremo"]["criterios"]) or NO_CONSTA
        datos = [f["que_piden"]["valor"] or NO_CONSTA, v("cuanto_pagan", "importe_sin_iva"),
                 v("cuanto_pagan", "importe_con_iva"), v("cuanto_pagan", "duracion"),
                 v("cuanto_pagan", "prorrogas"), v("cuanto_pagan", "forma_pago"), criterios,
                 v("baremo", "formula_precio"), v("baremo", "anormalidad"),
                 fecha_es(v("cierre", "fecha_hora")), v("cierre", "lugar_presentacion")]
        basicos = [f["expediente"], f["organo_contratacion"], f["titulo"], f["enlace"]]
        origen = "Documentos oficiales (ver hoja Citas)"
        faltan = f.get("documentacion", {}).get("faltan", [])
        if faltan:
            avisos.append("Faltan: " + "; ".join(map(str, faltan)))
    else:
        cierre = c["cierre"][0]["fecha_hora"] if c["cierre"] else None
        datos = [SIN_PLIEGO, c["pbl_sin_iva"], c["pbl_con_iva"] or "No consta en la fuente"]
        datos += [SIN_PLIEGO] * 6
        datos += [fecha_es(cierre) or "No consta en la fuente", SIN_PLIEGO]
        basicos = [c["expediente"], c["organo"], c["titulo"], c["enlaces"][0]]
        origen = "Solo datos del feed oficial, sin pliegos: importes y cierre sin verificar"
        avisos += c["avisos"]
    return basicos + [c["tipo"], r["lista"], por_que_dudosa(r), "24/11/2026"] + datos + [
        r["situacion"], len(r["dudas"]) if f else "Todos", ", ".join(r["dudas"]), origen, "; ".join(avisos)]


CABECERA = ["Expediente", "Órgano de contratación", "Título", "Enlace directo", "Tipo", "Lista",
            "Por qué es dudosa", "Fecha de publicación", "QUÉ PIDEN", "Importe sin IVA (€)",
            "Importe con IVA (€)", "Duración", "Prórrogas", "Forma de pago",
            "BAREMO: criterio | puntos | cómo se calcula", "Fórmula del precio",
            "Anormalidad / baja temeraria", "CIERRE: fecha y hora", "Dónde se presenta",
            "Estado de verificación", "Campos para revisar", "Cuáles", "Origen de los datos", "Notas"]
ANCHOS = [22, 30, 42, 30, 20, 11, 36, 13, 60, 14, 14, 32, 32, 48, 80, 48, 60, 18, 45, 22, 11, 36, 28, 50]


def escribir(hoja, cabecera, filas, anchos):
    for n, valores in enumerate([cabecera] + filas, 1):
        for k, valor in enumerate(valores, 1):
            if isinstance(valor, str):
                # Caracteres de control que Excel no admite, y límite de una celda.
                valor = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", valor)
                if len(valor) > 32_000:
                    raise ValueError(f"{hoja.title}: texto demasiado largo en {valores[0]}")
            celda = hoja.cell(n, k, valor)
            if isinstance(valor, str):
                celda.data_type = "s"   # siempre texto: nunca se ejecuta como fórmula
            elif isinstance(valor, float):
                celda.number_format = "#,##0.00"
            celda.alignment = Alignment(wrap_text=True, vertical="top")
            if n == 1:
                celda.font = Font(bold=True, color="FFFFFF")
                celda.fill = PatternFill("solid", fgColor="1F4E78")
    for k, ancho in enumerate(anchos, 1):
        hoja.column_dimensions[get_column_letter(k)].width = ancho
    hoja.freeze_panes = "B2"
    hoja.auto_filter.ref = hoja.dimensions


def crear_excel(registros, apartadas, resumen):
    libro = Workbook()
    hoja = libro.active
    hoja.title = "Licitaciones"
    escribir(hoja, CABECERA, [fila(r) for r in registros], ANCHOS)
    estado = CABECERA.index("Estado de verificación") + 1
    enlace = CABECERA.index("Enlace directo") + 1
    for n, r in enumerate(registros, 2):
        for k in (1, estado):
            hoja.cell(n, k).fill = PatternFill("solid", fgColor=COLORES[r["situacion"]])
        if r["lista"] == "Dudosa":
            hoja.cell(n, CABECERA.index("Lista") + 1).fill = PatternFill("solid", fgColor="FFF2CC")
        hoja.cell(n, enlace).hyperlink = hoja.cell(n, enlace).value
        hoja.cell(n, enlace).font = Font(color="0563C1", underline="single")
        hoja.row_dimensions[n].height = 200

    baremo, citas, revisar = [], [], []
    for r in registros:
        exp, f = r["c"]["expediente"], r["ficha"]
        if f is None:
            baremo.append([exp, SIN_PLIEGO, None, None, None])
            revisar.append([exp, "(todos)", "Faltan los pliegos"])
            continue
        for x in f["baremo"]["criterios"]:
            baremo.append([exp, x["criterio"], x["puntos"], x["como_se_calcula"], cita_texto(x["cita"])])
        for rotulo, campo in (("Fórmula del precio", "formula_precio"),
                              ("Anormalidad / baja temeraria", "anormalidad")):
            x = f["baremo"][campo]
            baremo.append([exp, rotulo, None, x["valor"] or NO_CONSTA, cita_texto(x["cita"])])
        for campo, cita in f["citas_basicas"].items():
            citas.append([exp, campo, cita_texto(cita) or "Sin cita"])
        citas.append([exp, "que_piden", cita_texto(f["que_piden"]["cita"]) or "Sin cita"])
        for grupo in ("cuanto_pagan", "cierre"):
            for campo, x in f[grupo].items():
                citas.append([exp, f"{grupo}.{campo}", cita_texto(x["cita"]) or "Sin cita"])
        for campo, motivos in r["dudas"].items():
            revisar += [[exp, campo, m] for m in motivos]
        if r["estado"]:
            revisar += [[exp, "contradicción", x["descripcion"]] for x in r["estado"]["contradicciones"]]
        revisar += [[exp, "documento que falta", str(x)] for x in f["documentacion"]["faltan"]]

    escribir(libro.create_sheet("Baremo"), ["Expediente", "Criterio", "Puntos", "Cómo se calcula", "Cita"],
             baremo, [22, 45, 9, 110, 32])
    escribir(libro.create_sheet("Revisar"), ["Expediente", "Campo", "Motivo"], revisar, [22, 30, 130])
    escribir(libro.create_sheet("Citas"), ["Expediente", "Campo", "Documento y página"], citas, [22, 34, 100])
    escribir(libro.create_sheet("Apartadas"),
             ["Expediente", "Órgano", "Título", "Enlace", "Importe sin IVA (€)", "Motivo"],
             [[a["expediente"], a["organo"], a["titulo"], a["enlaces"][0], a["pbl_sin_iva"],
               "Publicada otro día según los datos oficiales de Euskadi: "
               + ", ".join(a["fechas_oficiales_euskadi"])] for a in apartadas], [22, 40, 60, 50, 16, 50])
    escribir(libro.create_sheet("Resumen", 0), ["Concepto", "Cantidad"], resumen, [75, 14])
    libro.save(EXCEL)


def tabla(registros):
    lineas = ["| Expediente | Órgano | Tipo | Sin IVA | Estado |", "|---|---|---|---:|---|"]
    for r in registros:
        organo = r["c"]["organo"].replace("|", "/")
        # El feed puede traer mal el importe (AMTEGA: con IVA). Si hay ficha, manda la ficha.
        sin_iva = r["ficha"]["cuanto_pagan"]["importe_sin_iva"]["valor"] if r["ficha"] else None
        sin_iva = r["c"]["pbl_sin_iva"] if sin_iva is None else sin_iva
        importe = f"{sin_iva:,.2f}".replace(",", " ").replace(".", ",")
        lineas.append(f"| `{r['c']['expediente']}` | {organo} | {r['c']['tipo']} | {importe} € | {r['situacion']} |")
    return "\n".join(lineas)


def legible(texto):
    """Pasa los avisos técnicos a español claro: importes 1.234,56 €, fechas dd/mm/aaaa."""
    texto = re.sub(r"(\d{1,3}(?:,\d{3})*)\.(\d{2}) EUR",
                   lambda m: m.group(1).replace(",", ".") + "," + m.group(2) + " €", texto)
    texto = re.sub(r"\b(\d{4})-(\d{2})-(\d{2})\b", r"\3/\2/\1", texto)
    for tecnico, claro in (("valor estimado >= 70.000", "valor estimado de 70.000 € o más"),
                           ("con IVA llega a 70.000", "con IVA supera los 70.000 €"),
                           ("PBL cercano al límite", "presupuesto sin IVA cercano al límite"),
                           ("DOC_CN anterior", "anuncio de licitación anterior"),
                           ("No tiene anuncio DOC_CN", "No tiene anuncio de licitación"),
                           ("pliegos (DOC_CD)", "pliegos"), ("DOC_CN", "anuncio de licitación"),
                           ("feed 1044", "feed autonómico de PLACSP")):
        texto = texto.replace(tecnico, claro)
    return texto[0].upper() + texto[1:] if texto else texto


def avisos_readme(r):
    """Un aviso por línea, sin repetir, con el motivo de cada duda."""
    c, avisos = r["c"], []
    if r["situacion"] == "Documentación incompleta":
        avisos.append("Documentación incompleta: falta algún documento al que remiten los pliegos.")
    if c["relevancia"] != "clara":
        avisos.append("Dudosa por la materia: " + c["motivo_relevancia"] + ".")
    if c["grupo_fecha"] != "A":
        avisos.append("Dudosa por la fecha. " + ". ".join(legible(a) for a in c["avisos"]) + ".")
    if c["caso_limite"]:
        avisos.append("Importe en el límite: " + c["caso_limite"] + ".")
    avisos += [a if a.endswith(".") else a + "." for a in r["avisos"]]
    return list(dict.fromkeys(legible(a) for a in avisos))


def bloque_avisos(prioridad):
    lineas = []
    for r in prioridad:
        lineas.append(f"**`{r['c']['expediente']}`** · {r['c']['organo']}")
        lineas.append("")
        lineas += [f"- {a}" for a in avisos_readme(r)]
        lineas.append("")
    return "\n".join(lineas).rstrip()


def crear_readme(registros, resumen):
    principales = [r for r in registros if r["lista"] == "Principal"]
    dudosas = [r for r in registros if r["lista"] == "Dudosa"]
    prioridad = [r for r in registros if r["c"]["caso_limite"] or r["lista"] == "Dudosa"
                 or r["situacion"] == "Documentación incompleta" or r["avisos"]]
    texto = f"""# Licitaciones de software, web e IA del 24/11/2026

Reto técnico de Impulsax: encontrar las licitaciones publicadas en España el 24 de
noviembre de 2026 relacionadas con desarrollo web, software e inteligencia artificial,
por menos de 70.000 €, y sacar de los pliegos qué piden, cuánto pagan, el baremo y el cierre.

**Resultado:** [licitaciones_2026-11-24.xlsx](licitaciones_2026-11-24.xlsx). Este README y el
Excel se generan con `scripts/consolidar.py`, así que sus cifras coinciden.

## Resumen

| Concepto | Cantidad |
|---|---:|
{chr(10).join(f"| {a} | {b} |" for a, b in resumen)}

### Lista principal

{tabla(principales)}

### Dudosas por materia o por fecha

{tabla(dudosas)}

El motivo de cada una está en el Excel, en la columna «Por qué es dudosa».

## Cómo funciona

1. **Recolector.** Lee los datos abiertos oficiales: los dos ZIP de PLACSP (perfiles propios
   y plataformas autonómicas) y la API de Cataluña. Une duplicados y filtra por fecha,
   materia e importe. Cada descarte queda en `data/descartes.log` con su motivo.
2. **Extractor.** Un agente por licitación lee los documentos y rellena una ficha, con el
   documento y la página de cada dato. Si un dato no aparece, lo deja vacío.
3. **Verificador.** Otro agente compara la ficha con los documentos, sin ver las notas ni
   las dudas del extractor. Un script comprueba antes importes, puntos, fechas y citas.
4. **Consolidador.** Une las fichas, los veredictos y las dudas en el Excel. Si duda
   cualquiera de los dos agentes, la licitación queda como «revisar a mano».

**Segunda vuelta:** cinco agentes leyeron los textos completos de 922 licitaciones, sin usar
palabras clave. Así se recuperó `2026-02` (Mobility Lab): su título habla de comunicación,
pero su pliego incluye desarrollo web.

**Pliegos de PLACSP:** los descarga el usuario. `scripts/organizar_descargas.py` compara su
huella SHA-1 con la del registro oficial: así se sabe que cada PDF es el publicado y a qué
licitación pertenece. Las 20 huellas comprobadas el 29/11/2026 coincidieron. El registro no
da huellas para los PDF de AMTEGA (Galicia): se identificaron por el nombre del archivo y
la referencia interna.

**Un error detectado:** la ficha de Menorca (`LIC_000014/2026`) decía que el lote 2 eran
portátiles, pero el PPT pide ordenadores de sobremesa. El validador no podía verlo; el
verificador sí. Se corrigió ese campo una vez y otro verificador lo dio por correcto.

**Un error de la fuente:** en AMTEGA (`PcPG/2026/829652`), el registro oficial da 29.040 €
como importe sin IVA. Los pliegos indican 24.000 € sin IVA y 29.040 € con IVA. Cuando hay
ficha, el Excel y el README usan el importe de los pliegos.

**Modelos:** los agentes empezaron con el modelo de la sesión. Desde el 29/11/2026, los
nuevos lanzamientos usan `claude-haiku-5-5`, así que no todas las fichas y verificaciones
se hicieron con el mismo modelo.

## Prototipo automático (Euskadi)

`automatizacion/automatizar.py` hace todo el proceso sin descargas manuales, con una
fuente que lo permite (Open Data Euskadi):

1. Descarga el listado oficial del día y la ficha oficial de cada licitación. Filtra por CPV,
   palabras clave e importe.
2. Descarga los pliegos de la página de la licitación. Respeta el `robots.txt`, espera 10 s
   entre peticiones, no cambia de identidad y para ante cualquier error.
3. Una llamada a Claude (`claude -p`, Haiku) extrae la ficha. Solo puede leer las imágenes
   de su carpeta: no ejecuta comandos ni escribe archivos.
4. El validador la comprueba y otra llamada a Claude la verifica sin ver las dudas del
   extractor. Después se comprueban las huellas y se genera el Excel.

Probado el 01/12/2026 con `2026/CO_SSUM/0046` (Vitoria-Gasteiz): unos 4 minutos, sin errores
del validador y con los mismos importes, cierre, fórmula y baremo (75 + 10 + 15) que la ficha
verificada. No se ha probado un día completo ni la ejecución programada.

Para dejarlo funcionando cada día: un `cron` o `launchd` que lo ejecute por la mañana, un
conector por fuente que solo use vías permitidas (feeds, API o datos abiertos) y una
revisión humana de los casos dudosos. Las fuentes que lo prohíben se gestionan pidiendo
permiso o con descarga manual.

## Supuestos

- **Materia:** el enunciado dice «software», así que se incluyen también licencias, SaaS,
  mantenimiento y servicios de proyectos web. La columna «Tipo» permite filtrarlos.
- **Importe:** presupuesto base **sin IVA** del expediente completo, inferior a 70.000 €.
  Se avisa si llega a 70.000 € con IVA o si los supera el valor estimado.
- **Fecha:** la del anuncio de licitación. También se incluyen las licitaciones sin ese
  anuncio cuyos pliegos se publicaron el 24/11, marcadas como dudosas.
- **Correcciones:** si hay indicios de que la primera publicación fue otro día, la
  licitación queda como dudosa. Cuatro registros del 24/11 son correcciones: dos catalanes
  («Esmena») y dos de PLACSP que cambian el plazo (Eivissa y Toad).

## Cobertura

| Fuente | Comprobación |
|---|---|
| Euskadi | Las 36 licitaciones abiertas del 24/11 en sus datos oficiales, sin contratos menores, son las mismas que las del ZIP con esa primera fecha. También se revisaron los CPV oficiales de las 16 de menos de 70.000 € o sin importe |
| Navarra y Madrid (portales autonómicos) | Sus anuncios oficiales del 24/11 (4 y 8) están en el ZIP |
| Cataluña | Comparada con su API; quedan diferencias de fecha |
| Andalucía (Junta) | El 01/12/2026 se revisaron en su buscador público las 244 licitaciones abiertas y las 100 en evaluación más recientes. Las 9 de informática de menos de 70.000 € tienen otra fecha de publicación (13/11 a 01/12). No falta ninguna del 24/11 |
| Galicia y La Rioja (portales autonómicos) | Incluidas en el ZIP (8 y 2 del 24/11), sin una segunda fuente automática: el `robots.txt` de Galicia no permite scripts en sus listados y La Rioja responde 403. Pendiente de comprobar a mano |
| Perfiles propios de PLACSP | Feed oficial, sin comparar con el buscador |

Fuentes reutilizadas: PLACSP (Ministerio de Hacienda), Generalitat de Catalunya, Open Data
Euskadi y Open Data Navarra (estas dos, CC BY 4.0) y Comunidad de Madrid (feed actualizado
el 28/11/2026).

## Limitaciones

- **PLACSP no se descarga con scripts.** El 28/11 rechazaba las peticiones («Request
  Rejected»). El 01/12 su feed sí respondió, pero su `robots.txt` prohíbe todas las rutas a
  los robots (`Disallow: /`), aunque Hacienda ofrece esos feeds para procesarlos de forma
  automática. Ante esa contradicción no se automatiza sin una aclaración oficial: el usuario
  descarga los ZIP y los pliegos con su navegador. Los que faltan están en
  [DESCARGAS_PENDIENTES.md](DESCARGAS_PENDIENTES.md). Esa petición de prueba del 01/12 se
  hizo antes de leer el `robots.txt`; el archivo parcial se borró sin usarlo.
- **Sin pliegos** solo se muestran datos del feed, sin verificar. No se rellena nada más.
- **«Documentación incompleta»** incluye las que no tienen ficha y las que sí la tienen,
  pero remiten a documentos que faltan. Si hay ficha, sus datos salen de los documentos.
- **No se puede garantizar que la lista esté completa.** Los feeds excluyen los contratos
  menores, los ZIP solo cubren actualizaciones de noviembre, algunos textos ya vienen
  cortados y el feed puede omitir CPV secundarios (confirmado en Euskadi).
- **«Correcto» significa que el dato coincide con el documento**, no que el pliego sea claro.
  Muchas dudas son ambigüedades reales de los pliegos. A menudo el cierre y la fecha de
  publicación solo aparecen en un registro oficial, sin un PDF que los confirme.
- La independencia del verificador depende de sus instrucciones, no de un bloqueo técnico.
  Se comparan hashes para detectar cambios en los archivos verificados.
- **Permisos:** el control de permisos denegó a varios extractores guardar el texto de los
  PDF. En Toad y Eivissa lo guardaron después por partes, en vez de parar; en Eivissa,
  contra las instrucciones. En Menorca, un agente guardó una copia temporal pese a tener
  prohibido guardar texto, y después la borró. Las fichas se verificaron con los PDF
  oficiales, y los verificadores tenían prohibido abrir esas copias. Las instrucciones
  ahora prohíben repetir o dividir una orden denegada.
- Los documentos oficiales pueden contener nombres de personas. Por eso no se publican los
  PDF ni sus copias de texto, y en lo publicado se sustituyeron por su cargo o por una nota
  (ver «Qué no está en este repositorio»).
- Siguen sin revisarse por completo las condiciones de reutilización de PLACSP y del
  dataset catalán.
- Parte del código de la segunda vuelta es provisional
  (`data/segunda_vuelta/codigo_provisional/`).
- Durante las pruebas se hizo una petición al portal de datos abiertos de Andalucía a pesar
  del aviso de un lector de `robots.txt`. El aviso era un error del lector y la petición
  devolvió un 404. Ahora `scripts/robots.py` interpreta los comodines.

## Avisos por licitación

Lo más importante que se encontró al revisar las fichas: dudas de materia o de fecha,
importes cerca del límite y contradicciones de los propios pliegos. La lista completa de
campos dudosos, con el motivo de cada uno, está en la hoja **Revisar** del Excel.

{bloque_avisos(prioridad)}

## Cómo repetirlo

Necesitas Python 3.9 o superior y, para los agentes, Claude Code. Los comandos se ejecutan
desde la carpeta del proyecto.

**0. Preparar el entorno**

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest -q tests automatizacion   # comprobar que todo funciona
```

**1. Conseguir los datos oficiales** (van en `data/raw/`, que no está en el repositorio)

- PLACSP: descargar con el navegador los ZIP de noviembre de 2026 de «perfiles de
  contratante» y de «plataformas agregadas sin menores» (datos abiertos de la Plataforma).
  Su `robots.txt` no permite descargarlos con scripts.
- Cataluña: `.venv/bin/python -I scripts/descargar_catalunya.py 2026-11-24`
- Madrid: `.venv/bin/python -I scripts/descargar_madrid.py`
- Euskadi: el XLSX de contrataciones de Open Data Euskadi.

**2. Crear el listado y los descartes**

```bash
.venv/bin/python -I scripts/recolectar.py    # crea data/listado.json y data/descartes.log
```

**3. Reunir los pliegos de cada candidata**

- Cataluña y Euskadi, con pausas y respetando su `robots.txt` (Cataluña, de 19:00 a 07:00):
  `scripts/descargar_pliegos.py`, `scripts/reunir_anuncio.py` y `scripts/reunir_euskadi.py`,
  pasando los expedientes.
- PLACSP, a mano: `organizar_descargas.py lista` crea `DESCARGAS_PENDIENTES.md` con los
  enlaces. Después de descargarlos, `organizar_descargas.py ordenar ~/Downloads` los copia
  al proyecto comprobando su huella SHA-1 oficial.

**4. Extraer y verificar con los agentes** (desde Claude Code, en esta carpeta)

- Pedir a Claude Code que lance el agente `extractor` para cada licitación (máximo 5 a la
  vez). Rellena `data/fichas/<expediente>.json`.
- `sh scripts/lanzar_verificacion.sh <expediente>` valida la ficha, crea la copia sin notas
  ni dudas y guarda las huellas.
- Lanzar el agente `verificador` con esa copia y guardar su veredicto en
  `data/verificacion/`. Después, `scripts/combinar_estado.py` une ficha y veredicto en
  `data/estado/`.

**5. Generar el Excel y este README**

```bash
.venv/bin/python -I scripts/consolidar.py
```

**Atajo para Euskadi:** el prototipo hace los pasos 1 a 5 sin intervención manual para una
fecha (o un expediente). Necesita haber iniciado sesión con `claude auth login`.

```bash
.venv/bin/python -I automatizacion/automatizar.py 2026-11-24 "2026/CO_SSUM/0046"
```

Los agentes pueden redactar las fichas con palabras distintas en cada ejecución; los datos
y sus citas deben coincidir.

## Qué no está en este repositorio

Se han quitado algunos archivos por su tamaño o porque pueden contener datos personales.
Están en `.gitignore`.

| Qué falta | Por qué | Cómo obtenerlo |
|---|---|---|
| `data/raw/`: ZIP de PLACSP, pliegos en PDF y listados autonómicos (unos 250 MB) | Un ZIP pesa 182 MB y GitHub no admite archivos de más de 100 MB. Además, los PDF pueden incluir nombres y firmas de personas | Descargarlos de las fuentes oficiales con los pasos de «Cómo repetirlo» y `DESCARGAS_PENDIENTES.md`. `organizar_descargas.py` comprueba sus huellas SHA-1 oficiales |
| `data/texto/` y las carpetas `texto/` de los pilotos | Son copias del texto de los PDF, con el mismo problema | Se regeneran con `scripts/leer_pdf.py` |
| `automatizacion/trabajo/` (salvo `prueba.xlsx`) | Descargas, imágenes de páginas y archivos intermedios del prototipo (unos 29 MB) | Se regeneran al ejecutar `automatizacion/automatizar.py` |
| `.venv/` y cachés | Entorno local de Python | `pip install -r requirements.txt` |

Para publicar también se hicieron dos cambios mínimos, que no afectan a los resultados:
en un veredicto (`data/verificacion/962_2026.json`) se sustituyó la ruta de un archivo
temporal del ordenador del autor, y en los registros de descartes, los nombres de dos
ingenieros que aparecían en el título de una licitación descartada. Por eso las fichas citan
documentos (`PCAP`, `PPT`, etc.) que no están aquí: las citas indican el documento y la
página para comprobarlas en la fuente oficial.
"""
    (BASE / "README.md").write_text(texto, encoding="utf-8")


def main():
    listado = leer(DATOS / "listado.json")
    registros = [cargar(c) for c in listado["candidatas"]]
    registros.sort(key=lambda r: (r["lista"] == "Dudosa", r["situacion"] == "Documentación incompleta",
                                  r["c"]["expediente"]))
    total = listado["resumen"]
    resumen = [["Licitaciones únicas del día analizadas", total["universo_unico"]],
               ["Pasan a la revisión de materia", total["preseleccionadas"]],
               ["Descartadas (incluye las apartadas por fecha)", total["descartes"]],
               ["Apartadas porque su fecha oficial es otra", total["apartadas_por_fecha_oficial"]],
               ["Candidatas en el Excel", len(registros)],
               ["  Lista principal", sum(r["lista"] == "Principal" for r in registros)],
               ["  Dudosas por materia o fecha", sum(r["lista"] == "Dudosa" for r in registros)]]
    resumen += [["Estado: " + s, sum(r["situacion"] == s for r in registros)] for s in COLORES]
    resumen.append(["Candidatas con algún campo para revisar o sin ficha",
                    sum(bool(r["dudas"]) or r["ficha"] is None for r in registros)])
    assert len(registros) + total["descartes"] == total["universo_unico"], "Los totales no cuadran"
    crear_excel(registros, listado["apartadas_por_fecha"], resumen)
    crear_readme(registros, resumen)
    for concepto, cantidad in resumen:
        print(f"{concepto}: {cantidad}")


if __name__ == "__main__":
    main()
