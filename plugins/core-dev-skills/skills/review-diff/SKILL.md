---
name: review-diff
description: >-
  Use when the user asks to review, audit, or sanity-check a git diff or pending
  changes before committing (e.g., "revisa mi diff", "audita antes de commit",
  "review-diff"). Focuses on YAGNI, simplicity, surgical scope, and verification.
---

# Auditoría Pre-Commit de Diff (YAGNI)

Inspecciona los cambios pendientes en el repositorio actual y entrega una auditoría concisa orientada a simplicidad y rigor antes de hacer commit.

## Protocolo
1. Ejecuta `git status -sb` y revisa el diff real (`git diff --staged` y `git diff`; si no hay cambios locales, pregunta qué rango de commits revisar). Ejecuta también [scripts/diff_integrity.py](./scripts/diff_integrity.py) (`python3 <ruta_a_esta_skill>/scripts/diff_integrity.py`, añadiendo `--staged` o `--ref <rango>` según corresponda) para detectar automáticamente señales de *reward hacking* (tests desactivados, caída de aserciones, errores silenciados o supresores nuevos).
2. Evalúa estrictamente cinco ejes:
   - **Alcance quirúrgico:** cambios no relacionados con el objetivo, formateo accidental o ruido.
   - **Simplicidad / YAGNI:** antes de aceptar código nuevo, pregunta si ya existe en la librería estándar, navegador o framework; detecta abstracciones prematuras, helpers de un solo uso, dependencias o código muerto innecesario, y deja anotado cualquier atajo/deuda deliberada si se asume conscientemente.
   - **Correctitud y casos borde:** errores lógicos, fugas de memoria/recursos, manejo de errores silencioso.
   - **Seguridad:** secretos, `.env`, rutas absolutas personales o artefactos temporales colados.
   - **Verificación:** confirma si los tests, compilación o linters aplicables se han ejecutado o qué comando falta correr.
3. Responde con un bloque estructurado: **Veredicto** (`Listo` / `Ajustar antes de commit`), **Hallazgos priorizados** (`archivo:línea` + sugerencia mínima) y **Verificación pendiente**. No edites archivos salvo que el usuario lo pida.
