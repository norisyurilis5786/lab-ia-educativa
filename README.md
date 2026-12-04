# Laboratorio de IA Educativa — Parcial 2

Autor: Noris Adames. Dos modelos (perros/gatos y adaptabilidad del estudiante) servidos con Flask desde Google Colab + ngrok, y una página `web/index.html` con modo claro/oscuro.

## Usar (6 pasos)

1. **Colab nuevo:** sube `servidor/servidor_colab.ipynb` a [Google Colab](https://colab.research.google.com) (Archivo → Subir cuaderno).
2. **Archivos:** sube a `/content` los 4 archivos: `modelo_perros_gatos.h5`, `modelo_adaptabilidad.pkl`, `ordinal_encoder_x.joblib`, `label_encoder_y.joblib`.
3. **Token de ngrok:** en el panel de Secretos de Colab (icono de llave) crea `NGROK_TOKEN` con tu Authtoken de ngrok y dale acceso al cuaderno. No lo pegues en una celda.
4. **Ejecutar todo** (Entorno de ejecución → Ejecutar todo). La última celda imprime un enlace `https://…ngrok-free.dev`.
5. **Página:** abre `web/index.html` con un editor, pega ese enlace en `const SERVIDOR` (sin `/` al final) y guarda. Ábrelo en el navegador: la pastilla debe decir "Servidor activo".
6. **Publicar:** sube la carpeta `web/` a GitHub Pages. Cada vez que Colab genere un enlace nuevo, actualiza `SERVIDOR`.

### Parte B: pestaña "Cómo aprendo" (SBC + Gemini)

1. Entra a [aistudio.google.com](https://aistudio.google.com) con tu cuenta de Google y crea una clave de API.
2. En los Secretos de Colab crea `GEMINI_API_KEY` con esa clave y dale acceso al cuaderno. Nunca la pegues en una celda ni en `index.html`.
3. Ejecuta todo el cuaderno otra vez. Sin clave, la pestaña igual funciona: muestra solo los consejos del sistema basado en conocimiento (SBC).
4. Si ves un 404 de Gemini, los nombres de modelos gratuitos cambiaron: revisa en AI Studio y cambia solo `MODELO_GEMINI` en la celda de configuración (hoy: `gemini-3.5-flash-lite`).
5. El plan gratuito tiene límites de uso; si se agotan, la página muestra el aviso y los consejos del SBC.

Si Colab se reinicia: Entorno de ejecución → Reiniciar sesión, vuelve a subir los 4 archivos y repite desde el paso 4.

## Desarrollo local

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r servidor\requirements.txt
.\.venv\Scripts\python -m pytest servidor -q
```

- `servidor/app.py` es la única fuente de la lógica. Tras cambiarla: `python servidor\generar_cuaderno.py` regenera el cuaderno de Colab.
- `servidor/dev_local.py` levanta el servidor en `localhost:5000` (adaptabilidad real; perros/gatos simulado porque TensorFlow no está instalado localmente).
- Diseño aprobado: `docs/design/Main.dc.html`. Spec y plan: `docs/superpowers/`.

## Notas

- El navegador solo permite la cámara en `https` o `localhost`; si falla, "Subir foto" funciona siempre.
- Los `.pkl` y `.joblib` son pickle: cárgalos solo si confías en su origen.
- Sin claves en el repositorio. Si un token llegó a verse en pantalla o video, revócalo y crea otro.
