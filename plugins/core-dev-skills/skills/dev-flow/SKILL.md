---
name: dev-flow
description: >-
  Use when the user asks to enter full development mode ("modo desarrollo",
  "dev-flow", "flujo completo") or wants to run an end-to-end autonomous feature
  build with strict verification, model recommendations per phase, and safe
  mobile/remote supervision.
---

# Modo Desarrollo Completo (`dev-flow`)

Orquesta el ciclo completo de ingeniería del kit de principio a fin, indicando el modelo óptimo en cada fase y preparando el entorno para ejecución autónoma segura.

## Protocolo por fases

### Fase 0 — Aislamiento y modelo
- **Modelo recomendado:** `Gemini 4 Neon (Medium)` (estándar), `Neon (High)` (arquitectura/seguridad) u `Orchestrator (Neon)` (ejecución multi-paso autónoma). Si el pool Gemini está cerca del límite, usa `Claude Sonnet 5.5 (Medium)` / `Opus 5.5 (Medium)`.
- Si el cambio afecta a varios archivos o se ejecutará de forma autónoma:
  1. Aísla el trabajo en una rama nueva o `git worktree` (activa `using-git-worktrees` si `superpowers` está instalado). **Nunca** trabajes en modo autónomo directo sobre `main`.
  2. Para activar el gate estricto de cierre (`dev-flow-gate.py`), crea el marcador pasivo `.agy-dev-mode` en la raíz del repo y añádelo a `.git/info/exclude` para no commitearlo:
     ```bash
     touch .agy-dev-mode && grep -qxF '.agy-dev-mode' .git/info/exclude 2>/dev/null || echo '.agy-dev-mode' >> .git/info/exclude
     ```

### Fase 1 — Diseño y Planificación
- **Modelo recomendado:** `Neon (High)` o `Carbon (Medium)` para decisiones de arquitectura; `Neon (Medium)` para features claras.
- Activa `brainstorming` y `writing-plans` (si `superpowers` está instalado), o redacta un plan breve `paso -> criterio verificable`.
- Define explícitamente la **Definition of Done** (comandos exactos de test, build y linter que deben salir en verde).

### Fase 2 — Implementación (TDD y delegación)
- **Modelo recomendado:** `Neon (Medium)` para lógica de negocio; `Helium (Medium)` u `Orchestrator` para boilerplate/tests mecánicos; subagentes `flash_lite` (extracción), `flash` (`research` / `browser`), `inherit` (código).
- Sigue `test-driven-development`: primero test que falla, luego implementación mínima que lo hace pasar (YAGNI, cambios quirúrgicos).
- Si se requiere documentación por versión de un framework cambiante, avisa al usuario para habilitar `c7-docs` (o `context7`).

### Fase 3 — Verificación real y regla de escalado
- **Modelo recomendado:** `Neon (High)` si hay fallos multicapa o debugging complejo.
- Ejecuta la suite completa de tests, compilación y linters (`verification-before-completion`).
- **Regla anti-bucle:** si el mismo test o error falla **2 veces seguidas**, detente, informa al usuario (recibirá notificación push en el móvil si usa Remote Control) y recomienda escalar un nivel de modelo (nunca `Hydrogen XHigh` legacy → pasar a `Helium High` o `Neon Medium/High`).

### Fase 4 — Refinamiento y Auditoría de calidad
- **Modelo recomendado:** `Neon (High)` o `Carbon (Medium)`.
- Ejecuta en orden según aplique:
  1. Subagente `code-simplifier` (si está instalado) sobre el diff con tests en verde.
  2. **Revisión *Goldfish* (cambios grandes o arquitectura):** delega a `research` (`Model: pro`) en contexto fresco pasando únicamente la spec/plan + diff (sin historial de la conversación) para detectar sesgo de confirmación y deriva spec↔código.
  3. `review-diff` para verificar alcance quirúrgico y YAGNI.
  4. `backend-perf` si hubo cambios en consultas SQL, APIs calientes, caché o integraciones síncronas.
  5. `security-review` si hubo cambios en lógica, APIs, autenticación, manejo de archivos o dependencias.
  6. `web-launch-audit` si el entregable es una web lista para producción.

### Fase 5 — Cierre limpio y frontera humana
- Elimina `.agy-dev-mode` si se creó solo para esta tarea.
- Presenta un resumen conciso: archivos tocados, comandos verificados con resultado real y estado de `git status`.
- **Frontera de seguridad:** `git push`, lectura de `.env` o limpieza de Docker siempre disparan `force_ask` vía `safety-gate.py`; en modo autónomo con Remote Control, el usuario recibe un aviso push en el móvil para aprobar con un toque.

## Handoff entre sesiones
Si la tarea es larga, el contexto se acerca a compactación o vas a cambiar de fase/modelo en una sesión limpia, emite un bloque compacto de traspaso (sin volcar historial):
1. **Estado verificado:** qué tests/checks pasan ya y con qué comando.
2. **Archivos tocados:** lista breve con el rol de cada cambio.
3. **Decisiones cerradas:** compromisos ya tomados que no deben reabrirse.
4. **Bloqueos / deuda deliberada:** riesgos abiertos o atajos temporales asumidos.
5. **Siguiente paso exacto:** primera acción concreta para arrancar en frío.

## Modo autónomo (`/goal` + Remote Control móvil)
Para trabajar sin supervisión continua:
1. Lanza la tarea con `/goal` indicando el objetivo y los comandos de verificación.
2. Mantén activos `Terminal Sandbox` + `safety-gate.py` (nunca desactives controles para ganar autonomía).
3. El agente itera dentro del worktree y solo interrumpe al usuario (vía notificación push en la app móvil) al terminar, si se bloquea tras 2 fallos seguidos o al llegar a una frontera irreversible (`git push`, `.env`, red fuera del sandbox).
