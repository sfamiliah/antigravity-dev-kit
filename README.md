# Antigravity Dev Kit

**English** | [Español](README.es.md)

A minimal, secure, and portable development environment for **Google Antigravity (Desktop and CLI)**. It combines an ultralight always-on core (< 4.5 KB of engineering rules + safety and syntax hooks) with on-demand skills and MCP servers disabled by default (**0 MCP tokens at rest**).

> **Non-affiliation notice:** This is an independent community project and is **not affiliated with, endorsed by, or maintained by Google LLC or Google Antigravity**.

---

## What's included

| Plugin / Folder | Loading | Purpose |
| :--- | :--- | :--- |
| **`plugins/core-guardrails`** | Always on | Core engineering rules (`AGENTS.md`, ~4 KB), unified `PreToolUse` (`safety-gate.py`), read-only multi-stack `PostToolUse` (`post-edit-check.py`: Python/JSON/TOML/XML/Bash/JS-TS and 42-only `norminette`), 0-token `PreInvocation` model/subagent advisor (`model-advisor.py`), and opt-in multi-stack `Stop` gate (`dev-flow-gate.py`, active only with `.agy-dev-mode`). |
| **`plugins/core-dev-skills`** | On demand | First-party skills & subagents: `subagent-router` (including when to delegate vs solve directly) + 2 execution subagents (`fast-executor`, `dev-specialist`; pairs with built-in read-only `research` and optional `code-simplifier`), `dev-flow` (full development, *Goldfish* review & session *handoff*), `backend-perf` (SQL/caching/resilience backend performance), `security-review` (OWASP + offline `gitleaks`/`osv-scanner`/`ruff`), `web-launch-audit` (Spain/EU pre-launch audit + self-serve onboarding + `prelaunch_check.py`), `review-diff` (YAGNI pre-commit diff audit + `diff_integrity.py` anti-reward-hacking check), `tutor-mode` (anti-spoiler study mode + `study_srs.py` Leitner SRS), and `evolve-skill` (evidence-gated skill refinement). |
| **`plugins/c7-docs`** | Disabled (`disabled: true`) | Streamable HTTP MCP for Context7 (version-specific library docs; bring your own `CONTEXT7_API_KEY` in the UI). |
| **`plugins/cbm-graph`** | Disabled (`disabled: true`) | Local MCP for `codebase-memory-mcp` (only for monorepos >10,000 files; no invasive hooks). |
| **`scripts/`** | Manual | Idempotent installer/uninstaller (`install.py`), one-command health check (`kit-doctor.py`), 0-token offline telemetry (`kit-metrics.py`), offline self-test suite (`test-kit.py`), CLI profiles & helpers (`agy-profiles.sh` / `.ps1`: `agy-doctor`, `agy-stats`, `agy-devmode`, `agy-mcp`, `agy-study`), air-gapped Docker wrapper for `repomix`, and offline OSV DB updater. |
| **`docs/model-routing.md`** | Reference | Model selection guide and routing matrix (37 task types, in Spanish). |
| **`docs/autonomous-and-mobile.md`** | Reference | Autonomous mode (`/goal` + `dev-flow` + `.agy-dev-mode`) and mobile Remote Control setup guide (in Spanish). |

Compatible third-party skills (MIT / Apache-2.0: `superpowers`, `ui-ux-pro-max`, `impeccable`, `webapp-testing`, `code-simplifier`, `stop-slop`, `animate`, `animation-performance`) are **not vendored inside this repository**. They are pinned by exact commit SHA in [DEPENDENCIES.md](DEPENDENCIES.md) and [dependencies.lock.json](dependencies.lock.json) and can be installed automatically via `--with-third-party`.

---

## Requirements & OS support

- **Google Antigravity** (Desktop App and/or `agy` CLI). Routing profiles in [docs/model-routing.md](docs/model-routing.md) target **Google AI Pro**, though the plugins work on any plan.
- **Python 3.11+** (standard library only; zero external dependencies).
- **Git** (required only for `--with-third-party`).
- **Optional offline audit tools:** `gitleaks`, `osv-scanner`, `ruff`, and `docker` (for `repomix`).

| OS | Target plugin directory | Status |
| :--- | :--- | :--- |
| **Linux** | `~/.gemini/config/plugins/` | **Tested and supported** (primary environment). |
| **macOS** | `~/.gemini/config/plugins/` | **Supported by design** (POSIX + `python3`; not physically tested on macOS). |
| **Windows** | `%USERPROFILE%\.gemini\config\plugins\` | **Partial support:** `install.py` adapts `python3` → `python` in `hooks.json` and `scripts/agy-profiles.ps1` is provided; optional `.sh` scripts require WSL/Git Bash and Windows has not been physically tested. |

---

## Installation (3 steps)

### 1. Clone the repository
```bash
git clone https://github.com/sfamiliah/antigravity-dev-kit.git
cd antigravity-dev-kit
```

### 2. Run the installer (creates automatic backup and prompts before overwriting)
```bash
# Base installation (first-party plugins + disabled MCP manifests):
python3 scripts/install.py

# Full environment (also clones, Unicode-audits, and installs pinned third-party skills):
python3 scripts/install.py --with-third-party

# Composable install (skip optional plugins or workspace-provided third-party skills):
python3 scripts/install.py --with-third-party --skip-plugins cbm-graph --skip-skills animate
```
*(On Windows PowerShell use `python scripts/install.py`.)*

### 3. Verify plugins and the safety-gate canary
```bash
agy plugin list --json
for p in core-guardrails core-dev-skills c7-docs; do agy plugin validate --strict ~/.gemini/config/plugins/"$p"; done
agy plugin validate ~/.gemini/config/plugins/cbm-graph
python3 scripts/test-kit.py
```
*(Run `agy plugin validate --strict ~/.gemini/config/plugins/cbm-graph` once the optional `codebase-memory-mcp` binary is installed on your `PATH`.)*
Then open an Antigravity session and ask the agent to run `echo __SAFETY_GATE_CANARY__`. It must respond with `tool call denied by pre-tool hook`.

**Optional — CLI aliases and helpers:**
- Linux / macOS (`~/.bashrc` or `~/.zshrc`):
  ```bash
  source "/path/to/repo/scripts/agy-profiles.sh"
  ```
- Windows PowerShell (`$PROFILE`):
  ```powershell
  . "C:\path\to\repo\scripts\agy-profiles.ps1"
  ```

Daily usage examples once loaded:
```bash
agy-doctor                  # Verify sync, idle MCPs, validate, lockfile, and OSV cache
agy-stats 30                # 0-token offline telemetry across your last 30 sessions
agy-devmode on              # Enable .agy-dev-mode in the current repo (excluded in .git/info/exclude)
agy-mcp c7 on && agy-mcp c7 off  # Toggle on-demand MCPs in one command
agy-study due               # Show Leitner spaced-repetition cards due today
```

---

## Uninstall & rollback

The installer stores a manifest and safety backup before modifying existing plugins. To revert completely:

```bash
python3 scripts/install.py --uninstall
```

If you had pre-existing versions of those plugins before installing, `--uninstall` restores them from the automatic initial backup while leaving the rest of your `~/.gemini/config/` untouched.

---

## Known limitations

- **Fail-open hooks:** In Antigravity, user/workspace hooks fail open on non-zero exit codes or malformed JSON. Keep native fail-closed controls enabled (`Terminal Sandbox`, `Request Review`, `Non-Workspace File Access: ask`) and verify the canary after changes.
- **Disabled MCPs by default:** To enable `c7-docs`, add your own free API key from `context7.com/dashboard` in Antigravity UI (`Customizations > Plugins > c7-docs`). For `cbm-graph`, install the `codebase-memory-mcp` binary on your `PATH` first (see [DEPENDENCIES.md](DEPENDENCIES.md)).
- **`web-launch-audit`:** Legal Gate 3 covers **Spain / EU** regulations (LSSI-CE, GDPR, AEPD cookie guidelines); adapt it for other jurisdictions.
- **Language:** Base rules (`AGENTS.md`), `docs/model-routing.md`, and some docs are written in Spanish.
