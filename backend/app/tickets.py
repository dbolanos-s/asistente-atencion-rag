"""Tickets para el equipo y huecos de la documentación."""

import numpy as np
from psycopg import Connection

from app.asistente import MOTIVOS_DE_HUECO, Asistente

_COLUMNAS = "id, pregunta, motivo, estado, nota, creado_en, actualizado_en"


def listar(conexion: Connection) -> list[dict]:
    return conexion.execute(
        f"""SELECT {_COLUMNAS} FROM tickets
            ORDER BY array_position(ARRAY['abierto', 'en_curso', 'resuelto'], estado), id DESC LIMIT 200"""
    ).fetchall()


def actualizar(conexion: Connection, ticket_id: int, estado: str, nota: str) -> dict | None:
    return conexion.execute(
        f"""UPDATE tickets SET estado = %s, nota = %s, actualizado_en = now()
            WHERE id = %s RETURNING {_COLUMNAS}""",
        (estado, nota, ticket_id),
    ).fetchone()


def huecos(conexion: Connection, umbral: float) -> list[dict]:
    """Agrupa los tickets pendientes por falta de documentación.

    Cada ticket entra en el primer grupo cuya pregunta inicial se le parezca; si no hay, abre otro.
    Es más simple que un algoritmo de clustering y alcanza para una bandeja de cientos de tickets.
    """
    filas = conexion.execute(
        """SELECT id, pregunta, embedding FROM tickets
           WHERE estado <> 'resuelto' AND motivo = ANY(%s) ORDER BY id""",
        (list(MOTIVOS_DE_HUECO),),
    ).fetchall()
    grupos: list[tuple[np.ndarray, list[dict]]] = []
    for fila in filas:
        vector = fila.pop("embedding").to_numpy()
        parecido = max(grupos, key=lambda g: float(g[0] @ vector), default=None)
        if parecido and float(parecido[0] @ vector) >= umbral:
            parecido[1].append(fila)
        else:
            grupos.append((vector, [fila]))
    return [
        {"tema": tickets[0]["pregunta"], "tickets": tickets}
        for _, tickets in sorted(grupos, key=lambda g: (-len(g[1]), g[1][0]["id"]))
    ]


def volver_a_probar(conexion: Connection, asistente: Asistente, ticket_ids: list[int]) -> list[dict]:
    """Repite las preguntas de un hueco. Solo se resuelven los tickets que ahora tienen respaldo."""
    filas = conexion.execute(
        "SELECT id, pregunta FROM tickets WHERE id = ANY(%s) AND estado <> 'resuelto' ORDER BY id",
        (ticket_ids,),
    ).fetchall()
    resultados = []
    for fila in filas:
        resultado = asistente.responder(conexion, fila["pregunta"], origen="reprueba")
        fuente = None
        if resultado.respondida:
            evidencia = resultado.frases[0].evidencias[0]
            fuente = f"{evidencia.documento} › {evidencia.seccion}"
            actualizar(conexion, fila["id"], "resuelto", f"Hueco cubierto por: {fuente}")
        resultados.append(
            {
                "ticket_id": fila["id"],
                "pregunta": fila["pregunta"],
                "cubierta": resultado.respondida,
                "fuente": fuente,
                "respuesta": " ".join(f.texto for f in resultado.frases) or None,
            }
        )
    return resultados
