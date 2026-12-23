"""Piezas compartidas por las dos evaluaciones. Usan su propia base para no ensuciar la de la aplicación."""

import json
import math
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import psycopg
from psycopg import Connection

from app import documentos
from app.config import CARPETA_DOCUMENTOS, CARPETA_EVALUACION, Config
from app.db import comprobar_embedder, crear_pool
from app.embeddings import Embedder

RESULTADOS = CARPETA_EVALUACION / "resultados"


def leer(nombre: str) -> list[dict]:
    return json.loads((CARPETA_EVALUACION / nombre).read_text(encoding="utf-8"))


def escribir(ruta: Path, datos) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


@contextmanager
def base_de_evaluacion(config: Config, embedder: Embedder) -> Iterator[Connection]:
    """Crea la base «asistente_eval» desde cero con los documentos de datos/documentos."""
    with psycopg.connect(config.database_url, autocommit=True) as conexion:
        conexion.execute("DROP DATABASE IF EXISTS asistente_eval WITH (FORCE)")
        conexion.execute("CREATE DATABASE asistente_eval")
    url = config.database_url.rpartition("/")[0] + "/asistente_eval"
    with crear_pool(url) as pool, pool.connection() as conexion:
        comprobar_embedder(conexion, embedder.nombre)
        for ruta in sorted(CARPETA_DOCUMENTOS.glob("*.md")):
            documentos.guardar(conexion, embedder, ruta.stem, ruta.read_text(encoding="utf-8"))
        conexion.commit()
        yield conexion


def percentil(valores: list[float], p: float) -> float:
    """Percentil por rango más cercano: devuelve siempre un valor que sí ocurrió."""
    ordenados = sorted(valores)
    return ordenados[max(0, math.ceil(len(ordenados) * p / 100) - 1)] if ordenados else 0.0


def porcentaje(parte: int, total: int) -> str:
    return f"{parte}/{total} ({100 * parte / total:.0f} %)" if total else "sin casos"
