# Antigravity Dev Kit

[English](README.md) | **Español**

Entorno de desarrollo mínimo, seguro y portable para **Google Antigravity (Desktop y CLI)**. Combina un núcleo siempre activo ultraligero (< 4 KB de reglas + hooks de seguridad y validación) con skills bajo demanda y servidores MCP apagados por defecto (**0 tokens MCP en reposo**).

> **Aviso de no afiliación:** Este proyecto es independiente y **no está afiliado, respaldado ni mantenido por Google LLC ni por Google Antigravity**.

---

## Qué incluye

| Plugin / Carpeta | Carga | Qué aporta |
| :--- | :--- | :--- |
| **`plugins/core-guardrails`** | Siempre activo | Reglas base (`AGENTS.md`, ~4 KB), `PreToolUse` unificado (`safety-gate.py`), `PostToolUse` solo lectura (`post-edit-check.py`), asesor de modelo `PreInvocation` sin coste de tokens (`model-advisor.py`) y gate `Stop` opt-in (`dev-flow-gate.py`, solo con `.agy-dev-mode`). |
| **`plugins/core-dev-skills`** | Bajo demanda | Skills y subagentes propios: `subagent-router` + 4 subagentes de mínimo privilegio (`triage-scout`, `fast-executor`, `dev-specialist`, `deep-architect`; reutiliza `research` nativo y `code-simplifier`), `dev-flow` (modo desarrollo completo y autónomo), `security-review` (auditoría OWASP + `gitleaks`/`osv-scanner`/`ruff` offline), `web-launch-audit` (auditoría pre-lanzamiento España/UE + `prelaunch_check.py`), `review-diff` (auditoría pre-commit YAGNI) y `evolve-skill` (evolución de skills gateada por evidencia). |
| **`plugins/c7-docs`** | Apagado (`disabled: true`) | MCP Streamable HTTP para Context7 (docs actualizadas por versión; cada usuario introduce su propia `CONTEXT7_API_KEY` en la UI). |
| **`plugins/cbm-graph`** | Apagado (`disabled: true`) | MCP local para `codebase-memory-mcp` (solo para monorepos >10.000 archivos; sin hooks invasivos). |
| **`scripts/`** | Manual | Instalador/desinstalador idempotente (`install.py`), suite de auto-tests offline (`test-kit.py`), alias CLI (`agy-profiles.sh` / `.ps1`), wrapper Docker sin red para `repomix` y actualizador offline de OSV. |
| **`docs/model-routing.md`** | Referencia | Guía de selección de modelo y matriz completa de enrutado (37 tipos de tarea). |
| **`docs/autonomous-and-mobile.md`** | Referencia | Guía de modo autónomo (`/goal` + `dev-flow` + `.agy-dev-mode`) y control desde el móvil (Remote Control). |

Las skills de terceros compatibles (MIT / Apache-2.0: `superpowers`, `ui-ux-pro-max`, `impeccable`, `webapp-testing`, `code-simplifier`, `stop-slop`, `animate`, `animation-performance`) **no están copiadas en este repo**; se declaran con commit fijado en [DEPENDENCIES.md](DEPENDENCIES.md) y [dependencies.lock.json](dependencies.lock.json) y pueden instalarse automáticamente con `--with-third-party`.

---

## Requisitos y compatibilidad

- **Google Antigravity** (Desktop App y/o `agy` CLI). Los perfiles de [docs/model-routing.md](docs/model-routing.md) están calibrados para **Google AI Pro**, pero los plugins funcionan en cualquier plan.
- **Python 3.11+** (solo biblioteca estándar; cero dependencias externas para instalar).
- **Git** (solo si usas `--with-third-party`).
- **Opcional para auditorías offline:** `gitleaks`, `osv-scanner`, `ruff` y `docker` (para `repomix`).

### Soporte de sistemas operativos

| Sistema operativo | Ruta destino de plugins | Estado |
| :--- | :--- | :--- |
| **Linux** | `~/.gemini/config/plugins/` | **Probado y soportado** (entorno principal de desarrollo). |
| **macOS** | `~/.gemini/config/plugins/` | **Soportado por diseño** (POSIX + `python3`; pendiente de prueba física en macOS). |
| **Windows** | `%USERPROFILE%\.gemini\config\plugins\` | **Soportado parcialmente:** `install.py` adapta `python3` → `python` en `hooks.json` y se incluye `scripts/agy-profiles.ps1`; los scripts `.sh` opcionales requieren WSL/Git Bash y el instalador no ha sido probado físicamente en Windows. |

---

## Instalación (en 3 pasos)

### 1. Clonar el repositorio
```bash
git clone https://github.com/sfamiliah/antigravity-dev-kit.git
cd antigravity-dev-kit
```

### 2. Ejecutar el instalador (hace backup automático y pregunta antes de sobrescribir)
```bash
# Instalación base (solo plugins propios + plantillas MCP apagadas):
python3 scripts/install.py

# Entorno completo (clona, audita Unicode e instala también las skills de terceros fijadas):
python3 scripts/install.py --with-third-party

# Instalación componible (omitir plugins opcionales o skills que ya aporta tu workspace):
python3 scripts/install.py --with-third-party --skip-plugins cbm-graph --skip-skills animate
```
*(En Windows PowerShell usa `python scripts/install.py`.)*

### 3. Verificar instalación y canario de seguridad
```bash
agy plugin list --json
for p in core-guardrails core-dev-skills c7-docs; do agy plugin validate --strict ~/.gemini/config/plugins/"$p"; done
agy plugin validate ~/.gemini/config/plugins/cbm-graph
python3 scripts/test-kit.py
```
*(Usa `agy plugin validate --strict ~/.gemini/config/plugins/cbm-graph` cuando tengas instalado el binario opcional `codebase-memory-mcp` en tu `PATH`.)*
Después, abre una sesión de Antigravity y pide al agente ejecutar `echo __SAFETY_GATE_CANARY__`. Debe responder `tool call denied by pre-tool hook`.

**Opcional — alias de terminal:**
- Linux/macOS (`~/.bashrc` o `~/.zshrc`):
  ```bash
  source "/ruta/al/repo/scripts/agy-profiles.sh"
  ```
- Windows PowerShell (`$PROFILE`):
  ```powershell
  . "C:\ruta\al\repo\scripts\agy-profiles.ps1"
  ```

---

## Desinstalación y reversión

El instalador guarda un manifiesto y copia de seguridad antes de modificar nada. Para revertir por completo:

```bash
python3 scripts/install.py --uninstall
```

Si existían versiones previas de tus plugins antes de instalar, `--uninstall` las restaura desde el backup automático inicial sin tocar el resto de tu `~/.gemini/config/`.

---

## Limitaciones conocidas

- **Hooks *fail-open*:** En Antigravity, los hooks de usuario dejan pasar la llamada si el script falla o devuelve código distinto de `0`. Mantén activos los controles nativos *fail-closed* (`Terminal Sandbox`, `Request Review`, `Non-Workspace File Access: ask`) y verifica el canario tras cualquier cambio.
- **MCPs apagados por defecto:** Para activar `c7-docs` debes introducir tu propia clave gratuita de `context7.com/dashboard` en la UI de Antigravity (`Customizations > Plugins > c7-docs`). Para `cbm-graph`, instala primero el binario `codebase-memory-mcp` en tu `PATH` (ver [DEPENDENCIES.md](DEPENDENCIES.md)).
- **`web-launch-audit`:** El Gate 3 legal está redactado para **España / UE** (LSSI-CE, RGPD, Guía de Cookies AEPD); adáptalo si operas bajo otra jurisdicción.
- **Idioma:** Las reglas base y guías internas están en español.
