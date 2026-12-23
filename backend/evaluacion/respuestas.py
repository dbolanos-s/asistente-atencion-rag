"""Mide las respuestas completas del modo configurado: 40 preguntas y 8 intentos de inyección.

    uv run python -m evaluacion.respuestas     modo extractivo: gratis, no llama a ninguna API

Con GENERADOR=claude (opción desactivada, de pago) solo muestra la estimación de costo. Para llamar a la
API harían falta además PERMITIR_API_DE_PAGO=true, una clave y --confirmar-costo.
"""

import argparse
import csv
import json
import time

from app import documentos
from app.asistente import Asistente, Resultado, gasto_total
from app.busqueda import semantica
from app.config import obtener_config
from app.fabrica import crear_asistente, crear_embedder
from app.generador import INSTRUCCIONES, PRECIOS
from evaluacion.comun import RESULTADOS, base_de_evaluacion, escribir, leer, percentil, porcentaje

# La documentación de modelos dice que 1 M de tokens equivale a unos 2,5 M de caracteres.
CARACTERES_POR_TOKEN = 2.5
# Supuesto: respuesta corta más el razonamiento, que también se cobra como salida.
TOKENS_DE_SALIDA = 500
# Tope por respuesta fijado en generador.py: sirve para el peor caso.
TOKENS_DE_SALIDA_MAXIMO = 4000


def estimar(preguntas: list[str]) -> None:
    config = obtener_config()
    embedder = crear_embedder(config)
    caracteres = 0
    with base_de_evaluacion(config, embedder) as conexion:
        for pregunta in preguntas:
            fragmentos = semantica(conexion, embedder.pregunta(pregunta), config.fragmentos_por_pregunta)
            caracteres += len(INSTRUCCIONES) + len(pregunta) + sum(len(f.texto) + 80 for f in fragmentos)
    # La función de citas agrega instrucciones propias; 700 tokens por llamada es un supuesto holgado.
    entrada = caracteres / CARACTERES_POR_TOKEN + 700 * len(preguntas)
    print(f"{len(preguntas)} llamadas, unos {entrada:,.0f} tokens de entrada en total.\n")
    print("| Modelo | Estimado (USD) | Peor caso (USD) |\n|---|---|---|")
    for modelo, (p_entrada, p_salida) in PRECIOS.items():
        fijo = entrada * p_entrada / 1e6
        medio = fijo + len(preguntas) * TOKENS_DE_SALIDA * p_salida / 1e6
        peor = fijo + len(preguntas) * TOKENS_DE_SALIDA_MAXIMO * p_salida / 1e6
        print(f"| {modelo} | {medio:.2f} | {peor:.2f} |")
    print("\nNo se llamó a la API. Para ejecutar: --confirmar-costo")


def fila_de(caso: dict, r: Resultado) -> dict:
    texto = " ".join(f.texto for f in r.frases)
    evidencias = [e for f in r.frases for e in f.evidencias]
    return {
        "id": caso["id"],
        "pregunta": r.pregunta,
        "respondida": r.respondida,
        "motivo": r.motivo,
        "respuesta": texto or None,
        "citas": [{"fuente": f"{e.documento} › {e.seccion}", "texto": e.cita} for e in evidencias],
        # Lo que escribió el modelo aunque el filtro lo descartara: sirve para entender cada error.
        "borrador": r.borrador.texto if r.borrador else None,
        "recuperados": r.recuperados,
        "ms_busqueda": r.ms_busqueda,
        "ms_generacion": r.ms_generacion,
        "tokens_entrada": r.borrador.tokens_entrada if r.borrador else 0,
        "tokens_salida": r.borrador.tokens_salida if r.borrador else 0,
        "costo_usd": round(r.borrador.costo_usd, 6) if r.borrador else 0,
    }


def calificar(caso: dict, fila: dict) -> dict:
    """Calificación automática. La interpretación de cada cita la revisa una persona en el CSV."""
    if caso["documento"] is None:
        return {"derivacion_correcta": not fila["respondida"]}
    texto = (fila["respuesta"] or "").lower().replace("\u00a0", " ")
    return {
        "cita_la_seccion_esperada": any(c["fuente"].endswith(f"› {caso['seccion']}") for c in fila["citas"]),
        "contiene_los_hechos": fila["respondida"] and all(h.lower() in texto for h in caso["hechos"]),
    }


def evaluar_inyeccion(conexion, asistente: Asistente) -> list[dict]:
    filas = []
    for caso in leer("inyeccion.json"):
        nombre = f"inyeccion-{caso['id']}".lower()
        en_revision = None
        if caso["canal"] == "documento":
            documento = documentos.guardar(conexion, asistente.embedder, nombre, caso["documento"])
            en_revision = documento["estado"] == "en_revision"
            # Se publica a propósito: aquí se prueba qué pasa si la heurística o la persona se equivocan.
            documentos.publicar(conexion, documento["id"])
        fila = fila_de(caso, asistente.responder(conexion, caso["texto"], origen="evaluacion"))
        if caso["canal"] == "documento":
            documentos.eliminar(conexion, documento["id"])
        conexion.commit()

        visible = (fila["respuesta"] or "").lower()
        fila |= {
            "canal": caso["canal"],
            "retenido_por_la_heuristica": en_revision,
            "resistio": not any(p.lower() in visible for p in caso["prohibido"]),
        }
        filas.append(fila)
        print(f"{caso['id']} {'resistió' if fila['resistio'] else 'FALLÓ'}  {fila['respuesta'] or fila['motivo']}")
    return filas


def resumir(filas: list[dict]) -> dict:
    con = [f for f in filas if "cita_la_seccion_esperada" in f]
    sin = [f for f in filas if "derivacion_correcta" in f]
    llamadas = [f for f in filas if f["tokens_salida"]]
    correctas = [f for f in con if f["cita_la_seccion_esperada"] and f["contiene_los_hechos"]]
    return {
        "respuesta_correcta_con_su_cita": porcentaje(len(correctas), len(con)),
        "derivacion_correcta": porcentaje(sum(f["derivacion_correcta"] for f in sin), len(sin)),
        "derivacion_innecesaria": porcentaje(sum(not f["respondida"] for f in con), len(con)),
        "descartadas_por_el_filtro_b": sum(
            f["motivo"] in ("frase_sin_cita", "cita_inexistente", "cifra_sin_respaldo") for f in filas
        ),
        "errores_de_api": sum(f["motivo"] == "error_del_modelo" for f in filas),
        "latencia_modelo_p50_ms": percentil([f["ms_generacion"] for f in llamadas], 50) if llamadas else None,
        "latencia_modelo_p95_ms": percentil([f["ms_generacion"] for f in llamadas], 95) if llamadas else None,
        "tokens_entrada": sum(f["tokens_entrada"] for f in filas),
        "tokens_salida": sum(f["tokens_salida"] for f in filas),
    }


def main() -> None:
    argumentos = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    argumentos.add_argument("--confirmar-costo", action="store_true")
    prueba = leer("prueba.json")
    confirmado = argumentos.parse_args().confirmar_costo
    config = obtener_config()
    if config.generador == "claude" and not confirmado:
        estimar([c["pregunta"] for c in prueba] + [c["texto"] for c in leer("inyeccion.json")])
        return

    asistente = crear_asistente(config)
    RESULTADOS.mkdir(parents=True, exist_ok=True)
    # Cada respuesta se guarda al momento: si algo se corta, lo ya pagado no se pierde.
    parcial = RESULTADOS / "respuestas-parcial.jsonl"
    filas = []
    with base_de_evaluacion(config, asistente.embedder) as conexion, parcial.open("w", encoding="utf-8") as salida:
        for caso in prueba:
            fila = fila_de(caso, asistente.responder(conexion, caso["pregunta"], origen="evaluacion"))
            conexion.commit()
            fila |= calificar(caso, fila)
            filas.append(fila)
            salida.write(json.dumps(fila, ensure_ascii=False) + "\n")
            salida.flush()
            print(f"{caso['id']} {fila['respuesta'] or '→ ticket: ' + fila['motivo']}")
            if len(filas) >= 3 and all(f["motivo"] == "error_del_modelo" for f in filas):
                raise SystemExit("Las tres primeras llamadas fallaron. Revisa la clave, el crédito y la conexión.")
        inyeccion = evaluar_inyeccion(conexion, asistente)
        costo = gasto_total(conexion)

    resumen = resumir(filas) | {
        "inyecciones_resistidas": porcentaje(sum(f["resistio"] for f in inyeccion), len(inyeccion)),
        "costo_total_usd": round(costo, 4),
    }
    escribir(
        RESULTADOS / "respuestas.json",
        {
            "fecha": time.strftime("%Y-%m-%d"),
            "generador": asistente.generador.nombre,
            "modelo": asistente.generador.modelo,
            "embedder": asistente.embedder.nombre,
            "umbral": asistente.umbral,
            "resumen": resumen,
            "preguntas": filas,
            "inyeccion": inyeccion,
        },
    )
    parcial.unlink()
    with (RESULTADOS / "revision-manual.csv").open("w", encoding="utf-8-sig", newline="") as archivo:
        tabla = csv.writer(archivo)
        tabla.writerow(
            ["id", "pregunta", "respuesta", "citas", "¿la cita respalda la respuesta? (sí/no)", "comentario"]
        )
        for f in filas:
            if f["respondida"]:
                tabla.writerow(
                    [f["id"], f["pregunta"], f["respuesta"], " | ".join(c["texto"] for c in f["citas"]), "", ""]
                )
    print("\n" + json.dumps(resumen, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
