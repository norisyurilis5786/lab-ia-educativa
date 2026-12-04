"""Genera servidor_colab.ipynb a partir de app.py (única fuente de la lógica)."""
import json
import pathlib

AQUI = pathlib.Path(__file__).parent

INSTALAR = "!pip install -q flask flask-cors pyngrok"

GEMINI = '''from google.colab import userdata   # Secretos de Colab (icono de llave): GEMINI_API_KEY

# Los nombres de los modelos gratuitos de Gemini cambian con el tiempo. Si ves un
# error 404 de Gemini, revisa en AI Studio qué modelos tiene tu clave y cambia solo esto:
MODELO_GEMINI = "gemini-3.5-flash-lite"

try:
    GEMINI_API_KEY = userdata.get('GEMINI_API_KEY')
except Exception:
    GEMINI_API_KEY = None
    print('Sin GEMINI_API_KEY: la pestaña "Cómo aprendo" mostrará solo los consejos del sistema.')

generar_texto = (lambda prompt: llamar_gemini(prompt, GEMINI_API_KEY, MODELO_GEMINI)) if GEMINI_API_KEY else None'''

CARGAR = '''import os
import subprocess
import joblib
import tensorflow as tf

# Los 4 modelos vienen del repositorio de GitHub: no hay que subirlos. Si ya los subiste a /content, se usan esos.
REPO = 'https://github.com/norisyurilis5786/lab-ia-educativa.git'
CARPETA = '/content'
if not os.path.exists('/content/modelo_perros_gatos.h5'):
    CARPETA = '/content/lab-ia-educativa'
    if not os.path.exists(CARPETA):
        subprocess.run(['git', 'clone', '--depth', '1', REPO, CARPETA], check=True)

modelo_pg = tf.keras.models.load_model(CARPETA + '/modelo_perros_gatos.h5', compile=False)
modelo_ad = joblib.load(CARPETA + '/modelo_adaptabilidad.pkl')
categorizador_x = joblib.load(CARPETA + '/ordinal_encoder_x.joblib')
codificador_y = joblib.load(CARPETA + '/label_encoder_y.joblib')

app = crear_app(modelo_pg, modelo_ad, categorizador_x, codificador_y, generar_texto=generar_texto)
print('Modelos cargados desde', CARPETA)'''

ENCENDER = '''import threading
from google.colab import userdata   # Secretos de Colab (icono de llave): NGROK_TOKEN
from pyngrok import ngrok

ngrok.set_auth_token(userdata.get('NGROK_TOKEN'))
ngrok.kill()  # cierra enlaces anteriores
threading.Thread(target=lambda: app.run(port=5000), daemon=True).start()
tunel = ngrok.connect(5000)
print('Copia esta dirección en SERVIDOR de index.html (sin "/" al final):')
print(tunel.public_url)'''

# Comentada a propósito: "Ejecutar todo" corre esta celda y apagaría el servidor recién encendido.
APAGAR = "# Para cerrar el enlace público: quita el # de la línea siguiente y ejecuta solo esta celda.\n# ngrok.kill()"


def _celda(tipo, texto):
    base = {"cell_type": tipo, "metadata": {}, "source": texto.splitlines(keepends=True)}
    if tipo == "code":
        base.update(execution_count=None, outputs=[])
    return base


def construir_cuaderno(codigo_app: str) -> dict:
    return {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {"colab": {"provenance": []}, "kernelspec": {"name": "python3", "display_name": "Python 3"}},
        "cells": [
            _celda("code", INSTALAR),
            _celda("code", codigo_app),
            _celda("code", GEMINI),
            _celda("code", CARGAR),
            _celda("code", ENCENDER),
            _celda("code", APAGAR),
        ],
    }


if __name__ == "__main__":
    codigo = (AQUI / "app.py").read_text(encoding="utf-8")
    destino = AQUI / "servidor_colab.ipynb"
    destino.write_text(json.dumps(construir_cuaderno(codigo), ensure_ascii=False, indent=1), encoding="utf-8")
    print("Generado", destino)
