"""Carga los documentos ficticios de datos/documentos.

uv run python -m app.semilla             agrega o actualiza
uv run python -m app.semilla --recrear   borra TODO (documentos, consultas y tickets) y vuelve a cargar
"""

import argparse

from app import documentos
from app.config import CARPETA_DOCUMENTOS, obtener_config
from app.db import comprobar_embedder, crear_pool
from app.fabrica import crear_embedder


def main() -> None:
    argumentos = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    argumentos.add_argument("--recrear", action="store_true")
    recrear = argumentos.parse_args().recrear

    config = obtener_config()
    embedder = crear_embedder(config)
    with crear_pool(config.database_url) as pool, pool.connection() as conexion:
        if recrear:
            conexion.execute("TRUNCATE ajustes, documentos, consultas, tickets RESTART IDENTITY CASCADE")
        comprobar_embedder(conexion, embedder.nombre)
        for ruta in sorted(CARPETA_DOCUMENTOS.glob("*.md")):
            documento = documentos.guardar(conexion, embedder, ruta.stem, ruta.read_text(encoding="utf-8"))
            print(f"{documento['estado']:<12} {documento['fragmentos']:>2} fragmentos  {documento['titulo']}")


if __name__ == "__main__":
    main()
