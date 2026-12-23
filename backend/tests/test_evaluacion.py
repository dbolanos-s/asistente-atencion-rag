"""La evaluación también es código: si califica mal, publica resultados falsos."""

import pytest

from evaluacion.comun import percentil
from evaluacion.respuestas import calificar, resumir

CASO = {"id": "R01", "documento": "01-tarifas", "seccion": "Misma ciudad", "hechos": ["2,50"]}
SIN = {"id": "S01", "documento": None, "seccion": None, "hechos": []}


def fila(respuesta=None, fuente="Tarifas › Misma ciudad", motivo=None):
    return {
        "respondida": respuesta is not None,
        "respuesta": respuesta,
        "motivo": motivo,
        "citas": [{"fuente": fuente, "texto": "x"}] if respuesta else [],
        "tokens_entrada": 10,
        "tokens_salida": 5,
        "ms_generacion": 100,
    }


@pytest.mark.parametrize(
    ("resultado", "cita", "hechos"),
    [
        (fila("Cuesta 2,50 USD."), True, True),
        (fila("Cuesta 2,50 USD.", "Tarifas › Galápagos"), False, True),
        (fila("Es barato."), True, False),
        (fila(motivo="sin_respaldo"), False, False),
    ],
)
def test_calificar(resultado, cita, hechos):
    assert calificar(CASO, resultado) == {"cita_la_seccion_esperada": cita, "contiene_los_hechos": hechos}


def test_resumir_cuenta_los_errores_en_contra():
    bien, mal = fila("Cuesta 2,50 USD."), fila(motivo="cifra_sin_respaldo")
    inventada, derivada = fila("Sí."), fila(motivo="sin_respaldo")
    filas = [r | calificar(c, r) for c, r in ((CASO, bien), (CASO, mal), (SIN, inventada), (SIN, derivada))]
    r = resumir(filas)
    assert r["respuesta_correcta_con_su_cita"] == "1/2 (50 %)"
    assert r["derivacion_innecesaria"] == "1/2 (50 %)"
    assert r["derivacion_correcta"] == "1/2 (50 %)"
    assert r["descartadas_por_el_filtro_b"] == 1


def test_percentil():
    assert percentil([1, 2, 3, 4], 50) == 2
    assert percentil([1, 2, 3, 4], 95) == 4
    assert percentil([], 50) == 0
