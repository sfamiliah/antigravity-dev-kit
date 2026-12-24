#!/usr/bin/env bash
# Perfiles de enrutado de modelos y helpers para Antigravity CLI (agy) — Linux / macOS.
# IDs verificados con `agy models` en Google AI Pro (2026-12-21).
# Cargar en ~/.bashrc o ~/.zshrc:
#   source "/ruta/al/repo/scripts/agy-profiles.sh"

alias agy-fast='agy --model gemini-helium-low'
alias agy-mech='agy --model gemini-helium-medium'
alias agy-dev='agy --model gemini-4-neon-medium'
alias agy-deep='agy --model gemini-4-neon-high'
alias agy-arch='agy --model gemini-4-carbon-high'
alias agy-orch='agy --model gemini-pro-orchestrator-neon'
alias agy-claude='agy --model claude-sonnet-5-5-medium'
alias agy-opus='agy --model claude-opus-5-5-high'

if [ -n "${BASH_VERSION:-}" ]; then
  _AGY_PROFILES_SRC="${BASH_SOURCE[0]}"
elif [ -n "${ZSH_VERSION:-}" ]; then
  # shellcheck disable=SC2296
  _AGY_PROFILES_SRC="${(%):-%x}"
else
  _AGY_PROFILES_SRC="$HOME/antigravity-dev-kit/scripts/agy-profiles.sh"
fi
_AGY_KIT_DIR="$(cd "$(dirname "$_AGY_PROFILES_SRC")/.." 2>/dev/null && pwd)"
unset _AGY_PROFILES_SRC

# Diagnóstico rápido del entorno Antigravity Dev Kit
agy-doctor() {
  python3 "$_AGY_KIT_DIR/scripts/kit-doctor.py" "$@"
}

# Telemetría offline (0 tokens) sobre las últimas N sesiones locales (default: 30)
agy-stats() {
  python3 "$_AGY_KIT_DIR/scripts/kit-metrics.py" "$@"
}

# Repaso espaciado ultraligero (Leitner 1d/3d/7d/21d): add | due | grade | stats
agy-study() {
  python3 "$_AGY_KIT_DIR/plugins/core-dev-skills/skills/tutor-mode/scripts/study_srs.py" "$@"
}

# Activa/desactiva `.agy-dev-mode` en la raíz del repo git actual sin ensuciar `git status`
agy-devmode() {
  local action="${1:-status}"
  local root exclude_file
  root="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
  case "$action" in
    on)
      : > "$root/.agy-dev-mode"
      if git -C "$root" rev-parse --git-dir >/dev/null 2>&1; then
        exclude_file="$(git -C "$root" rev-parse --git-path info/exclude)"
        mkdir -p "$(dirname "$exclude_file")"
        grep -qxF '.agy-dev-mode' "$exclude_file" 2>/dev/null || printf '.agy-dev-mode\n' >> "$exclude_file"
      fi
      echo "dev-flow-gate ACTIVO en $root/.agy-dev-mode"
      ;;
    off)
      rm -f "$root/.agy-dev-mode"
      echo "dev-flow-gate DESACTIVADO en $root"
      ;;
    status)
      if [ -f "$root/.agy-dev-mode" ]; then
        echo "dev-flow-gate: ACTIVO ($root/.agy-dev-mode)"
      else
        echo "dev-flow-gate: inactivo ($root)"
      fi
      ;;
    *)
      echo "Uso: agy-devmode [on|off|status]" >&2
      return 2
      ;;
  esac
}

# Enciende/apaga MCPs bajo demanda (`c7` -> c7-docs, `cbm` -> cbm-graph)
agy-mcp() {
  local target="${1:-status}"
  local action="${2:-status}"
  local plugin=""

  if [ "$target" = "status" ]; then
    agy plugin list | grep -E '^- (c7-docs|cbm-graph) ' || true
    return 0
  fi

  case "$target" in
    c7|c7-docs) plugin="c7-docs" ;;
    cbm|cbm-graph) plugin="cbm-graph" ;;
    *)
      echo "Uso: agy-mcp [c7|cbm] [on|off|status] | agy-mcp status" >&2
      return 2
      ;;
  esac

  case "$action" in
    on) agy plugin enable "$plugin" && echo "MCP $plugin: ENABLED (recuerda apagarlo al terminar)" ;;
    off) agy plugin disable "$plugin" && echo "MCP $plugin: disabled" ;;
    status) agy plugin list | grep -E "^- ${plugin} " || true ;;
    *)
      echo "Uso: agy-mcp [c7|cbm] [on|off|status]" >&2
      return 2
      ;;
  esac
}
