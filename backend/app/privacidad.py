"""Oculta datos personales de la pregunta antes de guardarla o enviarla al modelo.

Cubre los formatos frecuentes en Ecuador. Es una red de seguridad, no una garantía: un nombre o una
dirección escritos en texto libre pasan sin detectarse.
"""

import re

_REGLAS = [
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "[correo]"),
    (re.compile(r"\bM\d{9}\b", re.IGNORECASE), "[guía]"),
    # Tarjetas: 13 a 19 dígitos, con espacios o guiones entre ellos.
    (re.compile(r"\b\d(?:[ -]?\d){12,18}\b"), "[tarjeta]"),
    # Cédula (10), RUC (13, ya cubierto arriba) y teléfonos con o sin prefijo +593.
    (re.compile(r"(?:\+593[ -]?|\b)\d(?:[ -]?\d){8,11}\b"), "[documento o teléfono]"),
]


def ocultar_datos_personales(texto: str) -> str:
    for patron, reemplazo in _REGLAS:
        texto = patron.sub(reemplazo, texto)
    return texto
