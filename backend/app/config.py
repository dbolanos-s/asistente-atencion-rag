"""Configuración leída del .env de la raíz del repositorio."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

RAIZ = Path(__file__).resolve().parents[2]
CARPETA_DOCUMENTOS = RAIZ / "datos" / "documentos"
CARPETA_EVALUACION = RAIZ / "datos" / "evaluacion"
CARPETA_MODELO = RAIZ / "backend" / "modelos" / "multilingual-e5-small"


class Config(BaseSettings):
    model_config = SettingsConfigDict(env_file=RAIZ / ".env", extra="ignore")

    database_url: str
    generador: Literal["extractivo", "claude"] = "extractivo"
    # Seguro aparte: sin esto en true, GENERADOR=claude no arranca aunque haya una clave.
    permitir_api_de_pago: bool = False
    anthropic_api_key: SecretStr = SecretStr("")
    modelo_claude: str = "claude-opus-5-6"
    esfuerzo_claude: Literal["low", "medium", "high"] = "low"
    limite_gasto_usd: float = 2.0
    embedder: Literal["e5", "hash"] = "e5"
    # Cuántos fragmentos se entregan al modelo.
    fragmentos_por_pregunta: int = 5
    # None: se usa el umbral calibrado del embedder (ver embeddings.py).
    umbral_similitud: float | None = None


@lru_cache
def obtener_config() -> Config:
    return Config()
