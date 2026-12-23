"""Mide la búsqueda por separado: ¿aparece la sección correcta entre los primeros resultados? No cuesta dinero.

    uv run python -m evaluacion.recuperacion

El umbral del filtro A se elige con calibracion.json y se informa sobre prueba.json: ajustar y medir con
las mismas preguntas daría un resultado demasiado bueno.
"""

import time

from app.busqueda import Encontrado, hibrida, por_palabras, semantica
from app.config import obtener_config
from app.fabrica import crear_embedder
from evaluacion.comun import RESULTADOS, base_de_evaluacion, escribir, leer, percentil, porcentaje

MARGEN = 0.01


def puesto(encontrados: list[Encontrado], caso: dict) -> int | None:
    for i, e in enumerate(encontrados, start=1):
        if (e.nombre, e.seccion) == (caso["documento"], caso["seccion"]):
            return i
    return None


def main() -> None:
    config = obtener_config()
    embedder = crear_embedder(config)
    if embedder.nombre == "hash":
        raise SystemExit("EMBEDDER=hash no entiende significado: medirlo no diría nada de la búsqueda semántica.")
    calibracion, prueba = leer("calibracion.json"), leer("prueba.json")

    with base_de_evaluacion(config, embedder) as conexion:

        def mejor_similitud(caso: dict) -> float:
            return semantica(conexion, embedder.pregunta(caso["pregunta"]), 1)[0].similitud

        embedder.pregunta("calentamiento")  # la primera ejecución siempre es más lenta
        similitudes = {c["id"]: mejor_similitud(c) for c in calibracion}
        umbral = round(min(similitudes[c["id"]] for c in calibracion if c["documento"]) - MARGEN, 3)

        detalle, tiempos = [], []
        for caso in prueba:
            inicio = time.perf_counter()
            vector = embedder.pregunta(caso["pregunta"])
            sem = semantica(conexion, vector, 5)
            tiempos.append((time.perf_counter() - inicio) * 1000)
            fila = {"id": caso["id"], "pregunta": caso["pregunta"], "similitud": round(sem[0].similitud, 4)}
            if caso["documento"]:
                fila |= {
                    "esperada": f"{caso['documento']} › {caso['seccion']}",
                    "semantica": puesto(sem, caso),
                    "palabras": puesto(por_palabras(conexion, caso["pregunta"], 5), caso),
                    "hibrida": puesto(hibrida(conexion, caso["pregunta"], vector, 5), caso),
                }
            fila["primera"] = f"{sem[0].nombre} › {sem[0].seccion}"
            detalle.append(fila)

    con, sin = [f for f in detalle if "esperada" in f], [f for f in detalle if "esperada" not in f]
    metodos = {}
    print(f"\nModelo: {embedder.nombre}. {len(con)} preguntas con respuesta.\n")
    print("| Método | Puesto 1 | Entre los 3 primeros | Entre los 5 primeros |\n|---|---|---|---|")
    for metodo in ("palabras", "semantica", "hibrida"):
        aciertos = [sum(1 for f in con if f[metodo] and f[metodo] <= k) for k in (1, 3, 5)]
        metodos[metodo] = dict(zip(("en_1", "en_3", "en_5"), aciertos, strict=True))
        print(f"| {metodo} | " + " | ".join(porcentaje(a, len(con)) for a in aciertos) + " |")

    filtro = {
        "umbral_calibrado": umbral,
        "umbral_en_codigo": embedder.umbral,
        "sin_respuesta_frenadas": sum(f["similitud"] < umbral for f in sin),
        "con_respuesta_frenadas_por_error": sum(f["similitud"] < umbral for f in con),
    }
    print(f"\nFiltro A con umbral {umbral} (en el código: {embedder.umbral})")
    print(f"  frena sin respuesta: {porcentaje(filtro['sin_respuesta_frenadas'], len(sin))}")
    print(f"  frena por error:     {porcentaje(filtro['con_respuesta_frenadas_por_error'], len(con))}")
    latencia = {"p50_ms": round(percentil(tiempos, 50), 1), "p95_ms": round(percentil(tiempos, 95), 1)}
    print(f"Latencia de la búsqueda: {latencia}")
    print("\nFallos de la búsqueda semántica (la sección no quedó en el puesto 1):")
    for f in con:
        if f["semantica"] != 1:
            print(
                f"  {f['id']} puesto {f['semantica']}: {f['pregunta']}\n      trajo {f['primera']}; era {f['esperada']}"
            )

    escribir(
        RESULTADOS / "recuperacion.json",
        {
            "fecha": time.strftime("%Y-%m-%d"),
            "embedder": embedder.nombre,
            "metodos": metodos,
            "filtro_a": filtro,
            "latencia": latencia,
            "similitudes_calibracion": {k: round(v, 4) for k, v in similitudes.items()},
            "detalle": detalle,
        },
    )


if __name__ == "__main__":
    main()
