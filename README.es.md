# Antigravity Dev Kit

[English](README.md) | **Español**

Entorno de desarrollo mínimo, seguro y portable para **Google Antigravity (Desktop y CLI)**. Combina un núcleo siempre activo ultraligero (< 4.5 KB de reglas + hooks de seguridad y validación) con skills bajo demanda y servidores MCP apagados por defecto (**0 tokens MCP en reposo**).

> **Aviso de no afiliación:** Este proyecto es independiente y **no está afiliado, respaldado ni mantenido por Google LLC ni por Google Antigravity**.

---

## Qué incluye

| Plugin / Carpeta | Carga | Qué aporta |
| :--- | :--- | :--- |
| **`plugins/core-guardrails`** | Siempre activo | Reglas base (`AGENTS.md`, ~4 KB), `PreToolUse` unificado (`safety-gate.py`), `PostToolUse` solo lectura multi-stack (`post-edit-check.py`: Python/JSON/TOML/XML/Bash/JS-TS y `norminette` solo en 42), asesor `PreInvocation` de modelo/subagentes sin coste de tokens (`model-advisor.py`) y gate `Stop` opt-in multi-stack (`dev-flow-gate.py`, solo con `.agy-dev-mode`). |
| **`plugins/core-dev-skills`** | Bajo demanda | Skills y subagentes propios: `subagent-router` (incluye cuándo delegar vs resolver directo) + 2 subagentes de ejecución (`fast-executor`, `dev-specialist`; combina con `research` nativo solo lectura y `code-simplifier` opcional), `dev-flow` (modo desarrollo completo, revisión *Goldfish* y *handoff*), `backend-perf` (rendimiento SQL/caché/resiliencia backend), `security-review` (auditoría OWASP + `gitleaks`/`osv-scanner`/`ruff` offline), `web-launch-audit` (auditoría pre-lanzamiento España/UE + onboarding *self-serve* + `prelaunch_check.py`), `review-diff` (auditoría pre-commit YAGNI + `diff_integrity.py` anti-*reward hacking*), `tutor-mode` (modo estudio anti-spoiler + `study_srs.py` Leitner) y `evolve-skill` (evolución de skills gateada por evidencia). |
| **`plugins/c7-docs`** | Apagado (`disabled: true`) | MCP Streamable HTTP para Context7 (docs actualizadas por versión; cada usuario introduce su propia `CONTEXT7_API_KEY` en la UI). |
| **`plugins/cbm-graph`** | Apagado (`disabled: true`) | MCP local para `codebase-memory-mcp` (solo para monorepos >10.000 archivos; sin hooks invasivos). |
| **`scripts/`** | Manual | Instalador/desinstalador idempotente (`install.py`), diagnóstico en 1 comando (`kit-doctor.py`), telemetría offline a 0 tokens (`kit-metrics.py`), suite de auto-tests offline (`test-kit.py`), alias y helpers CLI (`agy-profiles.sh` / `.ps1`: `agy-doctor`, `agy-stats`, `agy-devmode`, `agy-mcp`, `agy-study`), wrapper Docker sin red para `repomix` y actualizador offline de OSV. |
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

**Opcional — alias y helpers de terminal:**
- Linux/macOS (`~/.bashrc` o `~/.zshrc`):
  ```bash
  source "/ruta/al/repo/scripts/agy-profiles.sh"
  ```
- Windows PowerShell (`$PROFILE`):
  ```powershell
  . "C:\ruta\al\repo\scripts\agy-profiles.ps1"
  ```

Ejemplos de uso diario tras cargar los helpers:
```bash
agy-doctor                  # Verifica sync, MCPs apagados, validate, lockfile y caché OSV
agy-stats 30                # Telemetría offline (0 tokens) de tus últimas 30 sesiones
agy-devmode on              # Activa .agy-dev-mode en el repo actual (oculto en .git/info/exclude)
agy-mcp c7 on && agy-mcp c7 off  # Enciende/apaga MCPs bajo demanda en 1 segundo
agy-study due               # Muestra tus fichas Leitner pendientes hoy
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
