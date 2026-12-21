# Guía de Selección de Modelos y Matriz de Enrutado — Google Antigravity

Guía operativa para elegir el modelo y nivel de razonamiento **mejor aprovechado** para cada tarea en **Google Antigravity (Desktop + CLI, plan Google AI Pro)**. Criterio: **ajuste exacto a la tarea** (ni quedarse corto ni sobredimensionar).

> **Actualización (`2026-12-21`):** **`Gemini Helium`** (`gemini-helium-*`) sustituye a `Gemini Hydrogen` (`gemini-4-hydrogen-*`, ahora legacy) como modelo titular rápido/mecánico y ejecutor de Orchestrator: misma ventana de 1M tokens y estructura de coste, +5 puntos en Artificial Analysis Index v5.1 (55 vs 50), >40 % menos tokens de salida y hasta 2× más rápido en ciclos de código.

---

## 1. Guía rápida: qué modelo elegir en 10 segundos

| Si vas a hacer... | Selector App Desktop | Alias CLI (`scripts/agy-profiles.sh`) | Por qué este y no otro |
| :--- | :--- | :--- | :--- |
| **Leer, resumir, buscar, triar, traducir, SQL simple o fix de sintaxis** | `Gemini Helium (Low)` o `(Medium)` | `agy-fast` / `agy-mech` | Rápido y ligero; un modelo pesado aquí desperdicia cuota sin aportar calidad. |
| **Boilerplate, CRUD, scripts claros, tests unitarios, edición por lotes** | `Gemini Helium (Medium)` | `agy-mech` | Especificación cerrada y mecánica; aprovecha la velocidad y menor consumo de salida de Helium. |
| **Desarrollo diario: features, refactors locales, Docker/CI, logs, docs** | `Gemini Neon (Medium)` *(alt ligera: `Helium High`)* | `agy-dev` | Mejor relación calidad/velocidad y menor tasa de invenciones; todoterreno por defecto. |
| **Lógica compleja, algoritmos, SQL avanzado, auth/TLS, meta-ingeniería** | `Gemini Neon (High)` | `agy-deep` | Razonamiento sostenido necesario; `Helium Low/Medium` se queda corto y Carbon suele sobrar. |
| **Arquitectura, auditoría de seguridad/bugs sutiles, análisis crítico** | `Gemini Carbon (High)` | `agy-arch` | Máxima profundidad en problemas abiertos, multimódulo o de alto impacto. |
| **Feature grande o refactor estructural tocando muchos archivos** | **Orchestrator (`Neon` + `Helium`)** | `agy-orch` | Planifica con rigor (Neon) y ejecuta ediciones/tests rápido (Helium) con traspaso automático. |
| **Copy persuasivo, 2ª opinión en auditoría o pool Gemini cerca del límite** | `Claude Sonnet 5.5 (Medium)` / `Claude Opus 5.5 (High)` | `agy-claude` / `agy-opus` | Usa la **cuota independiente de Claude** (5 h + semanal) y aporta segunda mirada sin sesgo. |

---

## 2. Reglas de oro: escalado, Orchestrator y cuotas

- **Regla de los 2 fallos:** si una verificación falla **dos veces seguidas**, sube un escalón: `Helium Medium` → `Neon Medium` (o `Helium High`) → `Neon High` → `Carbon High` (o deja que Orchestrator devuelva control al Planificador).
- **Prohibido `Hydrogen (Extra / XHigh)` (legacy):** `Helium (Medium/High)` y `Neon (Medium)` lo superan consumiendo menos tokens y en menos tiempo. Si `Helium (Medium)` se queda corto en un problema arquitectónico, salta a `Neon (Medium/High)`.
- **Cuota Claude independiente:** revisa `View Usage` (App) o `agy usage` (CLI). Si el pool Gemini se acerca al límite en trabajo exigente, conmuta a `Claude Sonnet 5.5` (diario/ejecución) o `Claude Opus 5.5` (planificación/auditoría).
- **Orchestrator recomendado (`Settings > Models > Orchestrator Settings`):** Planificador `Gemini Neon (Medium/High)` + Ejecutor `Gemini Helium (Medium)`.

---

## 3. Identificadores en Antigravity

| Capa | Identificadores válidos | Notas |
| :--- | :--- | :--- |
| **CLI (`agy --model <id>`)** | `gemini-helium-{low,medium,high,xhigh}` · `gemini-4-neon-{low,medium,high,xhigh}` · `gemini-4-carbon-{low,medium,high}` · `gemini-4-hydrogen-{low,medium,high,xhigh}` *(legacy)* · `gemini-pro-orchestrator-neon` · `gemini-pro-orchestrator` *(Carbon)* · `claude-sonnet-5-5-{low,medium,high}` · `claude-opus-5-5-{low,medium,high}` | Verificados con `agy models` en Google AI Pro (`2026-12-21`). |
| **Subagentes (`invoke_subagent`)** | `flash_lite` · `flash` · `inherit` · `pro` | Regla configurada en `core-guardrails/rules/AGENTS.md`. |

---

## 4. Matriz completa de enrutado (8 grupos, 37 subtipos)

| Grupo / Subtipo | Modelo y nivel recomendado | Superficie | Justificación |
| :--- | :--- | :--- | :--- |
| **1. Lectura, comprensión y extracción** | | | |
| 1.1 Lectura y resumen | `Helium (Low/Medium)` | Manual / Subagente `flash` | Condensar contexto largo no exige razonamiento profundo. |
| 1.2 Extracción estructurada (JSON/CSV/tablas) | `Helium (Medium)` | Manual / `flash_lite`–`flash` | Transformación determinista con esquema cerrado. |
| 1.3 Búsqueda y Q&A sobre contexto | `Helium (Low)` | Subagente `research` (`flash`) | Exploración ligera sobre archivos existentes con menos lecturas repetidas. |
| 1.4 Comparación y diffs | `Helium (Medium)` / `Neon (Low)` *(críticos: `Neon Medium`)* | Manual / `flash`–`inherit` | Evaluar impacto semántico pide buen seguimiento de detalles. |
| 1.5 Clasificación y triaje | `Helium (Low)` | Subagente `flash_lite` | Etiquetar y priorizar es la tarea de menor carga cognitiva. |
| **2. Programación y desarrollo** | | | |
| 2.1 Boilerplate y código mecánico | `Helium (Medium)` | Manual / Ejecutor Orchestrator | CRUDs y scripts con spec clara aprovechan la velocidad de Helium. |
| 2.2 Lógica compleja y algoritmos | `Neon (High)` *(extremos: `Carbon High`)* | Manual | Concurrencia y algoritmos no triviales requieren razonamiento sostenido. |
| 2.3 Refactorización local (1–3 archivos) | `Neon (Medium)` *(o `Helium High` / `Sonnet 5.5`)* | Manual / `code-simplifier` (`inherit`) | Mantiene comportamiento exacto con baja tasa de invenciones. |
| 2.4 Refactorización estructural y migraciones | **Orchestrator:** Plan `Neon (High)`/`Carbon (Medium)` + Ejec `Helium (Medium)`/`Neon (Medium)` | **Orchestrator** | Separa análisis multimódulo de edición repetitiva. |
| 2.5 Diseño de arquitectura | `Carbon (High)` *(alt: `Opus 5.5 High`)* | Manual / Planificador Orchestrator | Trade-offs abiertos justifican máxima profundidad desde el inicio. |
| 2.6 Code review y auditoría (seguridad/bugs) | `Carbon (Medium/High)` *(2ª opinión: `Opus 5.5`)* | Manual / Subagente `pro` | Bugs sutiles y seguridad exigen verificación profunda. |
| 2.7 Testing (unitarios, integración, mocks) | `Helium (Medium)` *(casos críticos: `Neon Medium`)* | Manual / Ejecutor Orchestrator | Tests desde spec clara encajan en ejecución rápida y disciplinada. |
| **3. Depuración y rendimiento** | | | |
| 3.1 Depuración simple (sintaxis, imports, tipos) | `Helium (Low/Medium)` | Manual | Stack traces directos se resuelven en un turno. |
| 3.2 Depuración compleja (race conditions, leaks, multicapa) | `Neon (High)` → `Carbon (High)` *(o `Opus 5.5 High`)* | Manual / Subagente `pro` | Exige trazar estado entre capas antes de parchear. |
| 3.3 Análisis de logs y trazas | `Neon (Medium)` *(filtrado inicial: `flash`)* | Manual + Subagente `flash` | Subagente filtra ruido y `Neon Medium` aísla causa raíz. |
| 3.4 Optimización (CPU, memoria, E/S, latencia) | `Neon (High)` *(arquitectónica: `Carbon High`)* | Manual | Detectar cuellos de botella medibles supera a modelos ligeros. |
| **4. Datos y bases de datos** | | | |
| 4.1 SQL básico (SELECT, filtros, JOINs) | `Helium (Low/Medium)` | Manual | Consultas estándar son mecánicas y rápidas. |
| 4.2 SQL complejo (`EXPLAIN`, CTEs, ventanas) | `Neon (High)` | Manual | Reescribir queries lentas exige precisión lógica alta. |
| 4.3 Modelado de datos y migraciones seguras | `Neon (High)` *(prod críticas: `Carbon Medium`)* | Manual | Errores de esquema o migración tienen alto coste de reversión. |
| 4.4 Limpieza y análisis de datos (ETL, validación) | `Helium (Medium)` *(complejos: `Neon Medium`)* | Manual | Scripts ETL bien definidos rinden muy bien en Helium Medium. |
| **5. Sistemas, redes y despliegue** | | | |
| 5.1 Shell y automatización (Bash/Python) | `Helium (Medium)` | Manual | Scripts acotados con verificación directa en terminal. |
| 5.2 Configuración de servicios y redes (TLS, proxies, auth) | `Neon (Medium/High)` | Manual | Errores sutiles aquí abren vulnerabilidades. |
| 5.3 Contenerización e infraestructura (Docker, CI/CD, IaC) | `Neon (Medium)` *(multi-servicio: `Neon High`)* | Manual | Requiere coherencia entre build, red, secretos y permisos. |
| 5.4 Troubleshooting de entorno (deps, puertos, env) | `Helium (Medium)` → `Neon (Medium)` | Manual | Empezar en Helium si es error directo; escalar si hay conflictos. |
| **6. Documentación y escritura** | | | |
| 6.1 Documentación técnica (README, API, docstrings) | `Helium (Medium)` *(o `Neon Low`)* | Manual | Estructura clara apoyada en código real. |
| 6.2 Redacción funcional (correos, informes, propuestas) | `Neon (Low)` *(o `Sonnet 5.5`)* | Manual | Mejor tono y seguimiento de restricciones sin nivel alto. |
| 6.3 Edición y reescritura (estilo, `stop-slop`) | `Helium (Medium)` *(o `Sonnet 5.5`)* | Manual | Reescritura acotada sobre borrador existente. |
| 6.4 Traducción técnica (Markdown, código, placeholders) | `Helium (Low/Medium)` | Manual | Rápido y fiel con terminología técnica y formato. |
| 6.5 Escritura creativa o persuasiva (copy, landings) | `Sonnet 5.5` o `Opus 5.5 (Low/Medium)` | Manual | Mejor matiz estilístico junto a `stop-slop`. |
| **7. Razonamiento, planificación y estudio** | | | |
| 7.1 Planificación técnica (pasos verificables) | `Neon (High)` *(grandes: `Carbon High`)* | Manual / Planificador Orchestrator | Un buen plan ahorra docenas de turnos de corrección. |
| 7.2 Explicación y tutoría | `Neon (Low/Medium)` | Manual | Claridad pedagógica y baja tasa de invenciones. |
| 7.3 Razonamiento formal y matemático | `Neon (XHigh)` o `Carbon (High)` | Manual | Demostraciones y lógica formal justifican esfuerzo máximo. |
| 7.4 Análisis crítico y decisiones | `Carbon (High)` o `Opus 5.5 (High)` | Manual | Detectar premisas falsas y puntos ciegos exige máxima crítica. |
| 7.5 Brainstorming | `Neon (Medium)` *(o `Sonnet 5.5`)* | Manual | Equilibrio entre amplitud y pragmatismo técnico. |
| **8. Tareas agénticas y flujo de trabajo** | | | |
| 8.1 Ejecución multi-paso autónoma | **Orchestrator:** Plan `Neon (Medium/High)` + Ejec `Helium (Medium)` | **Orchestrator** | Caso de uso nativo de Orchestrator con traspaso automático y menor latencia. |
| 8.2 Edición por lotes (decenas de archivos) | `Helium (Medium)` *(o Ejecutor Orchestrator)* | Manual / Subagente `flash` | Cambios homogéneos ya especificados maximizan velocidad y ahorro de tokens. |
| 8.3 Meta-ingeniería de agentes (reglas, hooks, skills) | `Neon (High)` *(críticas: `Carbon Medium`)* | Manual | Impacta en todas las sesiones futuras; exige precisión máxima. |
