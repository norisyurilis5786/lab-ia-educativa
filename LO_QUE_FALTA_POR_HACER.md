# Lo que falta hacer (solo tú)

El código está listo y probado (84 tests). No se probó contra Colab, ngrok ni Gemini reales: eso lo pruebas tú siguiendo esto.

## Dónde se despliega cada cosa

| Pieza | Dónde vive | Cómo |
|---|---|---|
| `web/index.html` (la página) | **GitHub Pages** (gratis, estático) | Paso 6 |
| Servidor Flask + modelos | **Google Colab**, expuesto con **ngrok** | Pasos 1–5 |
| Gemini | API de Google AI Studio | Paso 2 |

El servidor **no** se despliega en otro sitio: queda en Colab. La entrega exige dejar la sesión de Colab abierta.

## Pasos (en orden, unos 30 min)

1. **Cuenta de ngrok:** crea cuenta gratis en ngrok.com y copia tu *Authtoken*.
2. **Clave de Gemini:** entra a [aistudio.google.com](https://aistudio.google.com), crea una clave de API.
3. **Subir el cuaderno:** en [colab.research.google.com](https://colab.research.google.com), Archivo → Subir cuaderno → `servidor/servidor_colab.ipynb`.
4. **Secretos de Colab** (icono de llave, dales acceso al cuaderno):
   - `NGROK_TOKEN` = tu authtoken
   - `GEMINI_API_KEY` = tu clave
   Nunca los pegues en una celda, en `index.html` ni en capturas del video.
5. **Subir los 4 archivos** a `/content` de Colab: `modelo_perros_gatos.h5`, `modelo_adaptabilidad.pkl`, `ordinal_encoder_x.joblib`, `label_encoder_y.joblib`. Luego Entorno de ejecución → **Ejecutar todo**. La última celda imprime `https://…ngrok-free.dev`.
6. **Poner la URL en la página y publicar:**
   - En `web/index.html`, cambia `const SERVIDOR = "https://REEMPLAZAR.ngrok-free.dev"` por tu URL (sin `/` al final).
   - Prueba abriendo `web/index.html` en el navegador: la pastilla debe decir "Servidor activo".
   - Crea un repositorio en GitHub, sube **solo la carpeta `web/`** (o el repo sin `.venv`), y en Settings → Pages elige la rama y carpeta. Tu URL será `https://TU-USUARIO.github.io/NOMBRE-REPO/`.
   - No subas `.venv/`, ni las claves, ni salidas del cuaderno con secretos.

## Probar antes de grabar

- Pestaña **Perros y gatos:** sube una foto (y prueba la cámara; solo funciona en https o localhost).
- Pestaña **Adaptabilidad:** llena el formulario, debe dar nivel + probabilidades.
- Pestaña **Cómo aprendo:** responde las 5 preguntas, debe dar estilo + recomendación de Gemini. Sin `GEMINI_API_KEY` o sin cuota, igual muestra los consejos del sistema (también conviene mostrar eso en el video).
- Modo claro/oscuro con el botón sol/luna.
- Abre la URL de GitHub Pages desde el celular u otro dispositivo.

## Entrega

- [ ] URL de la página (GitHub Pages)
- [ ] URL del Colab, con la **sesión abierta** (puedes cerrar pestañas, no la sesión)
- [ ] `index.html` y lo necesario para ejecutar (`servidor/servidor_colab.ipynb`, `servidor/app.py`)
- [ ] **Video corto (2–3 min)** mostrando el Colab con servidor activo **y** la página funcionando. Guion sugerido en `GUIA_USO_OPTIMO_SKILLS_Y_HERRAMIENTAS.md` §8.4. La presentación vale el 60 % de la nota.

## Si algo falla

| Síntoma | Causa y arreglo |
|---|---|
| "No se pudo conectar con el servidor" | Colab apagado o URL vieja. Ejecuta todo de nuevo, copia la URL nueva a `SERVIDOR`, recarga |
| La URL de ngrok cambió | Normal en cada sesión: actualiza `SERVIDOR`, vuelve a subir `index.html` a GitHub |
| Colab se reinició | Reiniciar sesión, subir de nuevo los 4 archivos, Ejecutar todo |
| 404 de Gemini | Cambió el nombre del modelo gratis: edita `MODELO_GEMINI` en la celda de configuración (hoy `gemini-3.5-flash-lite`) |
| Gemini sin cuota | Normal en plan gratis: la página muestra los consejos del SBC |
| Cámara no abre | Usa "Subir foto"; la cámara exige https |

## Opcional (más nota, más trabajo)

Sacar el servidor de Colab (Hugging Face Spaces, Render o PythonAnywhere) con `servidor/app.py` + `requirements.txt` + modelos, y limitar CORS a la URL de GitHub Pages. Ver `reports/security_audit_2026-12-03.md` hallazgo 3.
