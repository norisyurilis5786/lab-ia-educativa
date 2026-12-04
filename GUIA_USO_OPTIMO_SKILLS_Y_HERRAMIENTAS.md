# Guía de uso óptimo: skills, MCP y herramientas

Proyecto: **Parcial 2** (modelos ML → página web con Flask + ngrok + Colab) y **Proyecto Final** (pestaña "Cómo aprendo": SBC + API Gemini).
Fuentes leídas: `parcial 2 _Guia paso a paso.pdf` (12 págs), `Proyectofinal_IA_virtual.pdf` (17 págs), video de demostración (3 min, sin audio) y los 4 archivos de modelo.

> Este documento es un **manual de operación para Claude Code**: qué construir, en qué orden, con qué herramienta, y cómo comprobar que quedó bien.
> Parte A = Parcial 2. Parte B = Proyecto Final (continúa desde A). Las secciones 1–6 y 9–11 son comunes a ambas.

---

## 0. Cómo usar este documento

1. Arrancar sesión: `claude-mem:mem-search` ("parcial 2", "proyecto final", "Colab ngrok") **antes** de reexplorar. Si hay trabajo previo, retomar de ahí.
2. Ubicar la fase actual en la sección 7 (flujo) y usar **solo** las herramientas de esa fase (sección 5).
3. Antes de decir "listo": `superpowers:verification-before-completion` + checklist de la sección 11.
4. Si algo falla dos veces: **parar** y usar `superpowers:systematic-debugging` (regla dura del `CLAUDE.md` global). Prohibido el bucle probar-y-ver.

---

## 1. Qué hay que entregar (requisitos extraídos de los PDFs)

### Parcial 2
| Requisito | Detalle |
|---|---|
| Replicar el ejemplo | Colab servidor (Flask+ngrok) + `index.html` con **2 pestañas**: *Perros y gatos* y *Adaptabilidad del estudiante* |
| Página propia | Cambiar diseño/lenguaje si se quiere, **debe llevar título y nombre del autor dentro de la página**. Se puede ampliar el servidor con funciones extra |
| Publicar | Servidor estático gratuito (GitHub Pages u otro) |
| Video corto | Debe mostrar la app web de Colab **y** la página funcionando |
| Enlaces | URL de la página + URL del Colab. **Dejar la sesión de Colab abierta** (se pueden cerrar pestañas, no la sesión) |

### Proyecto Final (individual o grupo de 2)
| Requisito | Detalle |
|---|---|
| Nueva pestaña | **"Cómo aprendo"**: 5 preguntas (V/A) → estilo visual o auditivo |
| Ruta nueva | `POST /api/recomendacion` con SBC (reglas `if`) + prompt + llamada a Gemini |
| Fallback | Si Gemini falla, devolver los consejos del SBC con aviso (no romper la UI) |
| Mejoras pedidas | Ajustar prompt y estética; funciones extra opcionales |
| Entregar | Enlace de Colab, HTML y lo necesario para ejecutar; video corto mostrando lo agregado; página en GitHub Pages |
| Evaluación | **40 % contenido, 60 % presentación** → la presentación pesa más: invertir en UI, video y explicación |
| Opcional (alto valor) | Sacar el servidor de Colab: `app.py` + `requirements.txt` + modelos en Hugging Face Spaces / Render / PythonAnywhere; clave Gemini como variable de entorno; `index.html` en GitHub Pages/Netlify |

---

## 2. Arquitectura

```
index.html (GitHub Pages)  --fetch/POST-->  ngrok (URL pública)  -->  Flask (Colab, :5000)  -->  modelos (.h5 / .pkl / .joblib)
                                                                                         \-->  SBC (reglas)  -->  Gemini API
```

Analogía del PDF: cliente = página, mesero = Flask, cocina = modelo, dirección = ngrok.

### 2.1 Contrato de API (fuente de verdad: si cambia aquí, cambia en **ambos** lados)

| Ruta | Método | Entrada | Salida |
|---|---|---|---|
| `/` | GET | — | `{"mensaje": "Servidor activo"}` |
| `/api/perros-gatos` | POST multipart | campo de archivo `imagen` | `{etiqueta, confianza, prob_perro, prob_gato}` |
| `/api/adaptabilidad` | POST JSON | 13 campos (ver 3.2) | `{nivel, probabilidades:[{nivel, prob}]}` |
| `/api/recomendacion` | POST JSON | `{respuestas:["V","A","V","V","A"], nivel:"High"\|"Moderate"\|"Low"\|null, edad:"21-25"}` | `{estilo:"visual"\|"auditivo", recomendacion, prompt}` |

Invariantes que **deben coincidir** entre `index.html` y el cuaderno:
- `SERVIDOR + "/api/..."` ↔ `@app.post('/api/...')` (sin `/` final en `SERVIDOR`).
- `paquete.append("imagen", ...)` ↔ `request.files['imagen']`.
- Lista `PREGUNTAS` (13) ↔ lista `COLUMNAS` (13, **mismo orden** del entrenamiento).
- Claves JSON `respuestas`, `nivel`, `edad` ↔ `datos.get(...)`; claves de respuesta `estilo`, `recomendacion`, `prompt` ↔ `jsonify(...)`.
- Rangos de edad válidos: `1-5, 6-10, 11-15, 16-20, 21-25, 26-30` (el video muestra el `select` con etiquetas "6 a 10 años", etc. → el `value` debe ser el rango con guion).

### 2.2 Decisiones técnicas ya fijadas por la guía (no re-litigar)
- Modelos cargados **una sola vez** al inicio, `compile=False` en el `.h5`.
- Imagen: BGR→RGB, resize 100×100, `/255.0`, `expand_dims(axis=0)`. Salida sigmoide: `>0.5` perro, si no gato.
- Encoders: `ordinal_encoder_x` (texto→número, entrada) y `label_encoder_y` (número→High/Low/Moderate, salida).
- La **clave de Gemini vive solo en el servidor**; la página nunca llama a Gemini.
- Servidor en `Thread` + `ngrok.connect(5000)`; la URL cambia en cada ejecución.

---

## 3. Inventario de la carpeta `P2-LH`

| Archivo | Qué es | Nota |
|---|---|---|
| `parcial 2 _Guia paso a paso.pdf` | Guía Parcial 2 | Base de la Parte A |
| `Proyectofinal_IA_virtual.pdf` | Guía Proyecto Final | Base de la Parte B |
| `WhatsApp Video 2026-11-30 at 8.34.14 PM.mp4` | Demo, 1920×1080, 3 min, **sin pista de audio** | Muestra el Colab (celdas SBC+Gemini, pasos 1–7) y la página ejemplo con 3 pestañas; resultado "Tu estilo: auditivo" con 4 pasos y ejemplos. Referencia visual de UX |
| `modelo_perros_gatos.h5` | CNN Keras, entrada 100×100×3 | No se puede abrir sin TensorFlow/h5py (no instalados localmente) |
| `modelo_adaptabilidad.pkl` | Clasificador scikit-learn (usa `predict_proba`, `classes_`) | |
| `ordinal_encoder_x.joblib` | `OrdinalEncoder` de 13 columnas | Categorías vistas: Boy/Girl, School/College/University, Government/Non Government, Yes, Poor/Mid/Rich, Wifi/Mobile Data, Computer/Mobile/Tab, Low/Mid/High… |
| `label_encoder_y.joblib` | `LabelEncoder` con clases `High`, `Low`, `Moderate` | |

### 3.1 Seguridad de los artefactos
`.pkl` y `.joblib` son *pickle*: **cargarlos ejecuta código**. Son material del curso (confianza razonable), pero:
- No cargarlos localmente con `joblib.load` salvo en un entorno aislado (venv) y sabiendo su origen.
- Para inspeccionar sin ejecutar: leer strings del stream o `pickletools.dis` (así se extrajeron las categorías de arriba).
- Producción real: pinar versiones de `scikit-learn`/`numpy`/`tensorflow` iguales a las del entrenamiento (`sklearn_version` va dentro del archivo; un desajuste da warnings o errores).

### 3.2 Las 13 columnas (orden obligatorio)
`Gender, Age, Education Level, Institution Type, IT Student, Location, Load-shedding, Financial Condition, Internet Type, Network Type, Class Duration, Self Lms, Device`

---

## 4. Principios de ingeniería para este proyecto

Aplicar `ponytail` como filtro: proyecto pequeño → **pocas piezas, bien probadas**. No añadir framework, base de datos ni capa de abstracción sin necesidad.

1. **Contrato primero.** Escribir la tabla 2.1 y derivar de ella servidor y cliente. Un test de contrato evita el 80 % de los "404 / Error al evaluar".
2. **Una sola fuente de verdad** para listas compartidas (`COLUMNAS`/`PREGUNTAS`, rangos de edad, estilos). Si se duplican, comentar dónde está la otra copia.
3. **Núcleo puro y testeable.** `decidir_estilo`, `aplicar_reglas`, `armar_prompt` no tocan red ni Flask → se prueban con `pytest` sin Colab ni Gemini.
4. **Validar en la frontera.** El servidor valida entrada (falta de `imagen`, JSON sin campos, imagen ilegible, `nivel`/`edad` fuera de catálogo) y responde `400` con mensaje claro; no `500` ni stack trace. Los PDFs no lo hacen: es la mejora de mayor valor técnico.
5. **Degradar con gracia.** Gemini caído, límite gratis, 404 de modelo → consejos del SBC + aviso (ya en la guía). Timeout explícito (ya: 30 s).
6. **Secretos nunca en el repo ni en el HTML.**
   - Colab: `google.colab.userdata.get("GEMINI_API_KEY")` (Secretos), **no** pegar la clave en la celda. El video muestra la clave pegada en texto plano en una celda: evitar eso, y si se publica un cuaderno, borrar salidas y claves.
   - `ngrok.set_auth_token` también desde Secretos.
   - Hosting real: variable de entorno. `.gitignore` con `.env`.
   - Si una clave llegó a verse en pantalla/video/repo: **revocarla y crear otra**.
7. **CORS mínimo.** `CORS(app)` es válido para el curso; en hosting real restringir a `origins=[URL de GitHub Pages]`.
8. **Idempotencia en Colab.** Orden de celdas: instalar → importar → cargar modelos → `app` → rutas → (SBC + Gemini + `/api/recomendacion`) → token ngrok → arrancar. Rutas **antes** de arrancar. Si se reejecuta el arranque: *Entorno de ejecución → Reiniciar sesión*.
9. **Cabecera ngrok.** El ejemplo envía `...ENCABEZADO_NGROK` en `fetch` (ngrok-free muestra una página de aviso a clientes de navegador; la cabecera `ngrok-skip-browser-warning` la evita). Mantenerla en **todas** las llamadas, también la de `/api/recomendacion`.
10. **Accesibilidad y UI.** Etiquetas `label`, foco visible, contraste AA, `aria-live` en el área de resultado, estados de carga y de error distintos (404 / 5xx / sin conexión, como en la guía).
11. **Verificación real.** Un test en verde de Python no prueba que el navegador llegue al servidor. Probar el camino real (sección 5, fase F5).

---

## 5. Matriz de herramientas por fase

Orden de precedencia (del `CLAUDE.md` global): memoria/contexto → proceso → dominio → limpieza/verificación. Proceso manda sobre implementación.

| Fase | Objetivo | Herramienta (invocar por nombre) | Notas |
|---|---|---|---|
| **F0 Contexto** | No re-trabajar | `claude-mem:mem-search`; si hay `graphify-out/`, `graphify` | Comparar `git rev-parse HEAD` con "Built from commit" antes de fiarse del grafo. Esta carpeta **no es repo git**: `git init` antes de versionar |
| **F1 Diseño** | Decidir antes de codificar | `superpowers:brainstorming` | Obligatorio antes de "construir X" (mejoras creativas de la página y del prompt) |
| | Decisión con varias hipótesis | MCP `sequential-thinking` | Solo para razonamiento encadenado (p. ej. dónde alojar el servidor) |
| **F2 Plan** | Plan por pasos | `superpowers:writing-plans`; con subagentes: `claude-mem:make-plan` → `claude-mem:do` | Un plan por parte (A, B) |
| **F3 Backend** | Flask, SBC, Gemini | `superpowers:test-driven-development` (tests primero para el SBC y el contrato) | `pytest` + `flask.Flask.test_client()`; `llamar_gemini` se sustituye por un *fake* |
| | API de librerías | MCP `context7` (`resolve-library-id` → `query-docs`) para Flask, flask-cors, pyngrok, requests | Antes de adivinar sintaxis |
| | Modelo de Gemini / endpoint vigentes | MCP `firecrawl` (`firecrawl_search`/`firecrawl_scrape`) sobre la doc oficial de Gemini API | El PDF dice que los nombres de modelo gratuitos cambian: **verificar** antes de fijar `MODELO_GEMINI` |
| | Filtro anti-sobreingeniería | `ponytail` (antes) y `ponytail:ponytail-review` (después) | Una `app.py` + un `index.html` bastan |
| **F4 Frontend** | UI de 3 pestañas | `frontend-design` + `antislop:antislop` (core) + `antislop:antislop-ui` | Evitar el look genérico de plantilla; la presentación vale 60 % |
| | Móvil | `antislop:antislop-layoutmobile` | La cámara solo funciona en `https` o `localhost` |
| | Accesibilidad | `antislop:antislop-human` + MCP `antislop-contrast` (`check_contrast`) | Contraste de paleta antes de fijarla |
| | Textos de la página | `antislop:antislop-copywriting` | Español neutro, sin relleno |
| | Comentarios de código | `antislop:antislop-code` | Solo comentarios que explican el *porqué* |
| **F5 Prueba E2E** | Ver la página funcionando | **Navegador integrado** (`mcp__Claude_Browser__*`, por defecto); `preview_start` si se sirve local | Chrome real (`mcp__claude-in-chrome__*`) solo si se pide |
| | Flujos automatizados | MCP `playwright` | Subida de imagen, 13 preguntas, 5 preguntas, errores simulados (servidor caído → mensaje correcto) |
| | Colab | **No automatizable por mí de forma fiable** (login de Google, sesión interactiva) | El usuario ejecuta celdas y pega el enlace ngrok; yo verifico con navegador integrado `GET {URL}/` |
| **F6 Seguridad** | Secretos, validación, CORS | `/security-review` (rama) · `pm-ai-shipping:security-audit-static` (código de IA) · `claude-security` (profundo, pesado: solo si se pide) | Revisar: clave fuera del HTML, sin `eval`/pickle de entrada del usuario, límites de tamaño de imagen |
| **F7 Revisión** | Calidad del diff | `/code-review`, `/simplify`; `caveman:cavecrew-reviewer` como 2.ª opinión | |
| | Comprobar documentación = código | `pm-ai-shipping:intended-vs-implemented` (subagente `opus`) | Útil para el README/pres. vs. lo implementado |
| | Rendimiento estático | `pm-ai-shipping:performance-audit-static` | Modelo cargado una vez, tamaño de imagen, `predict` por petición |
| **F8 Publicar** | GitHub Pages | `gh` (CLI) + `superpowers:finishing-a-development-branch`; commits con `caveman:caveman-commit` | Solo cuando el usuario pida commit/push. Publicar = acción visible: confirmar antes |
| **F9 Entrega** | Video corto | `ffmpeg-skill` (recortar, unir, subtítulos, exportar ≤ tamaño de entrega) | El video fuente no tiene audio: si se quiere narración, grabarla aparte |
| | Doc de apoyo (README, guion) | `anthropic-skills:docs` (compartible) o `docx` si exigen Word | |
| | Presentación (60 %) | `anthropic-skills:pptx`; diseño visual con Canva requiere autorizar el conector (`/mcp`) | |
| | Notas de versión / casos de prueba / pre-mortem | `pm-execution:release-notes`, `test-scenarios`, `pre-mortem` | `pre-mortem` encaja bien antes de entregar (¿qué puede fallar el día de la demo?) |

### 5.1 Qué **no** usar aquí
- `claude-api` / SDK de Anthropic: la integración es con **Google Gemini** por HTTP; no aplica.
- `context-mode`, `super-token-saver`, `agent-skills`, `unit-tests-skills`, `sonarqube`, Strix, Perplexity, PostHog, Agent Reach: desinstalados a propósito.
- `Workflow` multi-agente: solo si se pide explícito.
- Memoria nativa de `~/.claude/projects/...`: congelada; la fuente es `claude-mem`.
- `pm-go-to-market`, `pm-product-strategy`: no instalados a propósito.

### 5.2 Subagentes y modelo (`Agent` → `model`)
| Tarea | Agente / modelo |
|---|---|
| Localizar código, mapear carpeta | `caveman:cavecrew-investigator` o `Explore` con `haiku`/`sonnet` |
| Edición de 1–2 archivos | `caveman:cavecrew-builder` con `sonnet` |
| Tests, i18n, commits | `sonnet` |
| Auditoría de seguridad, bug recurrente, diseño que cruza servidor/cliente | `opus` o `fable` |
No cambiar el modelo de la sesión principal salvo pedido explícito.

---

## 6. Estructura de trabajo recomendada (dentro de `P2-LH/`)

```
P2-LH/
├─ GUIA_USO_OPTIMO_SKILLS_Y_HERRAMIENTAS.md   ← este archivo
├─ modelos/                 ← mover aquí los 4 archivos (o dejarlos y subirlos a /content)
├─ servidor/
│  ├─ sbc.py                ← decidir_estilo, aplicar_reglas, armar_prompt (puro)
│  ├─ app.py                ← Flask + rutas (misma lógica que las celdas de Colab)
│  ├─ requirements.txt
│  └─ tests/                ← test_sbc.py, test_contrato.py
├─ web/
│  └─ index.html            ← 3 pestañas; SERVIDOR configurable en un solo lugar
└─ entrega/                 ← video, enlaces, capturas
```
Ceiling asumido (`ponytail`): para Colab se **pegan** las celdas desde `sbc.py`/`app.py`; no se genera el `.ipynb` automáticamente. Si cambiar entre ambos formatos duele, escribir un script que emita el `.ipynb`.

---

## 7. Flujo paso a paso

### PARTE A — Parcial 2

| # | Paso | Herramienta | Criterio de "hecho" |
|---|---|---|---|
| A0 | `mem-search`, `git init` en la carpeta | `claude-mem` | Sin trabajo duplicado |
| A1 | Fijar contrato (2.1) y diseño de la página propia (título, autor, estilo) | `brainstorming` | Contrato escrito, paleta elegida, contraste AA validado |
| A2 | Exportar modelos en Colab (4 archivos) | usuario | Ya hecho: los 4 archivos están en la carpeta |
| A3 | Probar modelos exportados (cuaderno "Probar modelos exportados") | usuario | Ambos modelos devuelven resultado |
| A4 | Cuenta ngrok + Authtoken (Secretos de Colab) | usuario | Token guardado como secreto, no en celda |
| A5 | Servidor: pasos 1–8 de la guía + **validación de entrada** | `TDD`, `context7` | `pytest` verde para rutas con entradas válidas e inválidas |
| A6 | `index.html` con 2 pestañas, cámara + subida, 13 preguntas | `frontend-design`, `antislop*` | Todas las invariantes de 2.1 cumplidas; título + autor visibles |
| A7 | E2E con servidor real (Colab arrancado) | navegador integrado / `playwright` | Foto → "Perro/Gato %"; formulario → nivel + probabilidades |
| A8 | Estados de error probados (servidor apagado, URL vieja) | `playwright` | Mensaje distinto por tipo de fallo |
| A9 | Revisión | `/code-review`, `/security-review`, `/simplify` | Sin hallazgos importantes abiertos |
| A10 | Publicar página en GitHub Pages | `gh` | URL pública abre y llama al servidor |
| A11 | Video corto (Colab + página) | `ffmpeg-skill` | Muestra servidor activo y las 2 pestañas funcionando |
| A12 | Entregar URL página + URL Colab, **sesión de Colab abierta** | usuario | Verificado con `GET {SERVIDOR}/` desde fuera |

### PARTE B — Proyecto Final (después de A)

Prerrequisito: A completa y con copia de seguridad (la guía lo exige: "Haz una copia de seguridad").

| # | Paso | Herramienta | Criterio de "hecho" |
|---|---|---|---|
| B0 | Copia de seguridad de `index.html` y cuaderno | `cp` / git tag | Punto de retorno |
| B1 | Clave de Gemini en aistudio.google.com → **Secretos de Colab** | usuario | Clave fuera de celdas y de capturas |
| B2 | Verificar modelo Gemini vigente y endpoint (`v1beta ... :generateContent`, cabecera `x-goog-api-key`) | `firecrawl` / `context7` | `MODELO_GEMINI` responde 200 |
| B3 | Tests del SBC (reglas por estilo, nivel, edad; `nivel=None`; edad fuera de catálogo) | `TDD` | `pytest` verde **antes** de escribir las reglas |
| B4 | 4 celdas: config Gemini, SBC, `llamar_gemini`, ruta `/api/recomendacion` — **después** de `/api/adaptabilidad`, **antes** de ngrok | `TDD`, `ponytail` | Test de contrato verde; fallback comprobado con `llamar_gemini` forzado a fallar |
| B5 | Reiniciar sesión y ejecutar todo en orden; comparar URL ngrok con `SERVIDOR` | usuario | URLs idénticas |
| B6 | Pestaña "Cómo aprendo": botón, panel con 5 `select` (V/A), `mostrarPanel` con 3 paneles, `ultimoNivel`, botón "Continuar", `pedirRecomendacion()` | `frontend-design`, `antislop-*` | Las otras pestañas siguen igual (regresión) |
| B7 | Mejoras de nota (prompt + estética + funciones extra) | `brainstorming` | Ver 8.3 |
| B8 | E2E completo: adaptabilidad → nivel → Continuar → 5 preguntas → recomendación + prompt en `details` | `playwright` | Caso feliz + Gemini caído + servidor caído + `nivel=null` |
| B9 | Auditoría | `/security-review`, `security-audit-static`, `intended-vs-implemented` | Cero claves en HTML/repo (`grep` de patrones `AIza`, `ngrok` token) |
| B10 | Publicar y (opcional) migrar servidor a hosting fijo | `gh`, `context7` | `app.py` + `requirements.txt` + variable de entorno |
| B11 | Video + presentación (60 % de la nota) | `ffmpeg-skill`, `pptx`/`docs` | Se aprecia lo agregado en B |

---

## 8. Plantillas y checklists accionables

### 8.1 Prompt para IA (adaptado de la guía, endurecido)
```text
Tengo index.html con dos pestañas que usan fetch contra un servidor Flask en Colab.
Te lo pego completo al final. Agrega una tercera pestaña "Cómo aprendo".
Requisitos:
1. Cuestionario de 5 preguntas, cada una con dos opciones: value="V" (visual) y value="A" (auditivo).
2. Al pulsar "Obtener recomendación": POST a SERVIDOR + "/api/recomendacion" con
   {"respuestas":["V","A","V","V","A"],"nivel":ultimoNivel,"edad":<value del select #Age>}.
3. ultimoNivel es global (High|Moderate|Low|null) y se asigna al recibir el resultado de adaptabilidad.
4. Respuesta esperada: {"estilo","recomendacion","prompt"}. Mostrar estilo y recomendación; el prompt en <details>.
5. Mensaje distinto para HTTP 404, otros HTTP, JSON inválido y falta de conexión.
6. Al mostrarse el resultado de adaptabilidad, aparece el botón "Continuar".
7. Mantener la cabecera ngrok-skip-browser-warning en el fetch.
Restricciones: sin claves en el cliente; no cambiar el comportamiento de las otras pestañas;
etiquetas accesibles, foco visible, aria-live en el resultado. Explica cada cambio.
```
Revisar siempre (de la guía): ruta exacta + POST; nombres `respuestas/nivel/edad` y `estilo/recomendacion/prompt`; **ninguna clave en la página**; otras pestañas intactas; poder explicar cada parte.

### 8.2 Casos de prueba mínimos (para `TDD` y `playwright`)
| Caso | Esperado |
|---|---|
| `decidir_estilo(["V","V","A","A","A"])` | `"A"` |
| Empate `["V","V","A","A"]` | `"V"` (regla `>=`) |
| Edad `"6-10"` y `"1-5"` | Mismo consejo de "muy joven" |
| `nivel=None` | No lanza; omite regla de nivel |
| Edad fuera de catálogo | Sin consejo de edad **o** `400` (decidir y documentar) |
| `llamar_gemini` lanza excepción | `200` con texto "(Gemini no respondió…)" + consejos |
| `/api/perros-gatos` sin `imagen` | `400`, no `500` |
| `/api/adaptabilidad` con campo faltante | `400` con nombre del campo |
| Servidor apagado en el navegador | Mensaje "No se pudo conectar…" |

### 8.3 Ideas de mejora (para el 60 % de presentación y el 40 % de contenido)
Elegir pocas y hacerlas bien (`ponytail`): (a) diseño coherente y responsive; (b) historial de recomendaciones en `localStorage`; (c) más reglas SBC (por dispositivo/conexión del formulario de adaptabilidad: p. ej. `Device`, `Internet Type`); (d) barras de probabilidad en vez de texto; (e) botón copiar recomendación; (f) modo oscuro con contraste validado; (g) explicación de por qué el SBC eligió cada consejo (transparencia del SBC, útil para exponer en clase).

### 8.4 Presentación / video (guion de 2–3 min)
1. 10 s: título, autor, objetivo. 2. 30 s: Colab con servidor activo y URL ngrok. 3. 40 s: Perros y gatos (subir foto + cámara). 4. 40 s: Adaptabilidad → nivel + probabilidades. 5. 40 s: Cómo aprendo → estilo + recomendación + prompt del SBC. 6. 10 s: enlaces. Mostrar también el fallback si Gemini falla (demuestra robustez).

---

## 9. Problemas frecuentes (guía + extras)

| Síntoma | Causa probable | Acción |
|---|---|---|
| "No se pudo conectar con el servidor" | Colab apagado, celda 7 sin ejecutar, `SERVIDOR` viejo | Reejecutar arranque, copiar URL nueva, F5 |
| URL de ngrok distinta a la de ayer | Normal | Actualizar `SERVIDOR` |
| `FileNotFoundError` al cargar modelos | Archivos fuera de `/content` o nombre distinto | Revisar panel de archivos |
| Error de token ngrok | Mal copiado | Copiar de nuevo, sin espacios |
| `Address already in use` | Paso 7 ejecutado más de una vez | *Entorno de ejecución → Reiniciar sesión* y todo en orden |
| `NameError` / 404 | Se saltó una celda | Ejecutar desde el paso 1 |
| Error en adaptabilidad | `PREGUNTAS` ≠ `COLUMNAS` | Igualar nombres y orden |
| Cámara no abre | Sin permiso o sin `https` | Permitir acceso o usar "Subir foto" |
| Todo falla tras un rato | Colab desconectó por inactividad (~90 min aprox.; sesión gratis ≤ 12 h) | Reejecutar y actualizar `SERVIDOR` |
| 404 de Gemini | Nombre de modelo ya no disponible | Ver modelos en AI Studio; cambiar solo `MODELO_GEMINI` |
| Gemini 429 / sin respuesta | Límite del plan gratuito | Esperar; el fallback SBC cubre la demo |
| Página de aviso de ngrok en vez de JSON (`SyntaxError`) | Falta cabecera `ngrok-skip-browser-warning` | Añadirla al `fetch` |
| Advertencias de versión al cargar `.pkl`/`.joblib` | Versión de scikit-learn distinta a la de entrenamiento | Fijar versiones |
| Mixed content (https → http) | Página en Pages llamando a URL `http` | Usar siempre la URL `https` de ngrok |

Si un error sobrevive **dos** intentos: `superpowers:systematic-debugging`, aislar un síntoma antes de opinar del otro.

---

## 10. Riesgos y límites conocidos

- **Colab es efímero y no lo controlo yo.** La entrega exige sesión abierta; planificar la demo con margen y tener el fallback (video) listo.
- **Gemini gratuito**: límites de cuota y nombres de modelo cambiantes (la guía lo advierte).
- **Clave visible en el video de referencia**: tratarla como comprometida; no reutilizarla.
- Archivos `.h5`/`.pkl`/`.joblib` no inspeccionados por ejecución; el contenido exacto del modelo (arquitectura, versión) no se pudo confirmar localmente.
- El video no tiene audio: sus detalles se infirieron de capturas, no de narración.
- Nombres de modelos y endpoints de Gemini: verificar en documentación oficial antes de fijarlos; no asumir los del PDF.

---

## 11. Checklist final de entrega

- [ ] Página con **título y nombre del autor** visibles.
- [ ] Parte A: 2 pestañas funcionan contra el servidor real; Parte B: 3 pestañas, botón "Continuar", fallback SBC.
- [ ] Invariantes 2.1 verificadas (rutas, campos, listas, rangos de edad).
- [ ] `pytest` verde (SBC + contrato + validación).
- [ ] Ninguna clave/token en `index.html`, repo, capturas ni video; claves de prueba expuestas revocadas.
- [ ] `SERVIDOR` coincide con la URL ngrok actual; sin `/` final.
- [ ] Página publicada (GitHub Pages) y abre desde otro dispositivo.
- [ ] Video corto mostrando Colab + página + lo agregado.
- [ ] Enlaces: página, Colab (compartido), HTML y archivos necesarios.
- [ ] Sesión de Colab **abierta** y servidor encendido al momento de la revisión.
- [ ] Presentación pulida (60 % de la nota).
- [ ] `superpowers:verification-before-completion` ejecutado con evidencia (salida de tests + captura E2E).
