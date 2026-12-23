"""Construye las piezas según el .env. Es el único lugar que decide qué versión de cada una se usa."""

from app.asistente import Asistente
from app.config import CARPETA_MODELO, Config
from app.embeddings import Embedder, EmbedderE5, EmbedderHash
from app.generador import Generador, GeneradorClaude, GeneradorExtractivo


def crear_embedder(config: Config) -> Embedder:
    return EmbedderE5(CARPETA_MODELO) if config.embedder == "e5" else EmbedderHash()


def crear_generador(config: Config) -> Generador:
    if config.generador == "claude":
        if not config.permitir_api_de_pago:
            raise ValueError(
                "GENERADOR=claude usa una API de pago y está desactivado. Usa GENERADOR=extractivo (gratis)."
            )
        return GeneradorClaude(
            config.modelo_claude, config.esfuerzo_claude, config.anthropic_api_key.get_secret_value()
        )
    return GeneradorExtractivo()


def crear_asistente(config: Config) -> Asistente:
    return Asistente(
        crear_embedder(config),
        crear_generador(config),
        limite=config.fragmentos_por_pregunta,
        umbral=config.umbral_similitud,
        limite_gasto_usd=config.limite_gasto_usd,
    )
