# Parte A — Laboratorio de IA Educativa (Parcial 2)

Autor visible: **Noris Adames**. Diseño aprobado: https://claude.ai/artifact/JXSnCZV1GRQXmpXfAtzfv8 (incluye modo oscuro, botón sol/luna).
Contexto y reglas generales: `GUIA_USO_OPTIMO_SKILLS_Y_HERRAMIENTAS.md` (secciones 2, 4, 7-A).

## Alcance
Servidor Flask (corre en Google Colab + ngrok) con 2 modelos ya entrenados, y página `index.html` con 2 pestañas. Fuera de alcance: Gemini/SBC/pestaña "Cómo aprendo" (Parte B).

## Decisión de arquitectura
Enfoque elegido: **un solo módulo `servidor/app.py`** con funciones puras + `crear_app(modelo_pg, modelo_ad, categorizador_x, codificador_y)` (inyección de dependencias).
- Por qué: se prueba con modelos *fake* sin TensorFlow; la misma lógica se pega en Colab.
- Descartado: celdas de Colab como única fuente (no testeable); paquete multi-archivo (sobreingeniería para 2 rutas).
- Deuda asumida (`ponytail`): `generar_cuaderno.py` empaqueta `app.py` en `servidor_colab.ipynb`; si la conversión duele, pegar manualmente.

## Contrato de API
| Ruta | Entrada | Salida OK | Errores |
|---|---|---|---|
| `GET /` | — | `{"mensaje":"Servidor activo"}` | — |
| `POST /api/perros-gatos` | multipart, archivo `imagen` | `{etiqueta, confianza, prob_perro, prob_gato}` | `400` sin `imagen`, `400` imagen ilegible |
| `POST /api/adaptabilidad` | JSON con las 13 columnas | `{nivel, probabilidades:[{nivel, prob}]}` | `400` JSON inválido, `400` columnas faltantes (nombra cuáles), `400` valor fuera de catálogo |

- Imagen: BGR→RGB, resize 100×100, `/255.0`, `expand_dims(axis=0)`; `prob_perro>0.5` → perro.
- Columnas en orden: `Gender, Age, Education Level, Institution Type, IT Student, Location, Load-shedding, Financial Condition, Internet Type, Network Type, Class Duration, Self Lms, Device`.
- Valores válidos (leídos del encoder, **autoridad** para los `value` de los `<select>`):
  Gender `Boy|Girl` · Age `1-5|6-10|11-15|16-20|21-25|26-30` · Education Level `School|College|University` · Institution Type `Government|Non Government` · IT Student `No|Yes` · Location `No|Yes` · Load-shedding `Low|High` · Financial Condition `Poor|Mid|Rich` · Internet Type `Wifi|Mobile Data` · Network Type `2G|3G|4G` · Class Duration `0|1-3|3-6` · Self Lms `No|Yes` · Device `Computer|Mobile|Tab`.
- Niveles de salida: `High|Moderate|Low` (mostrados como Alta/Moderada/Baja).

## Página (`web/index.html`)
- HTML + CSS + JS vanilla, un archivo. Fiel al diseño aprobado: cabecera con título "Laboratorio de IA Educativa" y "Desarrollado por Noris Adames", pastilla de estado del servidor (`GET /`), pestañas, resultados con barras.
- `SERVIDOR` constante única arriba del script. Cabecera `ngrok-skip-browser-warning` en todos los `fetch`.
- Errores distintos: sin conexión, HTTP 4xx/5xx (con mensaje del servidor), respuesta no-JSON.
- **Modo oscuro:** variables CSS (mismos tokens del diseño); botón sol/luna con `aria-pressed`; inicial = `localStorage` → `prefers-color-scheme` → claro; persiste la elección.
- Cámara: `getUserMedia`, se apaga al cambiar de pestaña; "Subir foto" como alternativa.
- A11y: labels reales, foco visible, `aria-live` en resultados, contraste AA (ya validado en ambos temas).

## Pruebas
- `pytest` con modelos fake: caso feliz de ambas rutas, bordes de imagen (falta archivo, bytes basura), adaptabilidad (faltante, valor desconocido, JSON roto, orden de columnas independiente del JSON).
- Contrato `<select>` ↔ categorías: test que compara los `value` de `index.html` con `categories_` del encoder real (solo si el `.joblib` carga; si no, se omite con motivo).
- E2E: página servida local + servidor local (modelos fake) con navegador integrado; luego Colab real lo valida el usuario.

## Riesgos
- Encoders entrenados con scikit-learn 1.6.1 → pinar esa versión en el entorno de pruebas local para fidelidad.
- Colab efímero: la URL ngrok cambia; `SERVIDOR` debe actualizarse.
