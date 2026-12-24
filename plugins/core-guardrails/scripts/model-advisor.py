#!/usr/bin/env python3
"""Lightweight PreInvocation model advisor for Antigravity 2.0 (stdlib only, 0 model tokens).

Runs only on invocationNum == 0. Emits a discreet user-only markdown banner via
metadata.user_markdown (systemMessage == "") only when a clear mismatch exists
between the active modelName and the user's prompt.
"""

import json
import re
import sys

HEAVY_TASK_RE = re.compile(
    r"\b(?:"
    r"arquitectur\w*|architecture|diseñ\w*\s+(?:de\s+)?sistema|system\s+design|"
    r"auditor[íi]a|audit\w*|security[\s-]review|owasp|vulnerabilid\w*|penetration|"
    r"autenticaci[óo]n|authorization|criptograf\w*|oauth|rbac|rls|"
    r"condici[óo]n\s+de\s+carrera|race\s+condition|deadlock|memory\s+leak|fuga\s+de\s+memoria|"
    r"refactor\w*\s+(?:estructural|complet\w*|masiv\w*)|migraci[óo]n|migration|"
    r"demostraci[óo]n|teorema|formal\s+proof|"
    r"dev-flow|modo\s+desarrollo"
    r")\b",
    re.IGNORECASE,
)

LIGHT_TASK_RE = re.compile(
    r"\b(?:"
    r"resum[aei]\w*|summarize|summary|tldr|"
    r"traduc\w*|translate|translation|"
    r"extrae\w*|extract\s+(?:json|csv|table|tabla)|convierte\s+a\s+(?:json|csv|tabla)|"
    r"clasifica\w*|triaje|triage|categoriz\w*|"
    r"corrige\s+(?:ortograf|estilo|typo)|fix\s+typo|mensaje\s+de\s+commit|commit\s+message"
    r")\b",
    re.IGNORECASE,
)

MEDIUM_CODE_RE = re.compile(
    r"\b(?:implement\w*|crea\w*|arregla\w*|fix|bug|error|debug\w*|test\w*|endpoint|api|sql|docker)\b",
    re.IGNORECASE,
)

PARALLEL_TASK_RE = re.compile(
    r"(?:"
    r"en\s+paralelo|in\s+parallel|fan[\s-]out|"
    r"m[úu]ltiples\s+m[óo]dulos|varios\s+servicios|frontend\s+y\s+backend|"
    r"subtareas\s+independientes|audita\s+toda\b|audita\s+todo\s+el\s+repo"
    r")",
    re.IGNORECASE,
)


def emit_empty() -> None:
    sys.stdout.write("{}\n")
    sys.exit(0)


def emit_advice(markdown: str) -> None:
    out = {
        "injectSteps": [
            {
                "systemMessage": {
                    "systemMessage": "",
                    "metadata": {"user_markdown": markdown},
                }
            }
        ]
    }
    sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
    sys.exit(0)


def advise(model_name: str, prompt: str) -> str | None:
    model = (model_name or "").strip().lower()
    text = (prompt or "").strip()

    if not model or model == "auto" or "orchestrator" in model:
        return None

    # 1. Legacy anti-pattern: never Hydrogen XHigh/Extra
    if "hydrogen" in model and ("xhigh" in model or "extra" in model):
        return (
            "💡 **Modelo:** `Hydrogen (XHigh)` es legacy y rinde peor por cuota. "
            "Cambia a **Gemini Helium (Medium/High)** o **Gemini Neon (Medium)**."
        )

    # Ignore very short follow-ups ("sí", "sigue", "hazlo", etc.)
    if len(text) < 25:
        return None

    is_heavy = bool(HEAVY_TASK_RE.search(text))
    is_light = bool(LIGHT_TASK_RE.search(text))
    is_medium_code = bool(MEDIUM_CODE_RE.search(text))

    # 2. Under-powered model on complex engineering / dev-flow
    is_light_helium = "helium" in model and not ("high" in model or "xhigh" in model or "extra" in model)
    if is_light_helium or "hydrogen" in model or "flash" in model:
        if is_heavy:
            return (
                "💡 **Modelo:** Tarea compleja detectada en modelo ligero (`"
                + model_name
                + "`). Recomendado: **Gemini Neon (High)**, **Carbon (Medium)** u **Orchestrator (Neon)**."
            )
        return None

    # 3. Over-powered model on clearly lightweight task
    is_expensive = (
        "carbon" in model
        or "opus" in model
        or ("neon" in model and ("high" in model or "xhigh" in model or "extra" in model))
    )
    if is_expensive and is_light and not is_heavy and not is_medium_code:
        return (
            "💡 **Modelo:** Tarea ligera detectada en `"
            + model_name
            + "`. Para ahorrar cuota basta con **Gemini Helium (Low/Medium)** o **Neon (Low)**."
        )

    # 4. Hint for clearly parallel / wide-scope tasks (never auto-spawns)
    if PARALLEL_TASK_RE.search(text):
        return (
            "💡 **Subagentes:** Trabajo paralelo o amplio detectado; considera "
            "`subagent-router` + `invoke_subagent` para aislar contexto (solo sugerencia)."
        )

    return None


def main() -> None:
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        emit_empty()

    # Fire only once at the start of a user turn (never between tool calls)
    if int(payload.get("invocationNum") or 0) != 0:
        emit_empty()

    model_name = str(payload.get("modelName") or "")
    prompt = str(payload.get("lastUserInput") or "")
    msg = advise(model_name, prompt)
    if msg:
        emit_advice(msg)
    emit_empty()


if __name__ == "__main__":
    main()
