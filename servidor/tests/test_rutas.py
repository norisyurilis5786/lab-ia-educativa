import io

import cv2
import numpy as np
import pytest

from app import COLUMNAS, crear_app
from fakes import (VALORES, FakeAdaptabilidad, FakeCategorizador,
                   FakeCodificadorY, FakePerrosGatos)


@pytest.fixture
def cliente():
    app = crear_app(FakePerrosGatos(0.9), FakeAdaptabilidad(),
                    FakeCategorizador(), FakeCodificadorY())
    return app.test_client()


def foto():
    ok, buf = cv2.imencode(".png", np.full((40, 40, 3), 200, np.uint8))
    return io.BytesIO(buf.tobytes())


def formulario():
    return {c: VALORES[c][0] for c in COLUMNAS}


def test_inicio(cliente):
    assert cliente.get("/").get_json() == {"mensaje": "Servidor activo"}


def test_perros_gatos_ok(cliente):
    r = cliente.post("/api/perros-gatos", data={"imagen": (foto(), "a.png")},
                     content_type="multipart/form-data")
    assert r.status_code == 200
    j = r.get_json()
    assert j["etiqueta"] == "perro"
    assert j["prob_perro"] == pytest.approx(0.9)


def test_perros_gatos_sin_archivo(cliente):
    r = cliente.post("/api/perros-gatos", data={}, content_type="multipart/form-data")
    assert r.status_code == 400
    assert "imagen" in r.get_json()["error"]


def test_perros_gatos_archivo_basura(cliente):
    r = cliente.post("/api/perros-gatos", data={"imagen": (io.BytesIO(b"nada"), "a.png")},
                     content_type="multipart/form-data")
    assert r.status_code == 400


def test_adaptabilidad_ok(cliente):
    r = cliente.post("/api/adaptabilidad", json=formulario())
    assert r.status_code == 200
    j = r.get_json()
    assert j["nivel"] == "Moderate"
    assert j["probabilidades"] == [
        {"nivel": "High", "prob": pytest.approx(0.2)},
        {"nivel": "Low", "prob": pytest.approx(0.1)},
        {"nivel": "Moderate", "prob": pytest.approx(0.7)},
    ]


def test_adaptabilidad_campo_faltante(cliente):
    d = formulario()
    del d["Age"]
    r = cliente.post("/api/adaptabilidad", json=d)
    assert r.status_code == 400
    assert "Age" in r.get_json()["error"]


def test_adaptabilidad_valor_fuera_de_catalogo(cliente):
    d = formulario()
    d["Gender"] = "Otro"
    r = cliente.post("/api/adaptabilidad", json=d)
    assert r.status_code == 400
    assert "catálogo" in r.get_json()["error"]


def test_adaptabilidad_json_roto(cliente):
    r = cliente.post("/api/adaptabilidad", data="{no json", content_type="application/json")
    assert r.status_code == 400


def test_ruta_inexistente_devuelve_json(cliente):
    r = cliente.get("/api/nada")
    assert r.status_code == 404
    assert "error" in r.get_json()


def test_error_interno_no_filtra_detalles():
    class Roto(FakePerrosGatos):
        def predict(self, lote):
            raise RuntimeError("secreto interno")

    app = crear_app(Roto(), FakeAdaptabilidad(), FakeCategorizador(), FakeCodificadorY())
    r = app.test_client().post("/api/perros-gatos",
                               data={"imagen": (foto(), "a.png")},
                               content_type="multipart/form-data")
    assert r.status_code == 500
    assert "secreto" not in r.get_data(as_text=True)


def test_cors_permite_origen_externo(cliente):
    origen = "https://ejemplo.github.io"
    r = cliente.get("/", headers={"Origin": origen})
    assert r.headers.get("Access-Control-Allow-Origin") in ("*", origen)


def test_preflight_acepta_cabecera_ngrok(cliente):
    # la página envía ngrok-skip-browser-warning + JSON: el navegador hace OPTIONS antes
    r = cliente.options("/api/adaptabilidad", headers={
        "Origin": "https://ejemplo.github.io",
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type,ngrok-skip-browser-warning",
    })
    assert r.status_code in (200, 204)
    permitidas = r.headers.get("Access-Control-Allow-Headers", "").lower()
    assert "ngrok-skip-browser-warning" in permitidas and "content-type" in permitidas


# ---------- Parte B: /api/recomendacion ----------
def app_con(generar_texto):
    return crear_app(FakePerrosGatos(0.9), FakeAdaptabilidad(), FakeCategorizador(),
                     FakeCodificadorY(), generar_texto=generar_texto).test_client()


def cuerpo_recomendacion():
    return {"respuestas": ["A", "A", "A", "V", "V"], "nivel": "Moderate", "edad": "16-20"}


def test_recomendacion_ok_con_gemini():
    vistos = []

    def generar(prompt):
        vistos.append(prompt)
        return "1. **Escucha** podcasts."

    r = app_con(generar).post("/api/recomendacion", json=cuerpo_recomendacion())
    assert r.status_code == 200
    j = r.get_json()
    assert j["estilo"] == "auditivo"
    assert j["recomendacion"] == "1. **Escucha** podcasts."
    assert j["gemini"] is True
    assert j["prompt"] == vistos[0]
    assert len(j["consejos"]) == 3  # estilo + nivel + edad
    assert all("- " + c in j["prompt"] for c in j["consejos"])


def test_recomendacion_respaldo_si_gemini_falla():
    def generar(prompt):
        raise RuntimeError("cuota agotada: clave-secreta")

    r = app_con(generar).post("/api/recomendacion", json=cuerpo_recomendacion())
    assert r.status_code == 200
    j = r.get_json()
    assert j["gemini"] is False
    assert all("- " + c in j["recomendacion"] for c in j["consejos"])
    assert "clave-secreta" not in r.get_data(as_text=True)  # no filtra el error de Gemini


def test_recomendacion_sin_generador_usa_respaldo():
    j = app_con(None).post("/api/recomendacion", json=cuerpo_recomendacion()).get_json()
    assert j["gemini"] is False and j["estilo"] == "auditivo"


def test_recomendacion_nivel_null_ok():
    d = cuerpo_recomendacion(); d["nivel"] = None
    r = app_con(None).post("/api/recomendacion", json=d)
    assert r.status_code == 200 and len(r.get_json()["consejos"]) == 2


@pytest.mark.parametrize("cambio", [
    {"respuestas": ["V"] * 4}, {"respuestas": ["V", "V", "V", "V", "X"]},
    {"nivel": "Z"}, {"edad": "99"},
])
def test_recomendacion_400_datos_malos(cambio):
    d = cuerpo_recomendacion(); d.update(cambio)
    assert app_con(None).post("/api/recomendacion", json=d).status_code == 400


def test_recomendacion_400_json_roto():
    r = app_con(None).post("/api/recomendacion", data="{no", content_type="application/json")
    assert r.status_code == 400


def test_ruta_faltante_llega_como_404_legible_al_navegador(cliente):
    # Caso real: página nueva + Colab viejo sin /api/recomendacion. El preflight no debe
    # fallar, o el navegador lo mostraría como "sin conexión" en vez de 404.
    origen = "https://ejemplo.github.io"
    pre = cliente.options("/api/ruta-nueva", headers={
        "Origin": origen,
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type,ngrok-skip-browser-warning",
    })
    assert pre.status_code in (200, 204)
    assert pre.headers.get("Access-Control-Allow-Origin") in ("*", origen)
    r = cliente.post("/api/ruta-nueva", json={}, headers={"Origin": origen})
    assert r.status_code == 404
    assert r.headers.get("Access-Control-Allow-Origin") in ("*", origen)
