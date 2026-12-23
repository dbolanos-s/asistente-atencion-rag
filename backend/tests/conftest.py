"""Las pruebas usan una base aparte (asistente_test) y nunca llaman a la API ni necesitan el modelo local."""

import httpx2
import psycopg
import pytest
from fastapi.testclient import TestClient

from app import documentos
from app.asistente import Asistente
from app.config import CARPETA_DOCUMENTOS, Config
from app.db import crear_pool
from app.embeddings import EmbedderHash
from app.generador import GeneradorExtractivo
from app.main import crear_app


@pytest.fixture(autouse=True)
def sin_red(monkeypatch):
    """Si una prueba intentara salir a internet, falla en lugar de gastar."""

    def bloquear(*_):
        raise AssertionError("Una prueba intentó usar la red real")

    monkeypatch.setattr(httpx2.HTTPTransport, "handle_request", bloquear)


@pytest.fixture(scope="session")
def url_pruebas() -> str:
    url = Config().database_url
    base, _, _ = url.rpartition("/")
    with psycopg.connect(url, autocommit=True) as conexion:
        conexion.execute("DROP DATABASE IF EXISTS asistente_test WITH (FORCE)")
        conexion.execute("CREATE DATABASE asistente_test")
    return f"{base}/asistente_test"


@pytest.fixture(scope="session")
def pool(url_pruebas):
    with crear_pool(url_pruebas) as pool:
        yield pool


@pytest.fixture
def conexion(pool):
    """Base con los 13 documentos y sin tickets."""
    with pool.connection() as conexion:
        conexion.execute("TRUNCATE ajustes, documentos, consultas, tickets RESTART IDENTITY CASCADE")
        for ruta in sorted(CARPETA_DOCUMENTOS.glob("*.md")):
            documentos.guardar(conexion, EmbedderHash(), ruta.stem, ruta.read_text(encoding="utf-8"))
        conexion.commit()
        yield conexion


@pytest.fixture
def asistente() -> Asistente:
    return Asistente(EmbedderHash(), GeneradorExtractivo())


@pytest.fixture
def api(conexion, asistente, url_pruebas):
    config = Config(database_url=url_pruebas)
    with TestClient(crear_app(config, asistente), base_url="http://127.0.0.1:8010") as cliente:
        yield cliente
