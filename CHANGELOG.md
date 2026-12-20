# Changelog

Todos los cambios relevantes de este repositorio se documentan aquí siguiendo [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/).

## [1.0.0] - 2026-12-20

### Añadido
- Plugin `core-guardrails` (`v1.3.0`): reglas base `AGENTS.md` (< 4 KB), hook `PreToolUse` multiplataforma (`safety-gate.py`) y hook `PostToolUse` de solo lectura (`post-edit-check.py`).
- Plugin `core-dev-skills` (`v2.1.0` base): skills propias `security-review` (auditoría OWASP + escáneres offline) y `web-launch-audit` (auditoría pre-lanzamiento España/UE + `prelaunch_check.py`).
- Plugins MCP bajo demanda (`disabled: true`, 0 tokens en reposo): `c7-docs` (Context7 Streamable HTTP) y `cbm-graph` (`codebase-memory-mcp` vía `PATH`).
- Instalador y desinstalador idempotente multiplataforma (`scripts/install.py`) con backup automático, confirmación antes de sobrescribir e instalación opcional de skills de terceros fijadas por commit (`--with-third-party`).
- Perfiles de CLI (`scripts/agy-profiles.sh`, `scripts/agy-profiles.ps1`), wrapper Docker sin red para `repomix`, actualizador de base offline OSV y guía/matriz de enrutado de modelos (`docs/model-routing.md`).
- Manifiesto reproducible de dependencias externas (`dependencies.lock.json` y `DEPENDENCIES.md`) con licencias verificadas.
