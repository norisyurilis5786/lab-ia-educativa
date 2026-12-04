# Parte B — Pestaña "Cómo aprendo" (SBC + Gemini)

Continúa la Parte A (`2026-12-03-parte-a-design.md`). Diseño aprobado: canvas https://claude.ai/artifact/JXSnCZV1GRQXmpXfAtzfv8 (copia en `docs/design/Main.dc.html`). Guía de origen: `Proyectofinal_IA_virtual.pdf`.

## Decisiones (verificadas)
- Modelo Gemini: `gemini-3.5-flash-lite` (vigente y gratis en AI Studio, dic 2026). Endpoint `POST https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent`, cabecera `x-goog-api-key`.
- Clave en Secretos de Colab (`GEMINI_API_KEY`); sin clave → el servidor sigue y responde solo con los consejos del SBC.
- Misma arquitectura de A: todo en `servidor/app.py`; Gemini se inyecta (`generar_texto`) para probar sin red.

## Contrato `POST /api/recomendacion`
Entrada JSON: `{"respuestas":["V","A","V","V","A"], "nivel":"High"|"Moderate"|"Low"|null, "edad":"1-5"|"6-10"|"11-15"|"16-20"|"21-25"|"26-30"}`.
Salida: `{"estilo":"visual"|"auditivo", "recomendacion":str, "prompt":str, "consejos":[str], "gemini":bool}`.
- `gemini:false` → `recomendacion` son los consejos del SBC (una línea `- …` cada uno); la página muestra el aviso.
- `400` si: JSON inválido; `respuestas` no es lista de exactamente 5 con `V`/`A`; `nivel` fuera de catálogo; `edad` ausente o fuera de catálogo.

## SBC (reglas de la guía, sin cambios)
`decidir_estilo` (V gana empates), `aplicar_reglas(estilo, nivel, edad)` → lista de consejos (estilo + nivel si hay + edad), `armar_prompt(consejos)` con el texto de la guía (tutor amable, español, de tú, 4–5 pasos con ejemplo, máx. 200 palabras).

## Página
- Tercera pestaña "Cómo aprendo": 5 `fieldset` con radios `name="q1".."q5"` (`value` V/A). Chips de nivel y edad (nivel "sin evaluar" si no hay). Botón "Continuar: ¿cómo aprendo mejor?" visible tras evaluar adaptabilidad.
- Envía `{respuestas, nivel: ultimoNivel, edad: <value de select Age>}` con la cabecera ngrok.
- Respuesta de Gemini (markdown ligero) se dibuja con DOM seguro (listas numeradas, negritas), nunca con `innerHTML`.
- Aviso `role="status"` si `gemini:false`. `<details>`: línea de conteo de estilo (calculada en el cliente), consejos aplicados y prompt.
- Errores diferenciados igual que en A.

## Pruebas
Unitarias del SBC y de `llamar_gemini` (con `post` falso: URL, cabecera, partes `thought`, respuesta vacía, error HTTP); rutas con generador falso (ok, falla → respaldo, sin generador, 400s); contrato de la página (radios, ruta, sin claves); E2E en navegador con servidor local.

## Riesgos
Cuota gratuita de Gemini y cambio de nombres de modelo → respaldo SBC y `MODELO_GEMINI` en una sola constante del cuaderno.
