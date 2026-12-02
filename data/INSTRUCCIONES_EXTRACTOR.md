# Instrucciones comunes para los extractores

1. Lee entera `.claude/skills/extraer-pliego/SKILL.md` **desde el disco** (no uses la
   herramienta Skill: puede cargar una versión antigua) y síguela al pie de la letra.
   Para la estructura de la ficha, lee las secciones 4 y 8.3 de
   `plan_licitaciones_code.md`. No leas 8.6 ni 8.10.
2. Usa **todos** los documentos de `data/raw/pliegos/<carpeta>/`. Lee enteros el PPT y,
   si existen, CUADRO, ANEXOS, RECTIFICACION y ANUNCIO. Lee todas las páginas del PCAP
   que afecten a algún campo. Compara todos los documentos entre sí. Si hay una
   RECTIFICACION, comprueba qué cambia y cita los dos documentos.
3. Parte de los datos básicos de `data/listado.json` y compruébalos con los documentos.
4. Texto en `data/texto/<carpeta>/<DOC>/`; ficha en `data/fichas/<carpeta>.json`.
   Temporales, solo en tu carpeta asignada.
5. No abras `data/fase3_anterior/`, `data/piloto_ronda1/`, `data/piloto_ronda2/`,
   `data/listado_anterior/`,
   `data/verificacion/`, `data/estado/`, fichas de otros expedientes ni otras carpetas
   temporales. No uses la red.
6. Ejecuta `.venv/bin/python -I scripts/validar_ficha.py data/fichas/<carpeta>.json`.
   Corrige los errores de formato, **nunca los datos reales**. Si un error se debe al
   propio pliego, déjalo y registra la duda. No modifiques ningún otro fichero.
7. Informe final breve: resultado del validador, campos en `null`, campos con dudas
   (motivo en una línea), documentos que falten y para qué campo, y **qué relación
   tiene el contrato con software, web o IA, con una cita breve y su página**.
8. **Fórmula del precio y baja temeraria: cópialas literalmente y completas, sin
   resumir.** Incluye las definiciones, los umbrales según el número de ofertas, las
   exclusiones al calcular medias y los plazos para justificar la oferta. Comprueba las
   fórmulas en la imagen de la página. Si dos documentos difieren, recoge lo que dice
   cada uno y registra la duda.
9. Lee también las notas al final del ANUNCIO («Donde se decía… ahora se dice…»). Si
   cambian un dato, usa el valor vigente y anota el anterior.
10. No escribas nombres de personas en la ficha, las notas ni las dudas, aunque
    aparezcan en los documentos: indica solo el cargo.
11. Si se te deniega un permiso, no repitas la orden, no la dividas en pasos y no busques
    otra forma de conseguir lo mismo. Sigue con lo demás e indícalo en el informe. La
    copia del texto por páginas (`data/texto/`) es opcional: si no se puede guardar,
    lee los PDF en pantalla. Si se te deniega la propia lectura de los PDF, para.
