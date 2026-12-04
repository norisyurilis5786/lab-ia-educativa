import pytest

from app import (ErrorEntrada, aplicar_reglas, armar_prompt, decidir_estilo,
                 llamar_gemini, validar_recomendacion)

EDADES = ["1-5", "6-10", "11-15", "16-20", "21-25", "26-30"]


# ---------- decidir_estilo ----------
def test_estilo_gana_la_mayoria():
    assert decidir_estilo(["V", "V", "A", "V", "A"]) == "V"
    assert decidir_estilo(["A", "A", "A", "V", "V"]) == "A"


def test_estilo_empate_es_visual():
    assert decidir_estilo(["V", "A"]) == "V"


# ---------- aplicar_reglas ----------
def test_regla_de_estilo():
    assert "imágenes" in aplicar_reglas("V", None, "1-5")[0]
    assert "escuchando" in aplicar_reglas("A", None, "1-5")[0]


@pytest.mark.parametrize("nivel,fragmento", [
    ("Low", "cuesta adaptarse"), ("Moderate", "moderada"), ("High", "bien a lo virtual"),
])
def test_regla_de_nivel(nivel, fragmento):
    assert any(fragmento in c for c in aplicar_reglas("V", nivel, "1-5"))


def test_sin_nivel_no_hay_consejo_de_nivel():
    assert len(aplicar_reglas("V", None, "1-5")) == 2  # estilo + edad


@pytest.mark.parametrize("edad", EDADES)
def test_cada_rango_de_edad_tiene_un_consejo(edad):
    assert len(aplicar_reglas("V", "High", edad)) == 3  # estilo + nivel + edad


def test_edades_distintas_dan_consejos_distintos():
    assert aplicar_reglas("V", None, "1-5")[-1] == aplicar_reglas("V", None, "6-10")[-1]
    assert aplicar_reglas("V", None, "1-5")[-1] != aplicar_reglas("V", None, "16-20")[-1]


# ---------- armar_prompt ----------
def test_prompt_incluye_consejos_y_limite():
    consejos = ["uno", "dos"]
    p = armar_prompt(consejos)
    assert "- uno\n- dos" in p
    assert "Máximo 200 palabras" in p
    assert "sistemas inteligentes aplicados a la educación" in p


# ---------- validar_recomendacion ----------
def ok():
    return {"respuestas": ["V", "A", "V", "V", "A"], "nivel": "Low", "edad": "21-25"}


def test_validar_ok():
    assert validar_recomendacion(ok()) == (["V", "A", "V", "V", "A"], "Low", "21-25")


def test_validar_nivel_null_es_valido():
    d = ok(); d["nivel"] = None
    assert validar_recomendacion(d)[1] is None


@pytest.mark.parametrize("cambio", [
    {"respuestas": ["V"] * 4},
    {"respuestas": ["V", "V", "V", "V", "X"]},
    {"respuestas": "VAVVA"},
    {"nivel": "Z"},
    {"edad": "99"},
    {"edad": None},
])
def test_validar_rechaza_datos_malos(cambio):
    d = ok(); d.update(cambio)
    with pytest.raises(ErrorEntrada):
        validar_recomendacion(d)


@pytest.mark.parametrize("malo", [None, [], "x"])
def test_validar_exige_objeto(malo):
    with pytest.raises(ErrorEntrada):
        validar_recomendacion(malo)


# ---------- llamar_gemini ----------
class Resp:
    def __init__(self, cuerpo, estado=200):
        self._c, self.status_code = cuerpo, estado

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def json(self):
        return self._c


def post_falso(cuerpo, estado=200):
    llamadas = []

    def post(url, headers, json, timeout):
        llamadas.append({"url": url, "headers": headers, "json": json, "timeout": timeout})
        return Resp(cuerpo, estado)

    post.llamadas = llamadas
    return post


def respuesta(*partes):
    return {"candidates": [{"content": {"parts": list(partes)}}]}


def test_gemini_envia_url_cabecera_y_prompt():
    post = post_falso(respuesta({"text": "Hola"}))
    assert llamar_gemini("mi prompt", "CLAVE", "modelo-x", post=post) == "Hola"
    llamada = post.llamadas[0]
    assert llamada["url"].endswith("/v1beta/models/modelo-x:generateContent")
    assert llamada["headers"]["x-goog-api-key"] == "CLAVE"
    assert "CLAVE" not in llamada["url"]  # la clave nunca va en la URL
    assert llamada["json"]["contents"][0]["parts"][0]["text"] == "mi prompt"
    assert llamada["timeout"] == 30


def test_gemini_une_partes_y_omite_pensamientos():
    post = post_falso(respuesta({"text": "razono", "thought": True}, {"text": "A "}, {"text": "B"}))
    assert llamar_gemini("p", "k", "m", post=post) == "A B"


def test_gemini_error_http_se_propaga():
    with pytest.raises(RuntimeError):
        llamar_gemini("p", "k", "m", post=post_falso({}, 429))


@pytest.mark.parametrize("cuerpo", [{}, {"candidates": []}, respuesta({"text": "  "})])
def test_gemini_sin_texto_lanza(cuerpo):
    with pytest.raises((ValueError, KeyError, IndexError)):
        llamar_gemini("p", "k", "m", post=post_falso(cuerpo))
