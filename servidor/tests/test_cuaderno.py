import json
import pathlib

from generar_cuaderno import construir_cuaderno

APP = (pathlib.Path(__file__).parent.parent / "app.py").read_text(encoding="utf-8")


def fuentes(nb):
    return ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]


def test_estructura_nbformat():
    nb = construir_cuaderno(APP)
    assert nb["nbformat"] == 4
    json.dumps(nb)  # serializable


def test_orden_de_celdas_importa():
    codigo = fuentes(construir_cuaderno(APP))
    assert "pip install" in codigo[0]
    assert codigo[1] == APP  # la lógica es exactamente app.py
    assert "GEMINI_API_KEY" in codigo[2] and "MODELO_GEMINI" in codigo[2]
    assert "crear_app(" in codigo[3] and "load_model" in codigo[3]
    assert "generar_texto=" in codigo[3]  # Gemini se inyecta al crear el servidor
    assert "ngrok.connect" in codigo[4]  # el servidor se enciende al final


def test_no_hay_secretos_en_el_cuaderno():
    texto = json.dumps(construir_cuaderno(APP))
    assert 'set_auth_token("' not in texto  # el token viene de userdata
    assert "userdata.get" in texto


def test_clave_gemini_solo_por_secretos():
    texto = json.dumps(construir_cuaderno(APP))
    assert "userdata.get('GEMINI_API_KEY')" in texto
    assert "AIza" not in texto


def test_modelos_se_descargan_del_repo_si_no_estan_subidos():
    cargar = fuentes(construir_cuaderno(APP))[3]
    assert "git" in cargar and "clone" in cargar
    assert "lab-ia-educativa" in cargar  # no hay que subir los 4 archivos a mano
    assert "os.path.exists" in cargar  # si ya están en /content, no se vuelve a clonar


def test_ejecutar_todo_no_cierra_el_tunel():
    # "Ejecutar todo" corre la última celda: si ahí hay ngrok.kill() activo, apaga el servidor recién encendido.
    ultima = fuentes(construir_cuaderno(APP))[-1]
    activas = [l for l in ultima.splitlines() if l.strip() and not l.lstrip().startswith("#")]
    assert activas == []
