"""El recorrido completo de una pregunta, de principio a fin. Es el archivo central del proyecto."""

import logging
import time
from dataclasses import asdict, dataclass, field
from typing import Literal

import numpy as np
from psycopg import Connection
from psycopg.types.json import Jsonb

from app.busqueda import semantica
from app.embeddings import Embedder
from app.generador import Borrador, ErrorGenerador, Generador
from app.privacidad import ocultar_datos_personales
from app.verificacion import Frase, SinRespaldo, verificar

registro = logging.getLogger(__name__)
Origen = Literal["chat", "reprueba", "evaluacion"]

# Motivos que indican que falta documentación. Los demás son fallas técnicas o respuestas descartadas.
MOTIVOS_DE_HUECO = ("sin_fragmentos_cercanos", "sin_respaldo")


@dataclass(frozen=True)
class Resultado:
    consulta_id: int
    pregunta: str
    respondida: bool
    motivo: str | None
    frases: list[Frase]
    ticket_id: int | None
    generador: str
    # Datos para la evaluación; la API no los expone.
    recuperados: list[dict] = field(default_factory=list)
    borrador: Borrador | None = None
    ms_busqueda: int = 0
    ms_generacion: int = 0


class Asistente:
    def __init__(
        self,
        embedder: Embedder,
        generador: Generador,
        *,
        limite: int = 5,
        umbral: float | None = None,
        limite_gasto_usd: float = 2.0,
    ):
        self.embedder = embedder
        self.generador = generador
        self.limite = limite
        self.umbral = embedder.umbral if umbral is None else umbral
        self.limite_gasto_usd = limite_gasto_usd

    def responder(self, conexion: Connection, pregunta: str, origen: Origen = "chat") -> Resultado:
        # 1. Los datos personales se quitan antes de cualquier otra cosa.
        pregunta = ocultar_datos_personales(pregunta.strip())

        # 2 y 3. Buscar los fragmentos más cercanos en significado.
        inicio = time.perf_counter()
        vector = self.embedder.pregunta(pregunta)
        fragmentos = semantica(conexion, vector, self.limite)
        ms_busqueda = round((time.perf_counter() - inicio) * 1000)
        similitud = fragmentos[0].similitud if fragmentos else 0.0

        motivo: str | None = None
        frases: list[Frase] = []
        borrador: Borrador | None = None
        ms_generacion = 0

        # 4. Filtro A: si nada se parece lo suficiente, no se paga una llamada al modelo.
        if similitud < self.umbral:
            motivo = "sin_fragmentos_cercanos"
        elif self.generador.nombre == "claude" and gasto_total(conexion) >= self.limite_gasto_usd:
            motivo = "limite_de_gasto"
        else:
            # 5. Redactar con citas.
            inicio = time.perf_counter()
            try:
                borrador = self.generador.redactar(pregunta, fragmentos)
            except ErrorGenerador as error:
                registro.warning("El generador falló: %s", error)
                motivo = "error_del_modelo"
            ms_generacion = round((time.perf_counter() - inicio) * 1000)

            # 6. Filtro B: comprobar la evidencia de cada frase.
            if borrador is not None:
                if borrador.interrumpido:
                    motivo = "error_del_modelo"
                elif borrador.sin_respaldo:
                    motivo = "sin_respaldo"
                else:
                    try:
                        frases = verificar(borrador, fragmentos)
                    except SinRespaldo as error:
                        registro.info("Respuesta descartada: %s", error)
                        motivo = error.motivo

        # 7. Registrar y, si no hubo respuesta, crear el ticket en la misma transacción.
        recuperados = [
            {"nombre": f.nombre, "seccion": f.seccion, "similitud": round(f.similitud, 4)} for f in fragmentos
        ]
        with conexion.transaction():
            consulta_id = conexion.execute(
                """INSERT INTO consultas (pregunta, origen, resultado, motivo, respuesta, recuperados, similitud,
                       generador, modelo, tokens_entrada, tokens_salida, costo_usd, ms_busqueda, ms_generacion)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id""",
                (
                    pregunta,
                    origen,
                    "derivada" if motivo else "respondida",
                    motivo,
                    Jsonb([asdict(f) for f in frases]) if frases else None,
                    Jsonb(recuperados),
                    similitud,
                    self.generador.nombre,
                    self.generador.modelo,
                    borrador.tokens_entrada if borrador else 0,
                    borrador.tokens_salida if borrador else 0,
                    borrador.costo_usd if borrador else 0,
                    ms_busqueda,
                    ms_generacion,
                ),
            ).fetchone()["id"]
            # Al volver a probar un hueco el ticket ya existe, y la evaluación no debe llenar la bandeja.
            ticket_id = (
                _crear_ticket(conexion, consulta_id, pregunta, motivo, vector) if motivo and origen == "chat" else None
            )
        return Resultado(
            consulta_id, pregunta, motivo is None, motivo, frases, ticket_id, self.generador.nombre,
            recuperados, borrador, ms_busqueda, ms_generacion,
        )  # fmt: skip


def _crear_ticket(conexion: Connection, consulta_id: int, pregunta: str, motivo: str, vector: np.ndarray) -> int:
    return conexion.execute(
        "INSERT INTO tickets (consulta_id, pregunta, motivo, embedding) VALUES (%s, %s, %s, %s) RETURNING id",
        (consulta_id, pregunta, motivo, vector),
    ).fetchone()["id"]


def gasto_total(conexion: Connection) -> float:
    return float(conexion.execute("SELECT COALESCE(sum(costo_usd), 0) AS total FROM consultas").fetchone()["total"])
