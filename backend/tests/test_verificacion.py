"""El filtro B es la garantía principal del proyecto: aquí están sus casos difíciles."""

import pytest

from app.busqueda import Encontrado
from app.generador import Borrador, Cita, Segmento
from app.verificacion import SinRespaldo, verificar

TEXTO = "La caja pequeña cuesta 0,80 USD. La caja grande cuesta 2,10 USD. Se hacen dos intentos."
FRAGMENTOS = [Encontrado(1, 1, "embalaje", "Embalaje", "Venta de cajas", TEXTO, 0.9)]
CITA = Cita(0, "La caja pequeña cuesta 0,80 USD. ")


def rechazo(*segmentos) -> str:
    with pytest.raises(SinRespaldo) as error:
        verificar(Borrador(list(segmentos)), FRAGMENTOS)
    return error.value.motivo


def test_acepta_una_frase_repartida_en_varios_trozos():
    frases = verificar(
        Borrador([Segmento("La caja pequeña "), Segmento("cuesta 0,80 USD", [CITA]), Segmento(".")]),
        FRAGMENTOS,
    )
    assert [f.texto for f in frases] == ["La caja pequeña cuesta 0,80 USD."]
    assert frases[0].evidencias[0].cita == "La caja pequeña cuesta 0,80 USD."


def test_cada_frase_conserva_su_propia_evidencia():
    grande = Cita(0, "La caja grande cuesta 2,10 USD.")
    frases = verificar(
        Borrador(
            [
                Segmento("La pequeña cuesta 0,80 USD.", [CITA]),
                Segmento(" La grande cuesta 2,10 USD.", [grande]),
            ]
        ),
        FRAGMENTOS,
    )
    assert [f.evidencias[0].cita for f in frases] == [CITA.texto.strip(), grande.texto]


def test_un_si_corto_se_une_a_la_frase_siguiente():
    frases = verificar(Borrador([Segmento("Sí. "), Segmento("La pequeña cuesta 0,80 USD.", [CITA])]), FRAGMENTOS)
    assert [f.texto for f in frases] == ["Sí. La pequeña cuesta 0,80 USD."]


def test_rechaza_si_una_sola_frase_no_tiene_cita():
    assert (
        rechazo(
            Segmento("La pequeña cuesta 0,80 USD.", [CITA]),
            Segmento(" También la regalamos los lunes por la tarde."),
        )
        == "frase_sin_cita"
    )


def test_rechaza_una_frase_corta_final_sin_cita():
    assert rechazo(Segmento("La pequeña cuesta 0,80 USD.", [CITA]), Segmento(" Es gratis.")) == "frase_sin_cita"


def test_rechaza_una_cita_que_no_esta_en_el_documento():
    assert rechazo(Segmento("La caja cuesta 0,80 USD.", [Cita(0, "La caja cuesta 0,80")])) == "cita_inexistente"


@pytest.mark.parametrize("posicion", [5, -1])
def test_rechaza_una_cita_a_un_fragmento_que_no_se_entrego(posicion):
    assert rechazo(Segmento("La caja cuesta 0,80 USD.", [Cita(posicion, CITA.texto)])) == "cita_inexistente"


def test_rechaza_una_cifra_que_no_aparece_en_la_cita():
    assert rechazo(Segmento("La pequeña cuesta 0,10 USD.", [CITA])) == "cifra_sin_respaldo"


def test_una_cifra_en_palabras_equivale_a_su_numero():
    cita = Cita(0, "Se hacen dos intentos.")
    assert verificar(Borrador([Segmento("El repartidor hace 2 intentos.", [cita])]), FRAGMENTOS)


def test_rechaza_un_borrador_vacio():
    assert rechazo() == "frase_sin_cita"
