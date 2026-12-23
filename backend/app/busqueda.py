"""Búsqueda de fragmentos. La aplicación usa la semántica; las otras dos existen para compararla."""

from dataclasses import dataclass

import numpy as np
from psycopg import Connection


@dataclass(frozen=True)
class Encontrado:
    id: int
    documento_id: int
    nombre: str
    documento: str
    seccion: str
    texto: str
    similitud: float


_COLUMNAS = "f.id, f.documento_id, d.nombre, d.titulo AS documento, f.seccion, f.texto"
_ORIGEN = "fragmentos f JOIN documentos d ON d.id = f.documento_id WHERE d.estado = 'publicado'"


def semantica(conexion: Connection, vector: np.ndarray, limite: int) -> list[Encontrado]:
    # «<=>» es la distancia coseno de pgvector: 0 es idéntico. La similitud es 1 menos la distancia.
    filas = conexion.execute(
        f"SELECT {_COLUMNAS}, 1 - (f.embedding <=> %(v)s) AS similitud FROM {_ORIGEN} "
        "ORDER BY f.embedding <=> %(v)s, f.id LIMIT %(n)s",
        {"v": vector, "n": limite},
    ).fetchall()
    return [Encontrado(**fila) for fila in filas]


def por_palabras(conexion: Connection, pregunta: str, limite: int) -> list[Encontrado]:
    """Búsqueda de texto de PostgreSQL. Basta con que coincida una palabra; más coincidencias, mejor puesto."""
    filas = conexion.execute(
        f"""WITH q AS (
                SELECT replace(plainto_tsquery('spanish', %(p)s)::text, '&', '|')::tsquery AS consulta
            )
            SELECT {_COLUMNAS}, ts_rank_cd(f.palabras, q.consulta)::float8 AS similitud
            FROM q, {_ORIGEN} AND f.palabras @@ q.consulta
            ORDER BY similitud DESC, f.id LIMIT %(n)s""",
        {"p": pregunta, "n": limite},
    ).fetchall()
    return [Encontrado(**fila) for fila in filas]


def hibrida(conexion: Connection, pregunta: str, vector: np.ndarray, limite: int) -> list[Encontrado]:
    """Combina los dos órdenes con Reciprocal Rank Fusion: suma 1 / (60 + puesto) en cada lista."""
    puntos: dict[int, float] = {}
    por_id: dict[int, Encontrado] = {}
    for lista in (semantica(conexion, vector, 20), por_palabras(conexion, pregunta, 20)):
        for puesto, encontrado in enumerate(lista, start=1):
            puntos[encontrado.id] = puntos.get(encontrado.id, 0) + 1 / (60 + puesto)
            por_id.setdefault(encontrado.id, encontrado)
    return [por_id[i] for i in sorted(puntos, key=lambda i: (-puntos[i], i))[:limite]]
