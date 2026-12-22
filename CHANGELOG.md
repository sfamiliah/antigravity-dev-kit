# Changelog

Todos los cambios relevantes de este repositorio se documentan aquí siguiendo [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/).

## [1.3.3] - 2026-12-22

### Añadido
- **`core-guardrails` (`AGENTS.md`, `v1.5.3`):** sustituida la antigua línea `Aviso de modelo principal` por la sección compacta `## 6. Modelo para siguiente fase`, que emite 1 línea neutra al cierre solo en cambio de fase claro, bloque multiarchivo o tras 2 fallos seguidos (calla en turnos rutinarios, sin hooks `Stop` ni skills pesadas).
- **`scripts/test-kit.py`:** ajustado el límite de `AGENTS.md` a `4.5 KB` (`4608` bytes) y añadida aserción para `Siguiente fase sugerida:`.

## [1.3.2] - 2026-12-22

### Corregido
- **`core-guardrails` (`AGENTS.md`, `v1.5.2`):** eliminadas las referencias residuales a `triage-scout` y `deep-architect` en la directiva de `invoke_subagent` (alineado con `v1.3.1`).
- **`scripts/install.py`:** al reinstalar sin `--with-third-party`, preserva únicamente las skills y agentes de terceros declarados en `dependencies.lock.json`, evitando que agentes propios retirados (`triage-scout.md`, `deep-architect.md`) sobrevivan al actualizar desde `v1.3.0`.
- **`scripts/test-kit.py`:** añadidos tests de regresión para limpieza de agentes retirados en reinstalación y ausencia de referencias obsoletas en `AGENTS.md`.

## [1.3.1] - 2026-12-22

### Corregido
- **`core-dev-skills` (`agents/` y `subagent-router`):** alineado con el esquema nativo de Antigravity 2.0:
  - Eliminado el campo `model:` (ignorado por Antigravity en `agents/*.md`) de `fast-executor.md` y `dev-specialist.md`; el tier se pasa siempre explícito en `invoke_subagent`.
  - Eliminados `triage-scout.md` y `deep-architect.md` (declaraban herramientas no nativas `grep_search`/`find_by_name`/`list_dir` y solapaban con el built-in `research`); todas las tareas de lectura, triaje y análisis profundo se enrutan al built-in `research` (sandbox solo lectura con búsqueda real) con `Model: flash_lite`, `flash` o `pro`.
- **`scripts/agy-profiles.ps1`:** eliminado BOM UTF-8 (`0xFEFF`) para mantener 0 caracteres Unicode prohibidos en el repositorio.
- **`scripts/test-kit.py`:** valida ausencia de `model:` en `agents/*.md`, solo herramientas nativas válidas y cero BOM UTF-8 en `scripts/`.

## [1.3.0] - 2026-12-22

### Añadido
- **`core-dev-skills` (`v2.4.0` — Enrutador de subagentes por tipo de tarea):**
  - Skill `subagent-router` con la matriz completa de 8 grupos y 37 subtipos de `docs/model-routing.md`, reglas de mínimo privilegio, respeto a Orchestrator (`2.4`/`8.1`) y escalado automático tras 2 fallos seguidos (`ESCALATE_REQUIRED`).
  - 4 subagentes globales con `subagent: true`, `mainAgent: false` y `tools` de mínimo privilegio: `triage-scout` (`flash_lite`, solo lectura), `fast-executor` (`flash`, edición/terminal), `dev-specialist` (`inherit`, edición/terminal) y `deep-architect` (`pro`, solo lectura). Reutiliza `research` nativo (`flash`) y `code-simplifier` (`inherit`) para evitar duplicados.
- **`scripts/test-kit.py`:** añadido `test_subagent_router_and_agents()` para validar frontmatter, tiers, mínimo privilegio (solo lectura) y límite `< 4 KB` en `AGENTS.md`, más verificación de agentes propios y de terceros en reinstalación.

### Cambiado
- **`core-guardrails` (`AGENTS.md`, `v1.5.1`):** actualizada en 1 línea la directiva de `invoke_subagent` para activar `subagent-router` manteniendo `AGENTS.md` por debajo de 4 KB (`3903` bytes).
- **`scripts/install.py`:** al reinstalar sin `--with-third-party`, preserva únicamente los agentes de terceros (como `code-simplifier.md`) sin sobrescribir las actualizaciones de los agentes propios de `core-dev-skills`.

## [1.2.2] - 2026-12-21

### Corregido
- **`core-guardrails` (`AGENTS.md`):** compactado por debajo de 4 KB (`< 4000` bytes) sin perder reglas.
- **`core-guardrails` (`dev-flow-gate.py`):** añadido manejo seguro de `TimeoutExpired`/`OSError` en subprocesos y ejecución por lotes de `ruff` sobre todos los `.py` modificados en una única llamada.
- **`scripts/install.py` y `scripts/test-kit.py`:** al reinstalar sin `--with-third-party`, se preservan las skills y agentes de terceros ya presentes dentro de `core-dev-skills/` (con test de regresión).

## [1.2.1] - 2026-12-21

### Cambiado
- **Migración a `Gemini Helium` (`gemini-helium-*`) como sucesor de `Gemini Hydrogen`:**
  - `scripts/agy-profiles.sh` y `scripts/agy-profiles.ps1`: actualizados `agy-fast` (`gemini-helium-low`) y `agy-mech` (`gemini-helium-medium`), verificados con `agy models`.
  - `plugins/core-guardrails/scripts/model-advisor.py` y `scripts/test-kit.py` (8/8): soporte nativo para `Gemini Helium` (mantiene aviso sobre `Hydrogen XHigh` legacy, recomienda `Helium Low/Medium` en tareas ligeras y escala a `Neon High`/`Carbon`/`Orchestrator` si se usa `Helium Low/Medium` en arquitectura/seguridad).
  - `docs/model-routing.md`, `docs/autonomous-and-mobile.md`, `plugins/core-guardrails/rules/AGENTS.md` y `plugins/core-dev-skills/skills/dev-flow/SKILL.md`: actualizada la matriz completa de enrutado, el ejecutor recomendado de Orchestrator (`Gemini Helium Medium`) y los IDs CLI verificados (eliminado el obsoleto `gemini-pro-orchestrator-argon`).

## [1.2.0] - 2026-12-21

### Añadido
- **`core-dev-skills` (`dev-flow`, `v2.3.0`):** nueva skill bajo demanda que orquesta el flujo completo de desarrollo (aislamiento en worktree → planificación → TDD → verificación real → `code-simplifier` → `review-diff` → `security-review`/`web-launch-audit`), con recomendación de modelo por fase y protocolo para modo autónomo (`/goal` + Remote Control móvil).
- **`core-guardrails` (`model-advisor.py`, `v1.5.0`):** hook `PreInvocation` ligero (`invocationNum == 0`, **0 tokens al modelo** vía `metadata.user_markdown`) que avisa discretamente al usuario ante desajustes claros entre `modelName` y la tarea.
- **`core-guardrails` (`dev-flow-gate.py`, `v1.5.0`):** hook `Stop` opt-in y de solo lectura (solo activo cuando existe el marcador pasivo `.agy-dev-mode` en el workspace, con protección anti-bucle vía `continuationActive`) que impide cerrar si hay errores de sintaxis Python/JSON/Bash o de `ruff` en archivos modificados.
- **`docs/autonomous-and-mobile.md`:** guía paso a paso para activar Remote Control nativo (app móvil/QR y navegador con notificaciones push) y ejecutar sesiones autónomas seguras con `/goal`, `dev-flow` y `safety-gate.py`.
- **`scripts/test-kit.py`:** añadidos tests deterministas para `model-advisor.py` (7/7) y `dev-flow-gate.py` (5/5).

## [1.1.1] - 2026-12-21

### Corregido
- **`core-guardrails` (`safety-gate.py`):** cerrado bypass en comandos con `.ssh/id_ecdsa`/`.ssh/id_dsa` (rutas relativas), soporte de separadores shell sin espacio tras `.env` (`cat .env|grep`, `cat .env;echo`), y exclusión de claves públicas `.pub` para evitar falsos positivos al leer `id_*.pub`.
- **`scripts/test-kit.py`:** añadidos 5 tests de regresión para claves `id_ecdsa`, claves públicas `.pub` y separadores sin espacio tras `.env` (57/57 casos en `safety-gate.py`).

## [1.1.0] - 2026-12-21

### Añadido
- **`core-guardrails` (`safety-gate.py` `v1.4.0`):** protección unificada de secretos en un único proceso `PreToolUse` sobre `read_file`, `view_file` y `run_command` (`deny` en claves privadas `.ssh/id_*`, `*.pem`/`*.key`/`*.p12`/`*.pfx`, `.aws/credentials`, `.netrc`, `.claude_env`, `.gemini/*oauth*`; `force_ask` en `.env*`, `.claude.json`, `secrets.*`, `printenv`, `env` sin argumentos y lectura de `.env` por shell, excluyendo plantillas `.env.example`/`.sample`/`.template`/`.dist`).
- **`core-dev-skills` (`v2.2.0`):** promovidas las skills genéricas `review-diff` (auditoría pre-commit YAGNI) y `evolve-skill` (evolución de skills gateada por evidencia).
- **`scripts/install.py`:** flags componibles `--skip-plugins` (ej. `cbm-graph,c7-docs`) y `--skip-skills` (ej. `animate`) con validación de nombres y soporte completo en backup/reinstalación/`--uninstall`.
- **`scripts/update-osv-db.sh`:** añadida semilla mínima `pom.xml` para cubrir vulnerabilidades offline de Maven/Java junto a PyPI y npm.
- **`scripts/test-kit.py`:** suite determinista sin red (stdlib-only) que verifica `safety-gate.py`, `post-edit-check.py` (0 `__pycache__`) e `install.py`.

## [1.0.2] - 2026-12-21

### Corregido
- **`core-guardrails` (`safety-gate.py`):** bloqueo de `git clean --force`, `rm -r -f` / `--recursive --force` separados, rutas críticas y refspecs forzados entrecomillados (`rm -rf "/etc/nginx"`, `git push origin "+main"`) y `curl/wget | sudo sh/bash`.
- **`scripts/install.py`:**
  - Respetar la decisión del usuario al reinstalar (no volver a deshabilitar `c7-docs`/`cbm-graph` si ya tienen entrada en `config.json`).
  - Añadida validación de tipo `isinstance(cfg, dict) and isinstance(cfg.get("plugins"), dict)` al leer `config.json` en `do_install`.
  - Escritura atómica con permisos `0600` (`tempfile.mkstemp` + `os.replace`) al actualizar `config.json` en `--uninstall`.
  - Preservación de plugins de terceros previamente instalados (ej. `superpowers`) en `installedPlugins` al reinstalar sin `--with-third-party`.
  - Actualizado el mensaje final de `Siguiente paso:` para alinear `agy plugin validate --strict` con el `README`.

## [1.0.1] - 2026-12-21

### Corregido
- **`core-guardrails` (`safety-gate.py`):** añadido soporte de flags globales de Git (`-C`, `-c`, `--git-dir`, `--work-tree`, `--no-pager`) en `reset --hard`, `push --force`, `clean -f` y `push`; bloqueo de refspecs forzados (`+rama`), `chmod` recursivo en cualquier orden de argumentos, subrutas críticas bajo `/etc`, `/usr`, `/bin`, `/sbin`, `/boot`, `/root`, y uso de `force_ask` en lugar de `ask` para evitar caché de *Always Allow*.
- **`core-guardrails` (`post-edit-check.py`):** sustituido `python3 -m py_compile` por `ast.parse()` en memoria para garantizar ejecución 100 % de solo lectura (sin crear `__pycache__/*.pyc`).
- **`scripts/install.py`:** `c7-docs` y `cbm-graph` se deshabilitan explícitamente vía `agy plugin disable` en la instalación (ya que Antigravity no aplica `"disabled": true` en `plugin.json` para plugins sin `variables`), `--uninstall` limpia las entradas añadidas en `config.json` sin dejar residuo, y se corrige la preservación de `initialBackup: null` en reinstalaciones sobre perfiles limpios.
- **`core-dev-skills` (`web-launch-audit/SKILL.md`):** reemplazada la ruta absoluta de `prelaunch_check.py` por referencia relativa `./scripts/prelaunch_check.py` para soportar instalaciones con `--target-dir`.
- **`core-guardrails` (`AGENTS.md`) y `README` (`README.md` / `README.es.md`):** aclarado que `code-simplifier` es opcional y ajustado el paso 3 de validación para ejecutar `--strict` sobre `core-guardrails`, `core-dev-skills` y `c7-docs`, y validación estándar en `cbm-graph` si falta `codebase-memory-mcp`.

## [1.0.0] - 2026-12-20

### Añadido
- Plugin `core-guardrails` (`v1.3.0`): reglas base `AGENTS.md` (< 4 KB), hook `PreToolUse` multiplataforma (`safety-gate.py`) y hook `PostToolUse` de solo lectura (`post-edit-check.py`).
- Plugin `core-dev-skills` (`v2.1.0` base): skills propias `security-review` (auditoría OWASP + escáneres offline) y `web-launch-audit` (auditoría pre-lanzamiento España/UE + `prelaunch_check.py`).
- Plugins MCP bajo demanda (`disabled: true`, 0 tokens en reposo): `c7-docs` (Context7 Streamable HTTP) y `cbm-graph` (`codebase-memory-mcp` vía `PATH`).
- Instalador y desinstalador idempotente multiplataforma (`scripts/install.py`) con backup automático, confirmación antes de sobrescribir e instalación opcional de skills de terceros fijadas por commit (`--with-third-party`).
- Perfiles de CLI (`scripts/agy-profiles.sh`, `scripts/agy-profiles.ps1`), wrapper Docker sin red para `repomix`, actualizador de base offline OSV y guía/matriz de enrutado de modelos (`docs/model-routing.md`).
- Manifiesto reproducible de dependencias externas (`dependencies.lock.json` y `DEPENDENCIES.md`) con licencias verificadas.
