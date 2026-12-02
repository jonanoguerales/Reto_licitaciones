"""Comprueba un veredicto y lo une con las dudas del extractor.

Uso: python -I scripts/combinar_estado.py <ficha.json> <veredicto.json> <salida.json>

Si duda el extractor o el verificador, la licitación queda como "revisar a mano".
Código 1 si el veredicto está incompleto o es incoherente: en ese caso no se guarda nada.
"""
import json
import re
import os
import sys

VEREDICTOS = ("correcto", "dudoso", "incorrecto")
REGISTROS = ("ANUNCIO_JSON", "ANUNCIO_ATOM")  # datos sin PDF: nunca bastan para "correcto"


def campos_esperados(ficha):
    """Un veredicto por campo y por criterio: así los totales se pueden comparar."""
    campos = ["expediente", "organo_contratacion", "titulo", "enlace", "fecha_publicacion",
              "cpv", "que_piden"]
    campos += ["cuanto_pagan." + c for c in ("importe_sin_iva", "importe_con_iva", "duracion",
                                             "prorrogas", "forma_pago")]
    campos += [f"baremo.criterios[{i}]" for i in range(len(ficha["baremo"]["criterios"]))]
    campos += ["baremo." + c for c in ("total_puntos", "formula_precio", "anormalidad", "cita")]
    return campos + ["cierre.fecha_hora", "cierre.lugar_presentacion"]


def solo_registro(cita):
    citas = cita if isinstance(cita, list) else [cita]
    citas = [c for c in citas if isinstance(c, dict)]
    return bool(citas) and all(c.get("doc") in REGISTROS for c in citas)


def comprobar(ficha, veredicto):
    errores = []
    if veredicto.get("expediente") != ficha["expediente"]:
        errores.append("el expediente no coincide")
    campos, esperados = veredicto.get("campos", {}), campos_esperados(ficha)
    errores += [f"falta el veredicto de {c}" for c in esperados if c not in campos]
    errores += [f"campo inesperado: {c}" for c in campos if c not in esperados]
    for campo, v in campos.items():
        if v.get("veredicto") not in VEREDICTOS or not v.get("motivo"):
            errores.append(f"{campo}: falta un veredicto válido o el motivo")
        elif v["veredicto"] == "correcto" and not v.get("cita"):
            errores.append(f"{campo}: es correcto pero no tiene cita")
        elif v["veredicto"] == "correcto" and solo_registro(v["cita"]):
            errores.append(f"{campo}: un registro JSON o Atom no basta para 'correcto'")
    usados = {v.get("veredicto") for v in campos.values()}
    esperado = ("incorrecto" if "incorrecto" in usados else
                "dudoso" if "dudoso" in usados else "ok")
    if veredicto.get("global") != esperado:
        errores.append(f"el global debería ser '{esperado}'")
    return errores


def normalizar_lista(lista, clave):
    """Admite textos sueltos (formato del piloto) y los pasa al formato actual."""
    return [{clave: x} if isinstance(x, str) else x for x in lista]


def combinar(ficha, veredicto):
    revisar = {}
    for campo, v in veredicto["campos"].items():
        if v["veredicto"] != "correcto":
            revisar.setdefault(campo, []).append(f"verificador ({v['veredicto']}): {v['motivo']}")
    for duda in ficha.get("dudas_extractor", []):
        # "citas_basicas.titulo" y "titulo" son el mismo campo: no se cuenta dos veces.
        campo = re.sub(r"^citas_basicas\.", "", duda["campo"])
        revisar.setdefault(campo, []).append("extractor: " + duda["motivo"])
    faltan = ficha.get("documentacion", {}).get("faltan", [])
    contradicciones = normalizar_lista(veredicto.get("contradicciones", []), "descripcion")
    # Los documentos que echa en falta el verificador, separados según si afectan a la ficha.
    ausentes = normalizar_lista(veredicto.get("documentos_que_faltan", []), "documento")
    necesarios = [d for d in ausentes if d.get("necesario_para")]
    return {
        "expediente": ficha["expediente"],
        "estado": "revisar a mano" if revisar or faltan or necesarios or contradicciones else "ok",
        "global_verificador": veredicto["global"],
        "documentacion_incompleta": faltan,
        "faltan_segun_verificador": {
            "necesarios": necesarios,
            "otros_o_sin_clasificar": [d for d in ausentes if not d.get("necesario_para")]},
        "campos_a_revisar": revisar,
        "contradicciones": contradicciones,
    }


def main():
    if len(sys.argv) != 4:
        print(__doc__, file=sys.stderr)
        return 2
    with open(sys.argv[1], encoding="utf-8") as f:
        ficha = json.load(f)
    with open(sys.argv[2], encoding="utf-8") as f:
        veredicto = json.load(f)
    errores = comprobar(ficha, veredicto)
    if errores:
        print(json.dumps(errores, ensure_ascii=False, indent=2))
        return 1
    os.makedirs(os.path.dirname(os.path.abspath(sys.argv[3])), exist_ok=True)
    estado = combinar(ficha, veredicto)
    with open(sys.argv[3], "w", encoding="utf-8") as f:
        json.dump(estado, f, ensure_ascii=False, indent=2)
    print(f"{estado['expediente']}: {estado['estado']}, "
          f"{len(estado['campos_a_revisar'])} campos para revisar")
    return 0


if __name__ == "__main__":
    sys.exit(main())
