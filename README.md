# Licitaciones de software, web e IA del 24/11/2026

Reto técnico de Impulsax: encontrar las licitaciones publicadas en España el 24 de
noviembre de 2026 relacionadas con desarrollo web, software e inteligencia artificial,
por menos de 70.000 €, y sacar de los pliegos qué piden, cuánto pagan, el baremo y el cierre.

**Resultado:** [licitaciones_2026-11-24.xlsx](licitaciones_2026-11-24.xlsx). Este README y el
Excel se generan con `scripts/consolidar.py`, así que sus cifras coinciden.

## Resumen

| Concepto | Cantidad |
|---|---:|
| Licitaciones únicas del día analizadas | 861 |
| Pasan a la revisión de materia | 105 |
| Descartadas (incluye las apartadas por fecha) | 840 |
| Apartadas porque su fecha oficial es otra | 6 |
| Candidatas en el Excel | 21 |
|   Lista principal | 13 |
|   Dudosas por materia o fecha | 8 |
| Estado: Verificada: ok | 0 |
| Estado: Verificada: revisar a mano | 20 |
| Estado: Extraída: pendiente de verificar | 0 |
| Estado: Documentación incompleta | 1 |
| Candidatas con algún campo para revisar o sin ficha | 21 |

### Lista principal

| Expediente | Órgano | Tipo | Sin IVA | Estado |
|---|---|---|---:|---|
| `006_26001719` | Institut de Cultura de Barcelona | Servicios de proyectos web | 57 953,80 € | Verificada: revisar a mano |
| `2026-02` | Fundación Vitoria-Gasteiz Araba Mobility Lab-Director Gerente | Desarrollo web y comunicación | 42 000,00 € | Verificada: revisar a mano |
| `2026-065` | Gerencia Calviá 2000 | SaaS y mantenimiento | 60 450,00 € | Verificada: revisar a mano |
| `2026/CO_SSUM/0046` | Ayuntamiento de Vitoria-Gasteiz-Concejala Delegada del Departamento de Modernización de la Administración | Licencias y mantenimiento | 44 628,09 € | Verificada: revisar a mano |
| `2026CONTRA000112` | Teniente de Alcalde de Contratación del Ayuntamiento de Antequera | Licencias | 33 600,00 € | Verificada: revisar a mano |
| `26/ANT/59252` | Rectorado de la Universidad de Sevilla | Licencias | 21 098,00 € | Verificada: revisar a mano |
| `2611MS04` | Corporació Catalana de Mitjans Audiovisuals, SA (CCMA, SA) | Licencias | 22 000,00 € | Verificada: revisar a mano |
| `300/2026/00590` | Área de Gobierno de Cultura, Turismo y Deporte | Plataforma y contenidos digitales | 28 820,96 € | Verificada: revisar a mano |
| `310/26` | Junta de Gobierno del Ayuntamiento de Santander | Licencias y servicios técnicos | 23 170,00 € | Verificada: revisar a mano |
| `8004330008-2026-0011604` | Diputació de Tarragona | SaaS | 57 600,00 € | Verificada: revisar a mano |
| `914787/26` | Àrea Metropolitana de Barcelona | Licencias | 32 793,00 € | Verificada: revisar a mano |
| `CONMIX-0310/2026` | Ajuntament de Reus | Desarrollo e IA | 28 181,76 € | Verificada: revisar a mano |
| `PcPG/2026/829652` | Axencia para a Modernización Tecnolóxica de Galicia (AMTEGA) | Licencias | 24 000,00 € | Verificada: revisar a mano |

### Dudosas por materia o por fecha

| Expediente | Órgano | Tipo | Sin IVA | Estado |
|---|---|---|---:|---|
| `067-26` | Reactivació Badalona, SA. | Alojamiento en la nube | 10 500,00 € | Verificada: revisar a mano |
| `2026000129/SERV/HAC` | Concejalía Delegada de Modernización Administrativa y Digitalización del Ayuntamiento de Burgos | Mantenimiento de software y equipos | 25 200,00 € | Verificada: revisar a mano |
| `26/ANT/54046` | Rectorado de la Universidad de Sevilla | Licencias | 34 500,00 € | Verificada: revisar a mano |
| `55027/2026` | Concejalía Delegada del Ayuntamiento de Eivissa | Mantenimiento de software | 39 669,42 € | Verificada: revisar a mano |
| `962/2026` | Parlamento Vasco-Mesa del Parlamento Vasco | Mantenimiento de equipos y aplicaciones | 45 700,00 € | Verificada: revisar a mano |
| `CONTR/2026/0000000550` | Ferrocarrils de la Generalitat de Catalunya | Analítica web | 30 000,00 € | Verificada: revisar a mano |
| `LIC_000014/2026` | Consejería Delegada de Servicios Informáticos Local de Menorca, S.A. | Equipos y licencias | 15 185,56 € | Verificada: revisar a mano |
| `0098-26` | Dirección General de la Ciudad de las Artes y de las Ciencias S.A. | Licencias | 8 420,50 € | Documentación incompleta |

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

**`006_26001719`** · Institut de Cultura de Barcelona

- Importe en el límite: valor estimado de 70.000 € o más (278.178,24 €); con IVA supera los 70.000 € (70.124,10 €, según la fuente).

**`2026-02`** · Fundación Vitoria-Gasteiz Araba Mobility Lab-Director Gerente

- Importe en el límite: valor estimado de 70.000 € o más (84.000,00 € con la prórroga, según el cuadro, p. 1; la ficha oficial indica 42.000,00 €).

**`2026-065`** · Gerencia Calviá 2000

- Importe en el límite: presupuesto sin IVA cercano al límite (60.450,00 €); con IVA supera los 70.000 € (73.144,50 €, según la fuente).

**`2026CONTRA000112`** · Teniente de Alcalde de Contratación del Ayuntamiento de Antequera

- El objeto y el PPT piden AEC Collection, pero otras partes del PCAP y el anuncio hablan de AutoCAD.

**`26/ANT/59252`** · Rectorado de la Universidad de Sevilla

- Falta el anuncio en PDF: el cierre, la fecha y el enlace solo constan en el registro oficial.

**`PcPG/2026/829652`** · Axencia para a Modernización Tecnolóxica de Galicia (AMTEGA)

- Incluye IA: generación asistida de informes «mediante inteligencia artificial» (PCAP p. 2).
- El registro oficial da 29.040 € como importe sin IVA, pero los pliegos dicen que es con IVA. La ficha usa 24.000 € sin IVA (PCAP p. 2).
- El PCAP en castellano lleva la marca «TRADUCIDO»; no se ha comparado con la versión en gallego.
- El PCAP da la hora de cierre (14:00), pero el día solo consta en el registro oficial.
- Los documentos usan la referencia interna AMT-2027-0009.

**`067-26`** · Reactivació Badalona, SA.

- Dudosa por la materia: Alojamiento en la nube del servidor SALTO; no consta suministro de software.
- Dudosa por la fecha. Anuncio de licitación anterior: 16/11/2026 (Perfil del contratante). Posible rectificación o republicación. La API catalana da 24/11/2026 y el feed autonómico de PLACSP no tiene anuncio de licitación de ese día (16/11/2026).

**`2026000129/SERV/HAC`** · Concejalía Delegada de Modernización Administrativa y Digitalización del Ayuntamiento de Burgos

- Dudosa por la materia: Control de presencia y tabletas de firma: mezcla software y equipos.
- La fórmula del precio es literal (PCAP p. 8), pero parece invertida: con sus definiciones, menos baja daría más puntos.
- El PCAP p. 4 da dos importes con IVA: 30.942 € en el texto y 30.492 € en la tabla. La ficha usa el segundo, igual que el anuncio.
- Solo el lote 2 es mantenimiento de software de control horario; el lote 1 es de firma electrónica biométrica.

**`26/ANT/54046`** · Rectorado de la Universidad de Sevilla

- Dudosa por la fecha. Anuncio de licitación anterior: 13/11/2026 (Perfil del contratante). Posible rectificación o republicación.
- Rectificación: el anuncio del 24/11 cambia el cierre del 27/11 al 10/12/2026 (ANUNCIO p. 5). Hay un anuncio de licitación anterior, del 13/11.

**`55027/2026`** · Concejalía Delegada del Ayuntamiento de Eivissa

- Dudosa por la fecha. Anuncio de licitación anterior: 09/11/2026 (Perfil del contratante). Posible rectificación o republicación.
- Rectificación: el anuncio del 24/11 cambia el cierre del 20/11 al 26/11/2026 (ANUNCIO p. 5). Hay un anuncio de licitación anterior, del 09/11. El plazo ya ha terminado.

**`962/2026`** · Parlamento Vasco-Mesa del Parlamento Vasco

- Dudosa por la materia: El título incluye aplicaciones, pero los lotes parecen de infraestructura.

**`CONTR/2026/0000000550`** · Ferrocarrils de la Generalitat de Catalunya

- Dudosa por la materia: Analítica de webs, aplicaciones y tiendas en línea; no consta desarrollo ni suministro de software.
- Dudosa por la fecha. Anuncio de licitación anterior: 05/11/2026 (Perfil del contratante). Posible rectificación o republicación. La API catalana da 24/11/2026 y el feed autonómico de PLACSP no tiene anuncio de licitación de ese día (05/11/2026).

**`LIC_000014/2026`** · Consejería Delegada de Servicios Informáticos Local de Menorca, S.A.

- Dudosa por la materia: Sobre todo equipos; el lote 4 es una licencia de AutoCAD LT.
- Solo el lote 4 es software: una licencia de AutoCAD LT, 1.500 € sin IVA. El resto son equipos y accesorios.

**`0098-26`** · Dirección General de la Ciudad de las Artes y de las Ciencias S.A.

- Documentación incompleta: falta algún documento al que remiten los pliegos.
- Dudosa por la fecha. No tiene anuncio de licitación: solo pliegos del 24/11/2026. Comprobar si fue una convocatoria pública.
- Procedimiento restringido, basado en un sistema dinámico de adquisición (ANUNCIO p. 1). La fuente no tiene anuncio de licitación: ANUNCIO.pdf es el Documento de Pliegos. La ficha está verificada con los documentos disponibles, pero faltan los del sistema dinámico.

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
