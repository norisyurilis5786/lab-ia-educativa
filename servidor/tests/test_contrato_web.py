import pathlib
import warnings
from html.parser import HTMLParser

import pytest

from app import COLUMNAS
from fakes import VALORES

RAIZ = pathlib.Path(__file__).parent.parent.parent
HTML = (RAIZ / "web" / "index.html").read_text(encoding="utf-8")


class Lector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.selects, self._actual = {}, None
        self.radios = {}

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "select" and "name" in a:
            self._actual = a["name"]
            self.selects[self._actual] = []
        elif tag == "input" and a.get("type") == "radio":
            self.radios.setdefault(a.get("name"), []).append(a.get("value"))
        elif tag == "option" and self._actual:
            self.selects[self._actual].append(a.get("value"))

    def handle_endtag(self, tag):
        if tag == "select":
            self._actual = None


def _leer():
    lector = Lector()
    lector.feed(HTML)
    return lector


def selects():
    return _leer().selects


def test_selects_coinciden_con_columnas():
    assert sorted(selects()) == sorted(COLUMNAS)


def test_values_coinciden_con_catalogo():
    for col, valores in selects().items():
        assert sorted(valores) == sorted(VALORES[col]), col


def test_values_coinciden_con_encoder_real():
    joblib = pytest.importorskip("joblib")
    ruta = RAIZ / "ordinal_encoder_x.joblib"
    if not ruta.exists():
        pytest.skip("sin encoder local")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        enc = joblib.load(ruta)  # pickle: solo archivos del curso, dentro del venv
    for col, cats in zip(enc.feature_names_in_, enc.categories_):
        assert sorted(selects()[col]) == sorted(cats), col


def test_requisitos_de_entrega():
    assert "Noris Adames" in HTML
    assert "Laboratorio de IA Educativa" in HTML
    assert "ngrok-skip-browser-warning" in HTML
    assert "AIza" not in HTML  # ninguna clave de Google
    assert 'lang="es"' in HTML


def test_sin_innerhtml():
    assert "innerHTML" not in HTML  # el texto del servidor siempre entra con textContent


def test_cuestionario_estilo_5_preguntas_v_a():
    radios = _leer().radios
    assert sorted(radios) == ["q1", "q2", "q3", "q4", "q5"]
    for nombre, valores in radios.items():
        assert sorted(valores) == ["A", "V"], nombre


def test_pestana_como_aprendo_usa_la_ruta_del_contrato():
    assert "Cómo aprendo" in HTML
    assert '"/api/recomendacion"' in HTML
    assert 'elements["Age"]' in HTML  # la edad sale del formulario de adaptabilidad
