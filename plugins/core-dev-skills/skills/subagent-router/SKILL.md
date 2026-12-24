---
name: subagent-router
description: >-
  Use before calling invoke_subagent to select the optimal subagent TypeName,
  model tier (flash_lite, flash, inherit, pro), and escalation path according to
  task type and the model-routing.md matrix.
---

# Enrutador de Subagentes (`subagent-router`)

Selecciona el subagente y `Model` tier exactos antes de invocar `invoke_subagent`. Objetivo: ajuste exacto a la tarea (ni quedarse corto ni sobredimensionar) con mínimo privilegio en herramientas y mínimo coste en reposo.

## 0. Cuándo delegar vs resolver directo

**Delegar solo si se cumple >= 1 señal:**
- Exploración incierta de `> 5` archivos que contaminaría el contexto padre → `research` (`flash`).
- `>= 2` subtareas independientes sin archivos compartidos ejecutables en paralelo → `invoke_subagent` en paralelo.
- Logs, diffs o salidas largas que solo necesitas resumidas → `research` (`flash`).
- Revisión independiente de seguridad/bugs o simplificación post-tests → `research` (`pro`) o `code-simplifier` (`inherit`).

**No delegar (resolver en sesión padre):**
- Cambios acoplados en `<= 3` archivos.
- Tareas triviales (1–2 lecturas directas o pregunta breve).
- Tareas que dependen del estado conversacional fino o escrituras compartidas.
- Sesión en **Orchestrator** (`2.4`/`8.1`) o en **modo estudio/tutor**.

## 1. Catálogo activo de subagentes

| `TypeName` | `Model` explícito | Privilegios | Rol principal |
| :--- | :--- | :--- | :--- |
| `research` *(built-in)* | `flash_lite` | Solo lectura + búsqueda real (sin red) | Extracción estructurada (JSON/CSV/tablas) y triaje/clasificación rápida (`1.2`, `1.5`). |
| `research` *(built-in)* | `flash` | Solo lectura + búsqueda real (sin red) | Lectura/resumen, búsqueda y Q&A en repo, diffs y filtrado inicial de logs (`1.1`, `1.3`, `1.4`, `3.3` filtro). |
| `research` *(built-in)* | `pro` | Solo lectura + búsqueda real (sin red) | Algoritmos/concurrencia, arquitectura, auditoría seguridad/bugs, depuración compleja, optimización, SQL/migraciones complejas, planificación/crítica y meta-ingeniería (`2.2`, `2.5`, `2.6`, `3.2`, `3.4`, `4.2`, `4.3`, `7.1`, `7.3`, `7.4`, `8.3`). |
| `fast-executor` | `flash` | Lectura, edición, creación y terminal | Boilerplate, tests desde spec, depuración simple, SQL básico/ETL, scripts, docs/traducción y edición por lotes (`2.1`, `2.7`, `3.1`, `4.1`, `4.4`, `5.1`, `6.1`, `6.3`, `6.4`, `8.2`). |
| `dev-specialist` | `inherit` | Lectura, edición, creación y terminal | Refactor funcional local (1–3 archivos), causa raíz en logs, servicios/redes/Docker/CI/entorno y redacción funcional (`2.3`, `3.3`, `5.2`, `5.3`, `5.4`, `6.2`). |
| `code-simplifier` *(opcional)* | `inherit` | Lectura, edición y terminal | Refinamiento de claridad/mantenibilidad post-tests sobre diffs recientes preservando comportamiento (`2.3` post-tests). |
| `browser` *(built-in)* | `flash` | Webview navegador | Navegación e interacción con páginas o apps web live. |
| `image-generator` *(built-in)* | `inherit` | Generación de imágenes | Creación o edición de imágenes desde un brief. |

> **Obligatorio:** Antigravity ignora `model:` en el frontmatter de `agents/*.md` de plugins. Pasa **siempre** el parámetro `Model` explícito en `invoke_subagent` (`flash_lite`, `flash`, `inherit` o `pro`).

## 2. Matriz completa (8 grupos, 37 subtipos de `model-routing.md`)

- **Grupo 1 — Lectura, comprensión y extracción:**
  - `1.1` Resumen → `research` (`flash`)
  - `1.2` Extracción estructurada (JSON/CSV/tablas) → `research` (`flash_lite`) *(escalar a `flash` si hay ambigüedad)*
  - `1.3` Búsqueda y Q&A sobre contexto → `research` (`flash`)
  - `1.4` Comparación y diffs → `research` (`flash`) *(diffs críticos de seguridad/arquitectura → `research` `pro`)*
  - `1.5` Clasificación y triaje → `research` (`flash_lite`)
- **Grupo 2 — Programación y desarrollo:**
  - `2.1` Boilerplate y código mecánico → `fast-executor` (`flash`)
  - `2.2` Lógica compleja y algoritmos → `research` (`pro`) para diseño/revisión; aplicar cambios en sesión padre o `dev-specialist` (`inherit`)
  - `2.3` Refactorización local (1–3 archivos) → `dev-specialist` (`inherit`) para refactor funcional; `code-simplifier` (`inherit`) tras tests en verde sobre diffs recientes
  - `2.4` Refactorización estructural / migraciones multimódulo → **No forzar enjambre**: usar **Orchestrator** (o sesión principal con `dev-flow` + plan)
  - `2.5` Diseño de arquitectura → `research` (`pro`)
  - `2.6` Code review y auditoría (seguridad/bugs) → `research` (`pro`)
  - `2.7` Testing (unitarios, integración, mocks) → `fast-executor` (`flash`) *(casos críticos → `dev-specialist` `inherit`)*
- **Grupo 3 — Depuración y rendimiento:**
  - `3.1` Depuración simple (sintaxis, imports, tipos) → `fast-executor` (`flash`)
  - `3.2` Depuración compleja (race conditions, leaks, multicapa) → `research` (`pro`)
  - `3.3` Análisis de logs y trazas → `research` (`flash`) para filtrar ruido → `dev-specialist` (`inherit`) para causa raíz
  - `3.4` Optimización (CPU, memoria, E/S, latencia) → `research` (`pro`)
- **Grupo 4 — Datos y bases de datos:**
  - `4.1` SQL básico → `fast-executor` (`flash`)
  - `4.2` SQL complejo (`EXPLAIN`, CTEs, ventanas) → `research` (`pro`)
  - `4.3` Modelado de datos y migraciones seguras → `research` (`pro`)
  - `4.4` Limpieza y análisis de datos (ETL, validación) → `fast-executor` (`flash`) *(complejos → `dev-specialist` `inherit`)*
- **Grupo 5 — Sistemas, redes y despliegue:**
  - `5.1` Shell y automatización (Bash/Python) → `fast-executor` (`flash`)
  - `5.2` Configuración de servicios y redes (TLS, proxies, auth) → `dev-specialist` (`inherit`) *(auditoría seguridad → `research` `pro`)*
  - `5.3` Contenerización e infraestructura (Docker, CI/CD, IaC) → `dev-specialist` (`inherit`)
  - `5.4` Troubleshooting de entorno (deps, puertos, env) → `fast-executor` (`flash`) si es directo → `dev-specialist` (`inherit`) si hay conflictos
- **Grupo 6 — Documentación y escritura:**
  - `6.1` Documentación técnica (README, API, docstrings) → `fast-executor` (`flash`)
  - `6.2` Redacción funcional (correos, informes, propuestas) → `dev-specialist` (`inherit`) o sesión principal
  - `6.3` Edición y reescritura (estilo, `stop-slop`) → `fast-executor` (`flash`)
  - `6.4` Traducción técnica (Markdown, código, placeholders) → `fast-executor` (`flash`)
  - `6.5` Escritura creativa/persuasiva → **Sesión principal** *(sin delegar por defecto)*
- **Grupo 7 — Razonamiento, planificación y estudio:**
  - `7.1` Planificación técnica (pasos verificables) → `research` (`pro`) o Planificador Orchestrator
  - `7.2` Explicación y tutoría → **Sesión principal**
  - `7.3` Razonamiento formal y matemático → `research` (`pro`)
  - `7.4` Análisis crítico y decisiones → `research` (`pro`)
  - `7.5` Brainstorming → **Sesión principal** (con skill `brainstorming`)
- **Grupo 8 — Tareas agénticas y flujo de trabajo:**
  - `8.1` Ejecución multi-paso autónoma → **Orchestrator** (no forzar enjambre manual)
  - `8.2` Edición por lotes (decenas de archivos homogéneos) → `fast-executor` (`flash`)
  - `8.3` Meta-ingeniería de agentes (reglas, hooks, skills) → `research` (`pro`) para diseño/auditoría

## 3. Reglas de desempate y mínimo privilegio

1. **Solo lectura primero:** si la subtarea solo inspecciona, busca, extrae o audita, usa siempre el built-in `research` (con `Model: flash_lite`, `flash` o `pro`), nunca un perfil con `edit_file`/`run_command`.
2. **No delegar trivialidades:** para 1–2 lecturas directas o preguntas breves, resuelve en la sesión padre sin coste de subagente.
3. **Respetar Orchestrator:** en `2.4` y `8.1`, si la sesión ya corre en Orchestrator, evita lanzar subagentes redundantes.
4. **Duda entre dos niveles contiguos:** empieza en el nivel menor si el error es barato y verificable; elige el mayor si toca seguridad, migraciones de producción o concurrencia.

## 4. Regla de escalado (Regla de los 2 fallos)

Si un subagente falla **2 veces seguidas** en una verificación (tests, linter, build o criterio de aceptación) o devuelve `ESCALATE_REQUIRED`:

```text
research (flash_lite)
  → research / fast-executor (flash)
    → dev-specialist (inherit)
      → research (pro) / sesión principal
```

- Al escalar, pasa al nuevo subagente el diagnóstico exacto de los 2 fallos previos para no repetir intentos.
- Cuando `research` (`pro`) devuelve diagnóstico/plan, el padre aplica los cambios o los delega con especificación cerrada a `dev-specialist` (`inherit`) o `fast-executor` (`flash`).
