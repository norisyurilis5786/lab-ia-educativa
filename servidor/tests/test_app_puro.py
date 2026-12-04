import cv2
import numpy as np
import pytest

from app import COLUMNAS, ErrorEntrada, armar_tabla, preparar_imagen, resultado_perro_gato


def png(alto=50, ancho=70):
    ok, buf = cv2.imencode(".png", np.full((alto, ancho, 3), 128, np.uint8))
    assert ok
    return buf.tobytes()


def test_preparar_imagen_forma_y_rango():
    x = preparar_imagen(png())
    assert x.shape == (1, 100, 100, 3)
    assert 0.0 <= x.min() and x.max() <= 1.0


def test_preparar_imagen_convierte_bgr_a_rgb():
    azul_bgr = np.zeros((10, 10, 3), np.uint8)
    azul_bgr[:, :, 0] = 255  # canal B en BGR
    ok, buf = cv2.imencode(".png", azul_bgr)
    x = preparar_imagen(buf.tobytes())
    assert x[0, 0, 0, 2] == pytest.approx(1.0)  # B queda en el último canal (RGB)
    assert x[0, 0, 0, 0] == pytest.approx(0.0)


@pytest.mark.parametrize("basura", [b"", b"esto no es una imagen"])
def test_preparar_imagen_rechaza_bytes_invalidos(basura):
    with pytest.raises(ErrorEntrada):
        preparar_imagen(basura)


def test_resultado_perro():
    r = resultado_perro_gato(0.9)
    assert r["etiqueta"] == "perro"
    assert r["confianza"] == pytest.approx(0.9)
    assert r["prob_gato"] == pytest.approx(0.1)


def test_resultado_gato_y_borde():
    assert resultado_perro_gato(0.2)["etiqueta"] == "gato"
    assert resultado_perro_gato(0.5)["etiqueta"] == "gato"  # > 0.5 es perro


def datos_validos():
    return {c: "x" for c in COLUMNAS}


def test_armar_tabla_orden_fijo():
    d = dict(reversed(list(datos_validos().items())))  # orden distinto en el JSON
    assert list(armar_tabla(d).columns) == COLUMNAS


def test_armar_tabla_nombra_faltantes():
    d = datos_validos()
    del d["Age"], d["Device"]
    with pytest.raises(ErrorEntrada, match="Age.*Device|Device.*Age"):
        armar_tabla(d)


@pytest.mark.parametrize("malo", [None, [], "texto", 5])
def test_armar_tabla_exige_objeto_json(malo):
    with pytest.raises(ErrorEntrada):
        armar_tabla(malo)


@pytest.mark.parametrize("malo", [None, ["Boy"], 5, {"a": 1}, True])
def test_armar_tabla_rechaza_valores_que_no_son_texto(malo):
    d = datos_validos()
    d["Gender"] = malo
    with pytest.raises(ErrorEntrada, match="Gender"):
        armar_tabla(d)


@pytest.mark.parametrize("lado", [8000, 20000])  # 64 Mpx y 400 Mpx (este último lo corta Pillow antes)
def test_preparar_imagen_rechaza_imagen_gigante_comprimida(lado):
    # PNG negro: pesa poco comprimido pero ocuparía cientos de MB al decodificar.
    datos = cv2.imencode(".png", np.zeros((lado, lado), np.uint8))[1].tobytes()
    with pytest.raises(ErrorEntrada, match="demasiado grande"):
        preparar_imagen(datos)
