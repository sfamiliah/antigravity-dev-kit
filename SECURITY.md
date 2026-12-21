# Política de Seguridad

> **Aviso de no afiliación:** Este repositorio es un proyecto independiente de la comunidad y **no está afiliado ni respaldado por Google ni por Google Antigravity**.

## Principios de seguridad del kit

1. **Cero secretos y cero proxies de credenciales:** Este kit nunca almacena tokens OAuth, claves API ni cookies, y rechaza explícitamente proxies o *gateways* que intercepten o reutilicen credenciales/entitlements de Antigravity.
2. **Defensa en profundidad (*fail-closed* + *fail-open* verificado):**
   - Capa 1 (*fail-closed*): controles nativos de Antigravity (`Terminal Sandbox`, `Tool Execution Policy: Request Review`, `Non-Workspace File Access: ask`, `Internet Access Policy: ask`).
   - Capa 2 (`core-guardrails`): hook `PreToolUse` ([safety-gate.py](plugins/core-guardrails/scripts/safety-gate.py)) que bloquea comandos destructivos, fugas de credenciales/claves/`.env` (`read_file`, `view_file` y `run_command`) y herramientas MCP de ejecución arbitraria (`ctx_execute`, `eval_code`, `browser_evaluate`, etc.).
3. **Verificación del canario:** Como los hooks de usuario en Antigravity son *fail-open* (un error de sintaxis o código de salida distinto de `0` deja pasar la llamada), tras instalar o editar hooks verifica siempre el canario:
   ```bash
   echo __SAFETY_GATE_CANARY__
   ```
   En una sesión de Antigravity, el hook debe responder con `tool call denied by pre-tool hook`. Si se ejecuta sin bloqueo, tu entorno está **desprotegido**: revisa `agy plugin validate --strict` o revierte con el instalador.
4. **Cadena de suministro reproducible:**
   - Nada de `npx` ni `curl | sh` sin verificar.
   - Todas las dependencias de terceros se listan en [dependencies.lock.json](dependencies.lock.json) con commit SHA o hash SHA-256 fijado.
   - El instalador opcional (`--with-third-party`) escanea caracteres Unicode invisibles/bidi (Trojan Source) antes de copiar archivos.

## Reporte de vulnerabilidades

Si encuentras un bypass en `safety-gate.py`, una fuga de información o un fallo de seguridad en el instalador:
1. **No** publiques detalles explotables en un *issue* público.
2. Utiliza la pestaña **Security > Advisories** (Private Vulnerability Reporting) de GitHub o contacta en privado con el mantenedor.
