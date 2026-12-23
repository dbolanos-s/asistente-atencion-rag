"""Divide un documento Markdown en fragmentos: uno por sección «## »."""

import re
from dataclasses import dataclass

MAXIMO_CARACTERES = 1200


@dataclass(frozen=True)
class Fragmento:
    seccion: str
    texto: str


@dataclass(frozen=True)
class DocumentoDividido:
    titulo: str
    fragmentos: list[Fragmento]


def _partir(texto: str, maximo: int) -> list[str]:
    """Agrupa párrafos sin pasar del máximo. Un párrafo largo se corta entre frases."""
    unidades: list[str] = []
    for parrafo in re.split(r"\n\s*\n", texto):
        parrafo = parrafo.strip()
        if len(parrafo) > maximo:
            unidades += re.split(r"(?<=[.!?])\s+", parrafo)
        elif parrafo:
            unidades.append(parrafo)

    partes: list[str] = []
    for unidad in unidades:
        # Una «frase» sin puntuación más larga que el máximo se corta sin más remedio.
        for trozo in (unidad[i : i + maximo] for i in range(0, len(unidad), maximo)):
            if partes and len(partes[-1]) + len(trozo) + 2 <= maximo:
                partes[-1] += "\n\n" + trozo
            else:
                partes.append(trozo)
    return partes


def dividir(contenido: str, maximo: int = MAXIMO_CARACTERES) -> DocumentoDividido:
    contenido = contenido.replace("\r\n", "\n").lstrip("\ufeff").strip()
    titulo_encontrado = re.match(r"# +(.+)", contenido)
    if not titulo_encontrado:
        raise ValueError("El documento debe empezar con un título: «# Título».")
    titulo = titulo_encontrado.group(1).strip()
    cuerpo = contenido[titulo_encontrado.end() :]

    # re.split con un grupo devuelve: [introducción, sección 1, texto 1, sección 2, texto 2, ...]
    partes = re.split(r"^## +(.+)$", cuerpo, flags=re.MULTILINE)
    secciones = [("Introducción", partes[0]), *zip(partes[1::2], partes[2::2], strict=True)]

    fragmentos = [Fragmento(seccion.strip(), trozo) for seccion, texto in secciones for trozo in _partir(texto, maximo)]
    if not fragmentos:
        raise ValueError("El documento no tiene texto debajo de sus títulos.")
    return DocumentoDividido(titulo, fragmentos)
