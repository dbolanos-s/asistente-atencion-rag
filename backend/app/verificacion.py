"""Filtro B: comprueba con código, no con otro modelo, que cada frase tenga respaldo.

Qué garantiza: toda frase tiene una cita que existe literalmente en un fragmento, y toda cifra de la
frase aparece en el texto citado.
Qué NO garantiza: que la frase interprete bien la cita. Eso se revisa a mano en la evaluación.
"""

import re
from dataclasses import dataclass

from app.busqueda import Encontrado
from app.generador import Borrador, Cita

_FIN_DE_FRASE = re.compile(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÑ¿¡«\"\d])|\n+")
_CIFRA = re.compile(r"\d+(?:[.,:]\d+)*")
_NUMEROS_EN_PALABRAS = {
    "dos": "2", "tres": "3", "cuatro": "4", "cinco": "5", "seis": "6", "siete": "7", "ocho": "8",
    "nueve": "9", "diez": "10", "once": "11", "doce": "12", "quince": "15", "veinte": "20",
}  # fmt: skip


@dataclass(frozen=True)
class Evidencia:
    fragmento_id: int
    documento_id: int
    documento: str
    seccion: str
    texto: str
    cita: str


@dataclass(frozen=True)
class Frase:
    texto: str
    evidencias: list[Evidencia]


class SinRespaldo(Exception):
    def __init__(self, motivo: str, frase: str):
        super().__init__(f"{motivo}: {frase}")
        self.motivo = motivo


def _cifras(texto: str) -> set[str]:
    cifras = {c.replace(".", ",") for c in _CIFRA.findall(texto)}
    return cifras | {_NUMEROS_EN_PALABRAS[p] for p in re.findall(r"\w+", texto.lower()) if p in _NUMEROS_EN_PALABRAS}


def _separar_frases(texto: str) -> list[tuple[int, int]]:
    """Devuelve inicio y fin de cada frase. Una muy corta («Sí.») se une a la siguiente."""
    limites, inicio = [], 0
    for corte in _FIN_DE_FRASE.finditer(texto):
        limites.append((inicio, corte.start()))
        inicio = corte.end()
    limites.append((inicio, len(texto)))
    limites = [(a, b) for a, b in limites if texto[a:b].strip()]

    unidas: list[tuple[int, int]] = []
    pendiente: int | None = None
    for a, b in limites:
        inicio = a if pendiente is None else pendiente
        corta = len(texto[a:b].split()) <= 4 and not _CIFRA.search(texto[a:b])
        if corta and b != limites[-1][1]:
            pendiente = inicio
            continue
        unidas.append((inicio, b))
        pendiente = None
    return unidas


def _localizar(cita: Cita, fragmentos: list[Encontrado]) -> Evidencia | None:
    texto = cita.texto.strip()
    if not texto or not 0 <= cita.fragmento < len(fragmentos):
        return None
    fragmento = fragmentos[cita.fragmento]
    if texto not in fragmento.texto:
        return None
    return Evidencia(
        fragmento.id, fragmento.documento_id, fragmento.documento, fragmento.seccion, fragmento.texto, texto
    )


def verificar(borrador: Borrador, fragmentos: list[Encontrado]) -> list[Frase]:
    """Devuelve las frases con su evidencia o lanza SinRespaldo si una sola no pasa."""
    # El modelo entrega trozos que no coinciden con las frases: se anota qué tramo cubre cada uno.
    tramos, posicion = [], 0
    for segmento in borrador.segmentos:
        tramos.append((posicion, posicion + len(segmento.texto), segmento.citas))
        posicion += len(segmento.texto)

    frases = []
    for a, b in _separar_frases(borrador.texto):
        texto = borrador.texto[a:b].strip()
        citas = [c for inicio, fin, lista in tramos if inicio < b and fin > a for c in lista]
        evidencias: list[Evidencia] = []
        for cita in citas:
            evidencia = _localizar(cita, fragmentos)
            if evidencia is None:
                raise SinRespaldo("cita_inexistente", texto)
            if evidencia not in evidencias:
                evidencias.append(evidencia)
        if not evidencias:
            raise SinRespaldo("frase_sin_cita", texto)
        if _cifras(texto) - set().union(*(_cifras(e.cita) for e in evidencias)):
            raise SinRespaldo("cifra_sin_respaldo", texto)
        frases.append(Frase(texto, evidencias))
    if not frases:
        raise SinRespaldo("frase_sin_cita", "")
    return frases
