"""Ejecuta dibujarTexto() de la página en un navegador real (Edge). Se omite si no hay Playwright o Edge."""
import json
import pathlib

import pytest

sync_api = pytest.importorskip("playwright.sync_api")

PAGINA = (pathlib.Path(__file__).parent.parent.parent / "web" / "index.html").as_uri()

# Forma típica de una respuesta de Gemini: lista numerada con líneas en blanco, **negrita** y *cursiva*.
GEMINI = "Hola\n\n1. **Uno:** escucha *esto* hoy.\n\n2. Dos\n\n3. Tres\n\nFin"


@pytest.fixture(scope="module")
def pagina():
    with sync_api.sync_playwright() as p:
        try:
            navegador = p.chromium.launch(channel="msedge", headless=True)
        except Exception:
            pytest.skip("Edge no disponible para Playwright")
        pag = navegador.new_page()
        pag.goto(PAGINA)
        yield pag
        navegador.close()


def dibujar(pagina, texto):
    return pagina.evaluate("t => { const d = dibujarTexto(t); return {html: d.innerHTML, texto: d.textContent}; }", texto)


def test_lista_numerada_con_lineas_en_blanco_es_una_sola_lista(pagina):
    r = dibujar(pagina, GEMINI)
    assert r["html"].count("<ol>") == 1  # antes cada ítem abría su propia lista y todos decían "1."
    assert r["html"].count("<li>") == 3


def test_cursiva_y_negrita_no_dejan_asteriscos(pagina):
    r = dibujar(pagina, GEMINI)
    assert "*" not in r["texto"]
    assert "<strong>Uno:</strong>" in r["html"]
    assert "<em>esto</em>" in r["html"]


def test_el_texto_del_servidor_nunca_se_interpreta_como_html(pagina):
    r = dibujar(pagina, "<img src=x onerror=alert(1)> **<b>x</b>**")
    assert "<img" not in r["html"] and "<b>" not in r["html"]
