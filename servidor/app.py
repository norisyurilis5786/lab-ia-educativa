"""Servidor Flask: modelos de perros/gatos y de adaptabilidad del estudiante.

Se ejecuta en Google Colab. La misma lógica se prueba localmente con modelos falsos
(ver fakes.py), por eso los modelos se inyectan en crear_app().
"""
import io

import cv2
import numpy as np
import pandas as pd
import requests
from flask import Flask, abort, jsonify, request
from flask_cors import CORS
from PIL import Image
from werkzeug.exceptions import HTTPException

TAMANO_IMG = 100  # tamaño con el que se entrenó el modelo de perros y gatos
MAX_PIXELES = 50_000_000  # un PNG de pocos KB puede declarar miles de millones de píxeles y agotar la RAM

# Mismo orden con el que se entrenó el modelo de adaptabilidad.
COLUMNAS = [
    "Gender", "Age", "Education Level", "Institution Type",
    "IT Student", "Location", "Load-shedding", "Financial Condition",
    "Internet Type", "Network Type", "Class Duration", "Self Lms", "Device",
]


class ErrorEntrada(ValueError):
    """Dato del cliente inválido. Se responde 400 con el mensaje."""


def preparar_imagen(datos: bytes) -> np.ndarray:
    """Bytes de una foto -> lote (1, 100, 100, 3) RGB con valores 0-1."""
    if not datos:
        raise ErrorEntrada("La imagen está vacía.")
    try:
        ancho, alto = Image.open(io.BytesIO(datos)).size  # lee solo la cabecera, no decodifica
    except OSError:  # incluye UnidentifiedImageError
        raise ErrorEntrada("No se pudo leer la imagen. Usa JPG o PNG.")
    except Image.DecompressionBombError:  # Pillow la corta sola desde ~358 Mpx
        raise ErrorEntrada("La imagen es demasiado grande. Usa una foto de hasta 50 megapíxeles.")
    if ancho * alto > MAX_PIXELES:
        raise ErrorEntrada("La imagen es demasiado grande. Usa una foto de hasta 50 megapíxeles.")
    imagen = cv2.imdecode(np.frombuffer(datos, dtype=np.uint8), cv2.IMREAD_COLOR)
    if imagen is None:
        raise ErrorEntrada("No se pudo leer la imagen. Usa JPG o PNG.")
    imagen = cv2.cvtColor(imagen, cv2.COLOR_BGR2RGB)  # OpenCV lee en BGR
    imagen = cv2.resize(imagen, (TAMANO_IMG, TAMANO_IMG))
    return np.expand_dims(imagen / 255.0, axis=0)  # el modelo espera un "lote"


def resultado_perro_gato(prob_perro: float) -> dict:
    prob_gato = 1 - prob_perro
    if prob_perro > 0.5:
        etiqueta, confianza = "perro", prob_perro
    else:
        etiqueta, confianza = "gato", prob_gato
    return {
        "etiqueta": etiqueta,
        "confianza": confianza,
        "prob_perro": prob_perro,
        "prob_gato": prob_gato,
    }


def armar_tabla(datos) -> pd.DataFrame:
    """JSON del formulario -> tabla de 1 fila con las columnas en el orden del modelo."""
    if not isinstance(datos, dict):
        raise ErrorEntrada("Se esperaba un objeto JSON con las 13 respuestas.")
    faltan = [c for c in COLUMNAS if c not in datos]
    if faltan:
        raise ErrorEntrada("Faltan campos: " + ", ".join(faltan))
    no_texto = [c for c in COLUMNAS if not isinstance(datos[c], str)]
    if no_texto:
        raise ErrorEntrada("Estos campos deben ser texto: " + ", ".join(no_texto))
    return pd.DataFrame([datos])[COLUMNAS]


# ---------- Parte B: sistema basado en conocimiento (SBC) + Gemini ----------
NOMBRES_ESTILO = {"V": "visual", "A": "auditivo"}
NIVELES = ("High", "Moderate", "Low")
EDADES = ("1-5", "6-10", "11-15", "16-20", "21-25", "26-30")

# Reglas "si pasa esto, entonces agrega este consejo". Datos en vez de cadenas de if.
CONSEJO_ESTILO = {
    "V": "Aprende mejor con imágenes: recomienda mapas mentales, diagramas y videos cortos.",
    "A": "Aprende mejor escuchando: recomienda podcasts, audios y explicar en voz alta.",
}
CONSEJO_NIVEL = {
    "Low": "Le cuesta adaptarse a lo virtual: usa pasos muy pequeños y un tono motivador.",
    "Moderate": "Se adapta de forma moderada: incluye una rutina clara de estudio.",
    "High": "Se adapta bien a lo virtual: puede proponerse retos más avanzados.",
}
_MUY_JOVEN = "Es muy joven: usa frases muy simples, ejemplos de la vida diaria y actividades de pocos minutos."
_ADULTO = "Es un adulto joven: relaciona los ejemplos con sus estudios y su trabajo, con vocabulario más técnico."
CONSEJO_EDAD = {
    "1-5": _MUY_JOVEN,
    "6-10": _MUY_JOVEN,
    "11-15": "Está en edad escolar: usa ejemplos de juegos y aplicaciones que conoce, en pasos cortos.",
    "16-20": "Está en secundaria o inicio de la universidad: usa ejemplos de las plataformas y apps que usa a diario.",
    "21-25": _ADULTO,
    "26-30": _ADULTO,
}


def decidir_estilo(letras) -> str:
    """Cuenta V y A y devuelve la que gana; en empate gana V (visual)."""
    return "V" if letras.count("V") >= letras.count("A") else "A"


def aplicar_reglas(estilo, nivel, edad) -> list:
    consejos = [CONSEJO_ESTILO[estilo]]
    if nivel in CONSEJO_NIVEL:  # el nivel puede faltar si no usó la pestaña de adaptabilidad
        consejos.append(CONSEJO_NIVEL[nivel])
    consejos.append(CONSEJO_EDAD[edad])
    return consejos


def armar_prompt(consejos) -> str:
    lista = "\n".join("- " + c for c in consejos)
    return (
        "Eres un tutor amable. Habla en español, de tú, con frases sencillas.\n"
        "Datos del estudiante:\n"
        f"{lista}\n\n"
        "Tarea: recomienda cómo aprender 'sistemas inteligentes aplicados a la "
        "educación' (tutores inteligentes, sistemas de recomendación, analítica "
        "del aprendizaje y chatbots educativos). Da entre 4 y 5 pasos concretos "
        "adaptados a su estilo, con un ejemplo en cada paso. "
        "Máximo 200 palabras, sin introducciones largas."
    )


def validar_recomendacion(datos):
    """JSON de la página -> (respuestas, nivel, edad) o ErrorEntrada."""
    if not isinstance(datos, dict):
        raise ErrorEntrada("Se esperaba un objeto JSON con respuestas, nivel y edad.")
    respuestas = datos.get("respuestas")
    if (not isinstance(respuestas, list) or len(respuestas) != 5
            or any(r not in NOMBRES_ESTILO for r in respuestas)):
        raise ErrorEntrada("'respuestas' debe ser una lista de 5 letras, V o A.")
    nivel = datos.get("nivel")
    if nivel is not None and nivel not in NIVELES:
        raise ErrorEntrada("'nivel' debe ser High, Moderate, Low o null.")
    edad = datos.get("edad")
    if edad not in EDADES:
        raise ErrorEntrada("'edad' debe ser uno de: " + ", ".join(EDADES))
    return respuestas, nivel, edad


def llamar_gemini(prompt, clave, modelo, post=requests.post) -> str:
    """Envía el prompt a la API de Gemini y devuelve el texto. Lanza si algo falla."""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent"
    cabecera = {"Content-Type": "application/json", "x-goog-api-key": clave}  # la clave va en cabecera, no en la URL
    cuerpo = {"contents": [{"parts": [{"text": prompt}]}]}
    respuesta = post(url, headers=cabecera, json=cuerpo, timeout=30)
    respuesta.raise_for_status()
    partes = respuesta.json()["candidates"][0]["content"]["parts"]
    texto = "".join(p.get("text", "") for p in partes if not p.get("thought")).strip()
    if not texto:
        raise ValueError("Gemini devolvió una respuesta vacía.")
    return texto


MAX_BYTES_IMAGEN = 5 * 1024 * 1024  # evita subidas enormes


def crear_app(modelo_pg, modelo_ad, categorizador_x, codificador_y, generar_texto=None) -> Flask:
    """Arma el servidor con los modelos ya cargados (se cargan una sola vez, afuera)."""
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = MAX_BYTES_IMAGEN
    CORS(app)  # ponytail: abierto para el curso; en hosting real limitar a la URL de la página

    @app.errorhandler(ErrorEntrada)
    def _entrada_invalida(e):
        return jsonify(error=str(e)), 400

    @app.errorhandler(Exception)
    def _error(e):
        if isinstance(e, HTTPException):
            return jsonify(error=e.description), e.code
        app.logger.exception("Error no controlado")
        return jsonify(error="Error interno del servidor."), 500

    @app.route("/<path:_ruta>", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
    def _ruta_desconocida(_ruta):
        # Sin esto, pedir una ruta que no existe falla en el preflight (OPTIONS) y la
        # página lo muestra como "sin conexión" en vez de 404 (p. ej. Colab sin reiniciar).
        if request.method == "OPTIONS":
            return "", 204
        abort(404)

    @app.get("/")
    def inicio():
        return jsonify(mensaje="Servidor activo")

    @app.post("/api/perros-gatos")
    def perros_gatos():
        archivo = request.files.get("imagen")
        if archivo is None:
            raise ErrorEntrada("Falta el archivo en el campo 'imagen'.")
        lote = preparar_imagen(archivo.read())
        prob_perro = float(modelo_pg.predict(lote)[0][0])
        return jsonify(resultado_perro_gato(prob_perro))

    @app.post("/api/adaptabilidad")
    def adaptabilidad():
        tabla = armar_tabla(request.get_json(silent=True))
        try:
            numerica = categorizador_x.transform(tabla)
        except ValueError:
            raise ErrorEntrada("Algún valor del formulario no está en el catálogo del modelo.")
        nivel = codificador_y.inverse_transform(modelo_ad.predict(numerica))[0]
        probabilidades = modelo_ad.predict_proba(numerica)[0]
        niveles = codificador_y.inverse_transform(modelo_ad.classes_.astype(int))
        return jsonify(
            nivel=str(nivel),
            probabilidades=[{"nivel": str(n), "prob": float(p)}
                            for n, p in zip(niveles, probabilidades)],
        )

    @app.post("/api/recomendacion")
    def recomendacion():
        respuestas, nivel, edad = validar_recomendacion(request.get_json(silent=True))
        estilo = decidir_estilo(respuestas)
        consejos = aplicar_reglas(estilo, nivel, edad)
        prompt = armar_prompt(consejos)
        try:
            if generar_texto is None:
                raise RuntimeError("Gemini no está configurado")
            texto, gemini = generar_texto(prompt), True
        except Exception as error:  # límite gratuito, clave mala, sin red...: igual responde el SBC
            app.logger.warning("Gemini no respondió: %s", type(error).__name__)
            texto, gemini = "\n".join("- " + c for c in consejos), False
        return jsonify(estilo=NOMBRES_ESTILO[estilo], recomendacion=texto,
                       prompt=prompt, consejos=consejos, gemini=gemini)

    return app
