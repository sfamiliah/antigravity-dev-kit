---
name: evolve-skill
description: >-
  Use when the user asks to refine, update, or evolve an existing skill based on
  concrete evidence from a session, keeping SKILL.md thin and moving detail into
  references/. Do not trigger automatically during normal coding.
---

# Evolución de Skills Gateada por Evidencia

Actualiza una skill existente únicamente cuando una sesión real haya evidenciado una laguna concreta, evitando el crecimiento descontrolado del núcleo.

## Protocolo
1. **Exige evidencia concreta:** identifica qué falló o faltó en una sesión real (si no hay evidencia específica, no modifiques la skill).
2. **Lee la skill objetivo** y comprueba su tamaño actual.
3. **Aplica la regla de delgadez:**
   - El núcleo de `SKILL.md` debe mantenerse conciso (~20–30 líneas de protocolo).
   - Coloca el conocimiento nuevo, checklists extensos o ejemplos en `references/<tema>.md` dentro de la misma skill.
   - En `SKILL.md` añade como máximo una línea-puntero relativa hacia el archivo en `references/`.
4. **Propón el diff exacto y pide confirmación** antes de escribir cambios.
5. Si la skill vive en un repositorio Git, sugiere un commit separado del trabajo de la sesión con prefijo `feat(skill/<nombre>): <resumen> (evidencia: <sesión>)`.
