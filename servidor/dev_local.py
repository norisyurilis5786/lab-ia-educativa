"""Servidor local de pruebas: puerto 5000.

Adaptabilidad usa los modelos REALES (scikit-learn). Perros/gatos y (sin GEMINI_API_KEY) Gemini son FALSOS porque
TensorFlow no está instalado localmente: sirve solo para probar la página.
"""
import os
import pathlib
import warnings

import joblib

from app import crear_app, llamar_gemini
from fakes import FakePerrosGatos

RAIZ = pathlib.Path(__file__).parent.parent
with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    ad = joblib.load(RAIZ / "modelo_adaptabilidad.pkl")
    x = joblib.load(RAIZ / "ordinal_encoder_x.joblib")
    y = joblib.load(RAIZ / "label_encoder_y.joblib")

TEXTO_FALSO = (
    "Como aprendes mejor escuchando, estos pasos te ayudarán:\n\n"
    "1. **Escucha podcasts cortos:** pon un episodio de 10 minutos en el bus.\n"
    "2. **Explica en voz alta:** cuéntale a un amigo qué es un chatbot educativo.\n"
    "3. Sigue una rutina clara: lunes y jueves, 20 minutos de audio."
)


def generar_texto_falso(prompt):
    if os.environ.get("FALLA_GEMINI"):
        raise RuntimeError("fallo simulado")
    return TEXTO_FALSO


# Con GEMINI_API_KEY en el entorno se llama a Gemini de verdad; si no, texto simulado.
clave = os.environ.get("GEMINI_API_KEY")
generar_texto = (lambda p: llamar_gemini(p, clave, "gemini-3.5-flash-lite")) if clave else generar_texto_falso

app = crear_app(FakePerrosGatos(0.87), ad, x, y, generar_texto=generar_texto)

if __name__ == "__main__":
    app.run(port=5000)
