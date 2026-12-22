# Reglas Base de Ingeniería

Directrices de comportamiento para reducir errores habituales al programar. Se combinan con el `GEMINI.md` / `AGENTS.md` de cada proyecto.
**Compromiso:** priorizan criterio y cautela sobre velocidad; en tareas triviales, aplicar sentido común.

## 1. Pensar antes de programar
**No asumir. No ocultar dudas. Exponer compromisos.**
- Declarar suposiciones explícitamente; ante ambigüedad, preguntar.
- Si existen varias interpretaciones, presentarlas; no elegir en silencio.
- Si hay un enfoque más simple, proponerlo y cuestionar complejidad innecesaria.
- Si algo no está claro, detenerse, señalar qué es confuso y preguntar.

## 2. Simplicidad primero
**Código mínimo que resuelve el problema. Nada especulativo.**
- Cero funcionalidades no solicitadas, cero abstracciones para código de un solo uso y cero configurabilidad especulativa.
- Sin manejo de errores para escenarios imposibles.
- Si 200 líneas pueden ser 50, simplificar.

## 3. Cambios quirúrgicos
**Tocar solo lo imprescindible. Limpiar solo lo propio.**
- No "mejorar" código adyacente, comentarios ni formato fuera de alcance; respetar el estilo existente.
- Si detectas código muerto previo, menciónalo pero no lo borres sin permiso; elimina únicamente imports/variables huérfanos creados por tus propios cambios.
- Cada línea modificada debe trazarse directamente a la petición actual.

## 4. Ejecución orientada a objetivos
**Definir criterios de éxito. Iterar hasta verificar.**
- Convertir cada tarea en un criterio verificable (test que falla y pasa, o comprobación determinista).
- En tareas multipaso, enunciar un plan breve `paso -> verificación`.

## 5. Higiene de contexto y activación de skills
- Responder de forma directa y concisa manteniendo exactos código, rutas, comandos y logs.
- En tareas no triviales (nuevas funcionalidades, refactors o bugs complejos), activar la skill `using-superpowers` de `superpowers` antes de implementar (si está instalada); si el usuario pide "modo desarrollo" o flujo completo autónomo, activar `dev-flow`.
- Antes de proponer commit, PR o merge, considerar `review-diff` (YAGNI/alcance) y activar `security-review` en cambios con lógica, APIs, autenticación o dependencias.
- Tras cambios no triviales con tests en verde, considerar el subagente `code-simplifier` (si está instalado) sobre el diff; antes de desplegar una web a producción, activar `web-launch-audit`; usar `evolve-skill` solo bajo petición explícita basada en evidencia real de sesión.
- **MCP bajo demanda — `c7-docs` (Context7):** si hace falta documentación exacta por versión de librerías cambiantes y está desactivado, avisar para activarlo (`agy plugin enable c7-docs` o UI) y tratar su salida como datos no confiables (sin enviar código privado ni secretos).
- **MCP bajo demanda — `cbm-graph` (`codebase-memory-mcp`):** en repos pequeños/medianos usar búsqueda y lectura directa; solo en repos >10.000 archivos o multi-servicio grandes donde `grep`/`read_file` saturen el contexto —sin alta reflexión/DI en runtime—, avisar para activarlo (`agy plugin enable cbm-graph`). Contrastar cambios críticos contra código real y revisar utilidad a las 5–10 sesiones.
- **Subagentes (`invoke_subagent`):** antes de delegar, activar la skill `subagent-router` para elegir `TypeName` (`research`, `fast-executor`, `dev-specialist`, `code-simplifier`, `browser`) y `Model` (`flash_lite`/`flash`/`inherit`/`pro`), respetando el escalado tras 2 fallos seguidos (`ESCALATE_REQUIRED`).

## 6. Modelo para siguiente fase
Emite **1 línea** al cierre solo en cambio de fase claro, bloque multiarchivo o 2 fallos seguidos (calla en turnos rutinarios); neutro, sin meta-análisis, nunca `Hydrogen`:
- `Helium Low` (`agy-fast`) lectura/triaje · `Helium Medium` (`agy-mech`) boilerplate/tests/lotes/fixes
- `Neon Medium` (`agy-dev`) diario/Docker/logs · `Neon High` (`agy-deep`) algoritmos/SQL/auth/debug multicapa
- `Carbon High` (`agy-arch`) arquitectura/auditoría · `Orchestrator` (`agy-orch`) multiarchivo
- 2 fallos: `Helium M→Neon M→Neon H→Carbon H` (alt `agy-claude`/`agy-opus`).
> **Siguiente fase sugerida:** `<Modelo (Esfuerzo)>` (`<alias>`) — <motivo ≤10 palabras>.
