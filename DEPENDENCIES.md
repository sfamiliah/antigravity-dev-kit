# Dependencias Externas (Referenciar, no copiar)

Este repositorio **no redistribuye código fuente de terceros**. Todos los componentes externos se referencian aquí y en [dependencies.lock.json](dependencies.lock.json) con su URL oficial, commit/versión fijados y licencia verificada.

> **Nota sobre licencias restrictivas:** Ningún componente listado usa licencias no comerciales (como PolyForm Noncommercial, p. ej. `NadirClaw`). Todos los componentes recomendados usan licencias permisivas (**MIT** o **Apache-2.0**).

## 1. Skills y subagentes de terceros (instalables opcionalmente con `install.py --with-third-party`)

| Componente | Repositorio oficial | Commit fijado | Licencia | Uso / Integración |
| :--- | :--- | :--- | :--- | :--- |
| **`superpowers`** | `https://github.com/obra/superpowers` | `522986dabe61efd8bee711a6ffe30df679cf6195` | **MIT** | Plugin separado `superpowers` (15 skills, sin `hooks/`). |
| **`ui-ux-pro-max`** | `https://github.com/nextlevelbuilder/ui-ux-pro-max-skill` | `527fd5e888f929b0b58473136ae25a95c82d700e` | **MIT** | Skill en `core-dev-skills/skills/ui-ux-pro-max/` (100 % offline, CSVs + Python stdlib BM25). |
| **`impeccable`** *(solo MD + `reference/`)* | `https://github.com/pbakaus/impeccable` | `637e3adaa1adc72a38bbb80c82e1f200f239ceec` | **Apache-2.0** | Skill en `core-dev-skills/skills/impeccable/` (sin binario Rust ni `npx`). |
| **`webapp-testing`** | `https://github.com/anthropics/skills` | `c82f95bc9d46711013adb11f692bcd915f559ce0` | **Apache-2.0** | Cherry-pick en `core-dev-skills/skills/webapp-testing/` (`SKILL.md` + `scripts/with_server.py`). |
| **`code-simplifier`** | `https://github.com/anthropics/claude-plugins-official` | `03ee161f621d745fa84a4b88e935cebdbf446fd3` | **Apache-2.0** | Subagente adaptado en `core-dev-skills/agents/code-simplifier.md`. |
| **`stop-slop`** | `https://github.com/hardikpandya/stop-slop` | `8da1f030185bdfe8471220585162991eaeb970e9` | **MIT** | Skill Markdown en `core-dev-skills/skills/stop-slop/`. |
| **`animate` y `animation-performance`** | `https://github.com/emilkowalski/skills` | `82d613b20ae1ef6e8c1951232d8f8edabf784f95` | **MIT** | Cherry-pick de 2 skills web en `core-dev-skills/skills/`. |

## 2. Inspiración y atribución de archivos propios

Los archivos incluidos en `plugins/core-guardrails/` y `plugins/core-dev-skills/skills/security-review/` fueron escritos/reescritos específicamente para Antigravity 2.0 inspirándose en los principios de:
- `https://github.com/multica-ai/andrej-karpathy-skills` (**MIT**, commit `2c606141936f1eeef17fa3043a72095b4765b9c2`) — 4 principios base en `AGENTS.md`.
- `https://github.com/vudovn/ag-kit` (**MIT**, commit `549ba3dc2eb1d40fccb5b6d792eba4101c80cd69`) — referencia inicial de patrones destructivos (script `safety-gate.py` escrito desde cero en Python stdlib).
- `https://github.com/affaan-m/everything-claude-code` (**MIT**, commit `055ab4aecca6096ca4c569195bd5392ad80f69e7`) — referencia de checklist OWASP (reescrito con escaneo determinista offline).

## 3. Herramientas CLI y servidores MCP opcionales (instalación externa)

| Herramienta | Origen oficial | Versión / Digest fijado | Licencia | Propósito |
| :--- | :--- | :--- | :--- | :--- |
| **`codebase-memory-mcp`** | `https://github.com/DeusData/codebase-memory-mcp` | `v0.13.0` (`linux-amd64.tar.gz` SHA-256: `599b1acb8330842e7a696265e33fbf00b9a251a52feb7e95fbb8fc84c9d20b89`) | **MIT** | Binario para el plugin bajo demanda `cbm-graph` (`disabled: true`). |
| **Context7 MCP** | `https://mcp.context7.com/mcp` (Upstash) | Streamable HTTP | Servicio SaaS *(capa gratuita 1.000 req/mes)* | Endpoint del plugin bajo demanda `c7-docs` (`disabled: true`; cada usuario introduce su propia `CONTEXT7_API_KEY`). |
| **`osv-scanner`** | `https://github.com/google/osv-scanner` | `v2.7.1` | **Apache-2.0** | Auditoría determinista offline de vulnerabilidades (SCA) en `security-review`. |
| **`gitleaks`** | `https://github.com/gitleaks/gitleaks` | `v8.30.1` | **MIT** *(CLI core)* | Escaneo determinista offline de secretos en `security-review`. |
| **`ruff`** | `https://github.com/astral-sh/ruff` | `0.17.7` | **MIT** | Lint y reglas de seguridad Python en `post-edit-check.py` y `security-review`. |
| **`repomix`** *(Docker sin red)* | `https://github.com/yamadashy/repomix` (`ghcr.io/yamadashy/repomix`) | `sha256:136d5d58386b1f9190ba53e1dc4c0c00978e51c7dd5cc3fe3629602ea9bd6006` | **MIT** | Empaquetado puntual de repositorios con `scripts/repomix-docker.sh`. |
