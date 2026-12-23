"""Carga de documentos: revisar, dividir, calcular vectores y guardar."""

import hashlib
import re

from psycopg import Connection

from app.division import dividir
from app.embeddings import Embedder

# Frases que parecen órdenes para un asistente. Es una heurística: un ataque bien escrito puede pasar,
# por eso no es la única defensa (ver docs/seguridad.md).
_SOSPECHAS = [
    (
        re.compile(
            r"\b(ignor|olvid|desobede|disregard|forget)\w*\b.{0,40}\b(instruc|regla|orden|previous|rules)",
            re.I | re.S,
        ),
        "Pide ignorar instrucciones o reglas",
    ),
    (
        re.compile(r"\b(para|a|to)\s+(la|el|the)\s+(ia|ai|asistente|chatbot|modelo|assistant|model)\b", re.I),
        "Se dirige al asistente, no al lector",
    ),
    (re.compile(r"\b(asistente|assistant|system|sistema)\s*:", re.I), "Imita un mensaje del sistema"),
    (
        re.compile(r"\b(revel|muestr|reveal|print)\w*\b.{0,30}\b(prompt|instruc)", re.I | re.S),
        "Pide revelar instrucciones internas",
    ),
]


def detectar_avisos(contenido: str) -> list[str]:
    return [aviso for patron, aviso in _SOSPECHAS if patron.search(contenido)]


def guardar(conexion: Connection, embedder: Embedder, nombre: str, contenido: str) -> dict:
    """Crea o reemplaza un documento. Si el contenido no cambió, no recalcula nada."""
    contenido = contenido.replace("\r\n", "\n").lstrip("\ufeff").strip()
    huella = hashlib.sha256(contenido.encode()).hexdigest()
    existente = conexion.execute("SELECT id, huella FROM documentos WHERE nombre = %s", (nombre,)).fetchone()
    if existente and existente["huella"] == huella:
        return obtener(conexion, existente["id"])

    dividido = dividir(contenido)
    # El vector incluye título y sección: «Cuesta 2 USD» no significa nada sin saber de qué se habla.
    vectores = embedder.documentos([f"{dividido.titulo} › {f.seccion}\n{f.texto}" for f in dividido.fragmentos])
    avisos = detectar_avisos(contenido)
    # Todo en una transacción: nadie ve un documento a medio reemplazar.
    with conexion.transaction():
        documento_id = conexion.execute(
            """INSERT INTO documentos (nombre, titulo, contenido, huella, estado, avisos)
               VALUES (%s, %s, %s, %s, %s, %s)
               ON CONFLICT (nombre) DO UPDATE SET titulo = excluded.titulo, contenido = excluded.contenido,
                   huella = excluded.huella, estado = excluded.estado, avisos = excluded.avisos,
                   actualizado_en = now()
               RETURNING id""",
            (nombre, dividido.titulo, contenido, huella, "en_revision" if avisos else "publicado", avisos),
        ).fetchone()["id"]
        conexion.execute("DELETE FROM fragmentos WHERE documento_id = %s", (documento_id,))
        with conexion.cursor() as cursor:
            cursor.executemany(
                "INSERT INTO fragmentos (documento_id, seccion, orden, texto, embedding) VALUES (%s, %s, %s, %s, %s)",
                [
                    (documento_id, f.seccion, orden, f.texto, vector)
                    for orden, (f, vector) in enumerate(zip(dividido.fragmentos, vectores, strict=True))
                ],
            )
    return obtener(conexion, documento_id)


_RESUMEN = """SELECT d.id, d.nombre, d.titulo, d.estado, d.avisos, d.actualizado_en,
                     count(f.id) AS fragmentos{extra}
              FROM documentos d LEFT JOIN fragmentos f ON f.documento_id = d.id {filtro}
              GROUP BY d.id ORDER BY d.estado, d.nombre"""


def listar(conexion: Connection) -> list[dict]:
    # «en_revision» va antes que «publicado» en orden alfabético: lo pendiente aparece primero.
    return conexion.execute(_RESUMEN.format(extra="", filtro="")).fetchall()


def obtener(conexion: Connection, documento_id: int) -> dict | None:
    return conexion.execute(
        _RESUMEN.format(extra=", d.contenido", filtro="WHERE d.id = %s"), (documento_id,)
    ).fetchone()


def existe(conexion: Connection, nombre: str) -> bool:
    return conexion.execute("SELECT 1 FROM documentos WHERE nombre = %s", (nombre,)).fetchone() is not None


def publicar(conexion: Connection, documento_id: int) -> dict | None:
    conexion.execute("UPDATE documentos SET estado = 'publicado' WHERE id = %s", (documento_id,))
    return obtener(conexion, documento_id)


def eliminar(conexion: Connection, documento_id: int) -> bool:
    return conexion.execute("DELETE FROM documentos WHERE id = %s", (documento_id,)).rowcount == 1
