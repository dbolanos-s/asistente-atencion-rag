"""Conexión a PostgreSQL y creación del esquema."""

from pathlib import Path

from pgvector.psycopg import register_vector
from psycopg import Connection
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

ESQUEMA = Path(__file__).with_name("esquema.sql")


class EmbedderDistinto(RuntimeError):
    pass


def crear_pool(url: str) -> ConnectionPool:
    # El esquema va primero: register_vector necesita que la extensión ya exista.
    with Connection.connect(url) as conexion:
        conexion.execute(ESQUEMA.read_text(encoding="utf-8"))
    return ConnectionPool(
        url, min_size=1, max_size=5, kwargs={"row_factory": dict_row}, configure=register_vector, open=True
    )


def comprobar_embedder(conexion: Connection, nombre: str) -> None:
    """Impide buscar con un modelo distinto del que calculó los vectores guardados."""
    conexion.execute("INSERT INTO ajustes VALUES ('embedder', %s) ON CONFLICT (clave) DO NOTHING", (nombre,))
    guardado = conexion.execute("SELECT valor FROM ajustes WHERE clave = 'embedder'").fetchone()["valor"]
    if guardado != nombre:
        raise EmbedderDistinto(
            f"Los vectores se calcularon con «{guardado}» y ahora se usa «{nombre}». "
            "Ejecuta: uv run python -m app.semilla --recrear"
        )
