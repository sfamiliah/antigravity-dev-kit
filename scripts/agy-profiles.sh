#!/usr/bin/env bash
# Perfiles de enrutado de modelos para Antigravity CLI (agy) — Linux / macOS.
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
