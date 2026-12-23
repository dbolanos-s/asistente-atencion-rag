"""Descarga el modelo de embeddings (unos 135 MB) y comprueba que sea el archivo esperado.

    uv run python -m app.descargar_modelo

Modelo original: intfloat/multilingual-e5-small (licencia MIT). Conversión a ONNX: Xenova.
La revisión y las huellas SHA-256 están fijas para que todos usen exactamente los mismos archivos.
"""

import hashlib
import urllib.request

from app.config import CARPETA_MODELO

REVISION = "761b726dd34fb83930e26aab4e9ac3899aa1fa78"
BASE = f"https://huggingface.co/Xenova/multilingual-e5-small/resolve/{REVISION}"
ARCHIVOS = {
    "onnx/model_quantized.onnx": "f80102d3f2a1229f387d3c81909990d8945513e347b0eab049f7de3c6f98c193",
    "tokenizer.json": "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39",
}


def descargar() -> None:
    CARPETA_MODELO.mkdir(parents=True, exist_ok=True)
    for ruta, esperada in ARCHIVOS.items():
        destino = CARPETA_MODELO / ruta.split("/")[-1]
        if destino.exists() and hashlib.sha256(destino.read_bytes()).hexdigest() == esperada:
            print(f"Ya está: {destino.name}")
            continue
        print(f"Descargando {destino.name}...")
        huella = hashlib.sha256()
        # Se escribe con otro nombre: una descarga cortada no se confunde con el archivo completo.
        temporal = destino.with_suffix(".parcial")
        with urllib.request.urlopen(f"{BASE}/{ruta}", timeout=60) as origen, temporal.open("wb") as salida:
            while bloque := origen.read(1 << 20):
                huella.update(bloque)
                salida.write(bloque)
        if huella.hexdigest() != esperada:
            temporal.unlink()
            raise SystemExit(f"La huella de {destino.name} no coincide. Archivo descartado.")
        temporal.replace(destino)
    print(f"Listo en {CARPETA_MODELO}")


if __name__ == "__main__":
    descargar()
