"""Convierte texto en vectores de 384 números. Textos con significado parecido quedan cerca."""

import hashlib
import re
import unicodedata
from pathlib import Path
from typing import Protocol

import numpy as np

DIMENSIONES = 384


class Embedder(Protocol):
    nombre: str
    # Similitud mínima para considerar que un fragmento puede servir (filtro A).
    umbral: float
    # Similitud mínima entre dos preguntas para tratarlas como el mismo hueco.
    umbral_hueco: float

    def documentos(self, textos: list[str]) -> np.ndarray: ...
    def pregunta(self, texto: str) -> np.ndarray: ...


def _normalizar(vectores: np.ndarray) -> np.ndarray:
    normas = np.linalg.norm(vectores, axis=1, keepdims=True)
    return (vectores / np.where(normas == 0, 1, normas)).astype(np.float32)


class EmbedderE5:
    """multilingual-e5-small cuantizado a int8, ejecutado en la CPU con ONNX Runtime."""

    nombre = "multilingual-e5-small-int8"
    umbral = 0.801  # elegido con datos/evaluacion/calibracion.json, no con las preguntas de prueba
    umbral_hueco = 0.86  # agrupa «¿envían a Perú?» con «¿envían a Colombia?», no con «¿aceptan PayPal?»

    def __init__(self, carpeta: Path):
        import onnxruntime as ort
        from tokenizers import Padding, Tokenizer, Truncation

        if not (carpeta / "model_quantized.onnx").exists():
            raise FileNotFoundError(
                "Falta el modelo de embeddings (unos 135 MB). Ejecuta: uv run python -m app.descargar_modelo"
            )
        tokenizer = Tokenizer.from_file(carpeta / "tokenizer.json")
        tokenizer.truncation = Truncation(max_length=512)
        tokenizer.padding = Padding(pad_id=1, pad_token="<pad>")
        self._tokenizer = tokenizer.compile()
        opciones = ort.SessionOptions()
        opciones.intra_op_num_threads = 2
        self._sesion = ort.InferenceSession(
            str(carpeta / "model_quantized.onnx"), opciones, providers=["CPUExecutionProvider"]
        )
        self._entradas = {entrada.name for entrada in self._sesion.get_inputs()}

    def _calcular(self, textos: list[str]) -> np.ndarray:
        codificados = self._tokenizer.encode_batch(textos)
        ids = np.array([c.ids for c in codificados], dtype=np.int64)
        mascara = np.array([c.attention_mask for c in codificados], dtype=np.int64)
        entradas = {"input_ids": ids, "attention_mask": mascara, "token_type_ids": np.zeros_like(ids)}
        salida = self._sesion.run(None, {k: v for k, v in entradas.items() if k in self._entradas})[0]
        # Promedio de los tokens reales: el relleno no cuenta.
        pesos = mascara[:, :, None]
        return _normalizar((salida * pesos).sum(axis=1) / pesos.sum(axis=1))

    # E5 se entrenó con estos prefijos; sin ellos la búsqueda empeora.
    def documentos(self, textos: list[str]) -> np.ndarray:
        lotes = [textos[i : i + 16] for i in range(0, len(textos), 16)]
        return np.vstack([self._calcular([f"passage: {t}" for t in lote]) for lote in lotes])

    def pregunta(self, texto: str) -> np.ndarray:
        return self._calcular([f"query: {texto}"])[0]


class EmbedderHash:
    """Vector de palabras y trigramas. NO entiende significado: solo sirve para pruebas automáticas."""

    nombre = "hash"
    umbral = 0.12
    umbral_hueco = 0.45

    def _calcular(self, textos: list[str]) -> np.ndarray:
        vectores = np.zeros((len(textos), DIMENSIONES), dtype=np.float32)
        for fila, texto in enumerate(textos):
            plano = unicodedata.normalize("NFD", texto.lower())
            plano = "".join(c for c in plano if not unicodedata.combining(c))
            for palabra in re.findall(r"\w{4,}", plano):
                for rasgo in {palabra, *(palabra[i : i + 4] for i in range(len(palabra) - 3))}:
                    posicion = int.from_bytes(hashlib.md5(rasgo.encode()).digest()[:4], "big") % DIMENSIONES
                    vectores[fila, posicion] += 1
        return _normalizar(vectores)

    def documentos(self, textos: list[str]) -> np.ndarray:
        return self._calcular(textos)

    def pregunta(self, texto: str) -> np.ndarray:
        return self._calcular([texto])[0]
