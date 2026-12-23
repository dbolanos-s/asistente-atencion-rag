"""API HTTP. Cada ruta valida la entrada y delega; la lógica está en los demás módulos."""

import re
from collections.abc import Iterator
from contextlib import asynccontextmanager
from dataclasses import asdict
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse
from psycopg import Connection
from pydantic import BaseModel, Field

from app import documentos, tickets
from app.asistente import Asistente, gasto_total
from app.config import Config, obtener_config
from app.db import comprobar_embedder, crear_pool
from app.fabrica import crear_asistente

TAMANO_MAXIMO = 200_000
ORIGENES_PERMITIDOS = {"http://localhost:5175", "http://127.0.0.1:5175"}


class PreguntaEntrada(BaseModel):
    pregunta: str = Field(min_length=3, max_length=500)


class TicketEntrada(BaseModel):
    estado: Literal["abierto", "en_curso", "resuelto"]
    nota: str = Field(default="", max_length=1000)


class PruebaEntrada(BaseModel):
    ticket_ids: list[int] = Field(min_length=1, max_length=20)


def crear_app(config: Config | None = None, asistente: Asistente | None = None) -> FastAPI:
    @asynccontextmanager
    async def ciclo(app: FastAPI):
        ajustes = config or obtener_config()
        app.state.asistente = asistente or crear_asistente(ajustes)
        with crear_pool(ajustes.database_url) as pool:
            with pool.connection() as conexion:
                comprobar_embedder(conexion, app.state.asistente.embedder.nombre)
            app.state.pool = pool
            yield

    app = FastAPI(title="Asistente de atención con fuentes", version="0.1.0", lifespan=ciclo)

    @app.middleware("http")
    async def solo_origenes_propios(request: Request, call_next):
        # Sin esto, cualquier página abierta en el navegador podría enviar documentos a la API local.
        origen = request.headers.get("origin")
        propio = f"{request.url.scheme}://{request.url.netloc}"
        if request.method != "GET" and origen and origen not in ORIGENES_PERMITIDOS | {propio}:
            return JSONResponse({"detail": "Origen no permitido"}, status_code=403)
        return await call_next(request)

    registrar_rutas(app)
    return app


def obtener_conexion(request: Request) -> Iterator[Connection]:
    with request.app.state.pool.connection() as conexion:
        yield conexion


def obtener_asistente(request: Request) -> Asistente:
    return request.app.state.asistente


Bd = Annotated[Connection, Depends(obtener_conexion)]
Asis = Annotated[Asistente, Depends(obtener_asistente)]


def _o_404(valor, que: str):
    if not valor:
        raise HTTPException(404, f"No existe ese {que}.")
    return valor


def registrar_rutas(app: FastAPI) -> None:
    # Las funciones son «def» y no «async def»: FastAPI las ejecuta en hilos y la espera de la base
    # o del modelo no bloquea a los demás.
    @app.get("/api/estado")
    def estado(bd: Bd, asistente: Asis):
        return {
            "generador": asistente.generador.nombre,
            "modelo": asistente.generador.modelo,
            "embedder": asistente.embedder.nombre,
            "gasto_usd": gasto_total(bd),
            "limite_gasto_usd": asistente.limite_gasto_usd,
        }

    @app.post("/api/preguntas")
    def preguntar(entrada: PreguntaEntrada, bd: Bd, asistente: Asis):
        if len(entrada.pregunta.strip()) < 3:
            raise HTTPException(422, "Escribe una pregunta.")
        r = asistente.responder(bd, entrada.pregunta)
        return {
            "consulta_id": r.consulta_id,
            "pregunta": r.pregunta,
            "respondida": r.respondida,
            "motivo": r.motivo,
            "frases": [asdict(f) for f in r.frases],
            "ticket_id": r.ticket_id,
            "generador": r.generador,
        }

    @app.get("/api/tickets")
    def listar_tickets(bd: Bd):
        return tickets.listar(bd)

    @app.patch("/api/tickets/{ticket_id}")
    def actualizar_ticket(ticket_id: int, entrada: TicketEntrada, bd: Bd):
        return _o_404(tickets.actualizar(bd, ticket_id, entrada.estado, entrada.nota.strip()), "ticket")

    @app.get("/api/huecos")
    def listar_huecos(bd: Bd, asistente: Asis):
        return tickets.huecos(bd, asistente.embedder.umbral_hueco)

    @app.post("/api/huecos/probar")
    def probar_hueco(entrada: PruebaEntrada, bd: Bd, asistente: Asis):
        return tickets.volver_a_probar(bd, asistente, entrada.ticket_ids)

    @app.get("/api/documentos")
    def listar_documentos(bd: Bd):
        return documentos.listar(bd)

    @app.get("/api/documentos/{documento_id}")
    def ver_documento(documento_id: int, bd: Bd):
        return _o_404(documentos.obtener(bd, documento_id), "documento")

    @app.post("/api/documentos", status_code=201)
    def cargar_documento(archivo: UploadFile, bd: Bd, asistente: Asis, reemplazar: bool = False):
        nombre, _, extension = (archivo.filename or "").rpartition(".")
        nombre = re.sub(r"[^\w-]+", "-", nombre).strip("-").lower()[:80]
        if extension.lower() not in ("md", "txt") or not nombre:
            raise HTTPException(415, "Sube un archivo .md o .txt.")
        if not reemplazar and documentos.existe(bd, nombre):
            raise HTTPException(409, f"Ya hay un documento llamado «{nombre}».")
        datos = archivo.file.read(TAMANO_MAXIMO + 1)
        if len(datos) > TAMANO_MAXIMO:
            raise HTTPException(413, "El archivo pasa de 200 KB. Divídelo en varios.")
        try:
            contenido = datos.decode("utf-8-sig")
            if "\0" in contenido:
                raise HTTPException(422, "El archivo no es texto.")
            return documentos.guardar(bd, asistente.embedder, nombre, contenido)
        except UnicodeDecodeError as error:
            raise HTTPException(422, "Guarda el archivo con codificación UTF-8 y vuelve a subirlo.") from error
        except ValueError as error:
            raise HTTPException(422, str(error)) from error

    @app.post("/api/documentos/{documento_id}/publicar")
    def publicar_documento(documento_id: int, bd: Bd):
        return _o_404(documentos.publicar(bd, documento_id), "documento")

    @app.delete("/api/documentos/{documento_id}", status_code=204)
    def eliminar_documento(documento_id: int, bd: Bd):
        _o_404(documentos.eliminar(bd, documento_id), "documento")


app = crear_app()
