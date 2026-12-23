import pytest

from app.privacidad import ocultar_datos_personales


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("escríbeme a ana.perez@correo.com.ec", "escríbeme a [correo]"),
        ("mi tarjeta es 4111 1111 1111 1111", "mi tarjeta es [tarjeta]"),
        ("mi cédula 0912345678", "mi cédula [documento o teléfono]"),
        ("llama al +593 99 123 4567", "llama al [documento o teléfono]"),
        ("la guía M123456789 no avanza", "la guía [guía] no avanza"),
    ],
)
def test_oculta(texto, esperado):
    assert ocultar_datos_personales(texto) == esperado


@pytest.mark.parametrize("texto", ["pesa 12 kg y mide 50 x 40 x 30", "cuesta 1500 USD", "a las 10:00"])
def test_no_toca_cifras_normales(texto):
    assert ocultar_datos_personales(texto) == texto
