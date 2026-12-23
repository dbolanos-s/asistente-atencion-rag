import json

import pytest

from app.config import CARPETA_DOCUMENTOS, CARPETA_EVALUACION
from app.division import dividir


def test_una_seccion_por_fragmento_y_conserva_la_introduccion():
    d = dividir("# Pagos\nTexto inicial.\n\n## Medios\nEfectivo.\n\n## Facturas\nPor correo.")
    assert d.titulo == "Pagos"
    assert [(f.seccion, f.texto) for f in d.fragmentos] == [
        ("Introducción", "Texto inicial."),
        ("Medios", "Efectivo."),
        ("Facturas", "Por correo."),
    ]


def test_una_seccion_larga_se_parte_sin_perder_texto():
    frases = [f"Esta es la frase número {i}." for i in range(60)]
    d = dividir("# T\n## S\n" + " ".join(frases), maximo=300)
    assert len(d.fragmentos) > 1
    assert all(len(f.texto) <= 300 for f in d.fragmentos)
    unido = " ".join(f.texto for f in d.fragmentos)
    assert all(frase in unido for frase in frases)


@pytest.mark.parametrize("contenido", ["", "sin título", "# Solo título", "## Sección sin título\nTexto"])
def test_rechaza_documentos_sin_estructura(contenido):
    with pytest.raises(ValueError):
        dividir(contenido)


def test_acepta_saltos_de_linea_de_windows():
    assert dividir("# T\r\n\r\n## S\r\nHola.").fragmentos[0].texto == "Hola."


def test_las_preguntas_de_prueba_apuntan_a_secciones_que_existen():
    secciones = {
        (ruta.stem, f.seccion): f.texto
        for ruta in CARPETA_DOCUMENTOS.glob("*.md")
        for f in dividir(ruta.read_text(encoding="utf-8")).fragmentos
    }
    preguntas = json.loads((CARPETA_EVALUACION / "prueba.json").read_text(encoding="utf-8"))
    assert sum(p["documento"] is not None for p in preguntas) == 30
    assert sum(p["documento"] is None for p in preguntas) == 10
    for p in preguntas:
        if p["documento"]:
            texto = secciones[(p["documento"], p["seccion"])].lower()
            assert all(h.lower() in texto for h in p["hechos"]), p["id"]
