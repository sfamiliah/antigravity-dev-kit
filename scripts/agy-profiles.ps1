# Perfiles de enrutado de modelos para Antigravity CLI (agy) — Windows PowerShell.
# Cargar en $PROFILE:
#   . "C:\ruta\al\repo\scripts\agy-profiles.ps1"

function agy-fast   { agy --model gemini-4-hydrogen-low @args }
function agy-mech   { agy --model gemini-4-hydrogen-medium @args }
function agy-dev    { agy --model gemini-4-neon-medium @args }
function agy-deep   { agy --model gemini-4-neon-high @args }
function agy-arch   { agy --model gemini-4-carbon-high @args }
function agy-orch   { agy --model gemini-pro-orchestrator-neon @args }
function agy-claude { agy --model claude-sonnet-5-5-medium @args }
function agy-opus   { agy --model claude-opus-5-5-high @args }
