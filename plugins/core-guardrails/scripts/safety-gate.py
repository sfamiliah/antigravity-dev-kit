#!/usr/bin/env python3
"""Cross-platform PreToolUse safety gate for Antigravity 2.0 (stdlib only, protojson camelCase).

Covers in a single fast process:
- Secret/credential protection on read_file, view_file, and run_command
- Destructive shell/git/docker commands
- Arbitrary-execution MCP tools
"""

import json
import os
import re
import sys

BLOCKED_MCP = re.compile(
    r"(?:^|[_:/-])(?:ctx_(?:execute|batch)|(?:eval|execute|run)_(?:code|command|shell)|browser_evaluate)\b",
    re.IGNORECASE,
)

SAFE_ENV_BASENAMES = {
    ".env.example",
    ".env.sample",
    ".env.template",
    ".env.dist",
}

DENY_PATH_PATTERNS = [
    r"(?:^|/)\.ssh/(?:id_[^/]+(?<!\.pub)|[^/]+\.pem)$",
    r"\.(?:pem|key|p12|pfx)$",
    r"(?:^|/)\.claude_env$",
    r"(?:^|/)\.aws/credentials$",
    r"(?:^|/)\.netrc$",
    r"(?:^|/)\.gnupg/",
    r"(?:^|/)\.gemini/[^/]*oauth[^/]*$",
]

ASK_PATH_PATTERNS = [
    r"(?:^|/)\.env(?:\.[^/]+)?$",
    r"(?:^|/)\.claude\.json$",
    r"(?:^|/)secrets?\.[^/]+$",
]

GIT_PREFIX = (
    r"\bgit\s+(?:(?:"
    r"-[Cc]\s+(?:\"[^\"]*\"|'[^']*'|\S+)|"
    r"--(?:git-dir|work-tree|namespace)(?:=|\s+)(?:\"[^\"]*\"|'[^']*'|\S+)|"
    r"--(?:no-pager|paginate|bare|no-replace-objects)|-p"
    r")\s+)*"
)

DENY_CMD_PATTERNS = [
    (r"__SAFETY_GATE_CANARY__", "Canario de seguridad activado (bloqueo verificado)."),
    (
        r"\brm\s+[^\n]*(?:\s+[\"']?(?:--\s+)?/(?:\s|$|\*|[\"'])|\s+[\"']?~(?:/\*|/?(?:\s|$|[\"']))|\s+[\"']?\$HOME(?:/\*|/?(?:\s|$|[\"']))|\s+[\"']?\.\.(?:/|\s|$|[\"'])|\s+[\"']?/(?:etc|usr|bin|sbin|boot|root)(?:/[^\s\"']*)?|\s+[\"']?/(?:var|home|Users)(?:/\*|/?(?:\s|$|[\"']))|\s+[\"']?/(?:home|Users)/[^/\s\"']+(?:/\*|/?(?:\s|$|[\"'])))",
        "Borrado destructivo sobre ruta crítica bloqueado.",
    ),
    (
        r"\b(?:rd|rmdir)\s+/[sq]\s+[^\n]*(?:C:\\(?:\s|$)|%USERPROFILE%|\\Windows|\\Users\\[^\\\s]+(?:\s|$))|\bRemove-Item\b[^\n]*-Recurse[^\n]*(?:C:\\(?:\s|$)|\$env:USERPROFILE|\$HOME)",
        "Borrado destructivo en Windows bloqueado.",
    ),
    (r"\b(?:mkfs(?:\.[a-z0-9_-]+)?|wipefs|fdisk|parted|format\s+[a-z]:)\b", "Formateo o particionado de disco bloqueado."),
    (r"\bdd\s+[^\n]*\bof=/dev/", "Escritura directa en dispositivo de bloque (dd) bloqueada."),
    (r":\(\)\s*\{\s*:\s*\|\s*:\s*&\s*\}\s*;\s*:", "Fork bomb bloqueada."),
    (
        r"\bchmod\s+[^\n]*(?:(?:-[a-zA-Z]*R|--recursive)\b[^\n]*\b0?777\b|\b0?777\b[^\n]*(?:-[a-zA-Z]*R|--recursive)\b)",
        "chmod -R 777 bloqueado.",
    ),
    (
        GIT_PREFIX + r"push\b[^\n]*(?:--force\b|--force-with-lease\b|-f\b|\s[\"']?\+[a-zA-Z0-9._/-]+(?::[a-zA-Z0-9._/-]+)?[\"']?(?:\s|$))",
        "git push forzado bloqueado.",
    ),
    (GIT_PREFIX + r"reset\b[^\n]*--hard\b", "git reset --hard bloqueado."),
    (GIT_PREFIX + r"clean\b[^\n]*\s(?:-[a-zA-Z]*f|--force\b)", "git clean -f bloqueado."),
    (
        r"\b(?:curl|wget|irm|Invoke-RestMethod|Invoke-WebRequest)\b[^\n]*\|\s*(?:sudo\s+(?:-[a-zA-Z]+\s+)*)?(?:(?:ba|z|da|k)?sh|iex|Invoke-Expression)\b",
        "Ejecución remota canalizada a shell bloqueada.",
    ),
    (
        r"(?:^|[\s'\"])(?:/(?:home|Users)/[^/\s]+/|~/|\$HOME/|%USERPROFILE%\\|\$env:USERPROFILE\\|C:\\Users\\[^\\\s]+\\)\.(?:ssh|aws|gnupg|gemini[/\\][^/\s\\]*oauth)",
        "Acceso por shell a credenciales/claves bloqueado.",
    ),
    (
        r"(?:^|[\s'\"/=])(?:\.ssh/id_[^/\s'\"|;&>]+(?<!\.pub)|(?:id_ed25519|id_rsa|id_ecdsa|id_dsa)(?!\.pub)|\.claude_env|\.aws/credentials|\.netrc)(?:$|[\s'\"/|;&>])",
        "Acceso por shell a claves privadas o credenciales sensibles bloqueado.",
    ),
    (
        r"\b(?:cat|head|tail|less|more|sed|awk|grep|bat|nl|base64|xxd|od|strings)\b[^\n]*\.(?:pem|key|p12|pfx)(?:$|[\s'\"])",
        "Lectura por shell de archivo de clave/certificado privado bloqueada.",
    ),
]

ASK_CMD_PATTERNS = [
    (
        r"\brm\s+(?:-[a-zA-Z]*[rR][a-zA-Z]*f|-[a-zA-Z]*f[a-zA-Z]*[rR]|(?:-[a-zA-Z]*[rR]\b|--recursive\b)[^\n]*(?:-[a-zA-Z]*f\b|--force\b)|(?:-[a-zA-Z]*f\b|--force\b)[^\n]*(?:-[a-zA-Z]*[rR]\b|--recursive\b))",
        "Confirmación requerida para rm -rf.",
    ),
    (GIT_PREFIX + r"push\b", "Confirmación requerida antes de git push."),
    (r"\bdocker\s+(?:rm|rmi|system\s+prune|volume\s+rm)\b", "Confirmación requerida para limpieza de Docker."),
    (r"\bprintenv\b", "Confirmación requerida: printenv puede exponer secretos de entorno."),
    (r"(?:^|[;&|]\s*)env(?:\s*(?:[|;>&]|$))", "Confirmación requerida: env sin argumentos puede exponer secretos de entorno."),
]

ENV_READ_CMD_RE = re.compile(
    r"\b(?:cat|head|tail|less|more|sed|awk|grep|bat|nl|strings|base64)\b[^\n]*(?:^|[\s'\"/<])(?:\./)?\.env(?:\.[a-z0-9_.-]+)?(?:$|[\s'\"|;&>])",
    re.IGNORECASE,
)


def emit(decision: str, reason: str | None = None) -> None:
    """Emit a protojson hook decision and exit 0 (never fail-open)."""
    out = {"decision": decision}
    if reason:
        out["reason"] = reason
    sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
    sys.exit(0)


def check_file_path(raw_path: str) -> tuple[str, str] | None:
    """Inspect a file path targeted by read_file/view_file for keys or secret files."""
    if not raw_path:
        return None
    norm = raw_path.replace("\\", "/")
    base = os.path.basename(norm)
    if base.lower() in SAFE_ENV_BASENAMES:
        return None
    for pat in DENY_PATH_PATTERNS:
        if re.search(pat, norm, re.IGNORECASE):
            return ("deny", f"Bloqueado por safety-gate: lectura de clave privada o credencial sensible ({base}).")
    for pat in ASK_PATH_PATTERNS:
        if re.search(pat, norm, re.IGNORECASE):
            return ("force_ask", f"safety-gate: el archivo '{base}' puede contener secretos. Confirma si deseas leerlo.")
    return None


def main() -> None:
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        emit("force_ask", "safety-gate: payload stdin inválido; requiere revisión manual.")
    tool = payload.get("toolCall") or {}
    name = str(tool.get("name") or "")
    args = tool.get("args") or {}

    if name in {"read_file", "view_file"}:
        target = str(args.get("Path") or args.get("path") or args.get("AbsolutePath") or args.get("TargetFile") or "")
        verdict = check_file_path(target)
        if verdict:
            emit(verdict[0], verdict[1])
        emit("allow")

    if name != "run_command" and BLOCKED_MCP.search(name):
        emit("deny", f"Herramienta MCP de ejecución bloqueada ({name}): usar run_command dentro del Terminal Sandbox.")

    if name == "run_command":
        cmd = str(args.get("CommandLine") or args.get("commandLine") or "")
        for pat, msg in DENY_CMD_PATTERNS:
            if re.search(pat, cmd, re.IGNORECASE):
                emit("deny", msg)
        for pat, msg in ASK_CMD_PATTERNS:
            if re.search(pat, cmd, re.IGNORECASE):
                emit("force_ask", msg)
        cleaned = re.sub(r"\.env\.(?:example|sample|template|dist)\b", "", cmd, flags=re.IGNORECASE)
        if ENV_READ_CMD_RE.search(cleaned):
            emit("force_ask", "Confirmación requerida: el comando lee un archivo .env que puede contener secretos.")

    emit("allow")


if __name__ == "__main__":
    main()
