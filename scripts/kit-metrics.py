#!/usr/bin/env python3
"""Offline, 0-token telemetry analyzer for Antigravity Dev Kit (stdlib only).

Reads local `~/.gemini/antigravity/brain/*/.system_generated/logs/transcript.jsonl`
files and outputs aggregate metrics only (never prints prompts, code, or paths).
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import statistics
import sys
from collections import Counter, deque

EDIT_TOOLS = {
    "edit_file",
    "write_file",
    "replace_file_content",
    "multi_replace_file_content",
    "write_to_file",
}

SKILL_PATH_RE = re.compile(r"[/\\]skills[/\\]([^/\\]+)[/\\]SKILL\.md$", re.IGNORECASE)

TEST_CMD_RE = re.compile(
    r"(?:^|[\s;&|()/'\"\\])(?:"
    r"pytest|py\.test|unittest|test-kit\.py|prelaunch_check\.py|"
    r"(?:npm|pnpm|yarn|bun)\s+(?:run\s+)?test\b|"
    r"npx\s+(?:vitest|jest|playwright)\b|vitest\b|jest\b|playwright\s+test\b|"
    r"(?:mvn|mvnw)\s+(?:.*\s)?(?:test|verify)\b|(?:gradle|gradlew)\s+(?:.*\s)?test\b|"
    r"cargo\s+test\b|go\s+test\b|ctest\b|make\s+test\b"
    r")",
    re.IGNORECASE,
)


def unquote_arg(val: object) -> str:
    """Decode Antigravity transcript tool args, which may be JSON-quoted strings."""
    s = str(val or "").strip()
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        try:
            decoded = json.loads(s)
            if isinstance(decoded, str):
                return decoded
        except json.JSONDecodeError:
            return s[1:-1]
    return s

CORRECTION_RE = re.compile(
    r"^\s*(?:no[\s,!.]|espera\b|para\b|cancela\b|deshaz\b|revierte\b|mal\b|eso\s+no\b|"
    r"te\s+equivocaste\b|stop\b|wait\b|undo\b|wrong\b|revert\b|rollback\b|/rewind\b)",
    re.IGNORECASE,
)

SAFETY_DENY_MARKER = "tool call denied by pre-tool hook"
SAFETY_CANARY_MARKER = "Canario de seguridad activado"
POST_EDIT_MARKER = "Archivo guardado, pero post-edit-check detectó problemas:"
DEV_FLOW_MARKER = "dev-flow-gate (.agy-dev-mode activo):"


def default_brain_dir() -> pathlib.Path:
    return pathlib.Path.home() / ".gemini" / "antigravity" / "brain"


def default_plugins_dir() -> pathlib.Path:
    return pathlib.Path.home() / ".gemini" / "config" / "plugins"


def discover_installed_skills(plugins_dir: pathlib.Path) -> list[str]:
    if not plugins_dir.is_dir():
        return []
    skills: set[str] = set()
    for p in plugins_dir.glob("*/skills/*/SKILL.md"):
        skills.add(p.parent.name)
    return sorted(skills)


def discover_transcripts(brain_dir: pathlib.Path, limit: int) -> list[pathlib.Path]:
    if not brain_dir.is_dir():
        return []
    files = sorted(
        brain_dir.glob("*/.system_generated/logs/transcript.jsonl"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    return files[:limit] if limit > 0 else files


def analyze_transcripts(files: list[pathlib.Path], installed_skills: list[str]) -> dict:
    models: Counter[str] = Counter()
    tools: Counter[str] = Counter()
    skills_used: Counter[str] = Counter()
    subagents: Counter[str] = Counter()
    hooks: Counter[str] = Counter()

    user_turns = 0
    planner_turns = 0
    checkpoints = 0
    canceled_steps = 0
    correction_hints = 0
    tool_total = 0
    tool_errors = 0

    input_tokens = 0
    cache_read_tokens = 0
    output_tokens = 0

    turns_to_green: list[int] = []
    first_pass_green = 0
    test_cycles = 0
    test_runs_pass = 0
    test_runs_fail = 0

    for path in files:
        pending_calls: deque[dict] = deque()
        cycle_active = False
        cycle_planner_turns = 0
        cycle_had_test = False
        session_skills: set[str] = set()

        try:
            lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
        except OSError:
            continue

        for line in lines:
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(obj, dict):
                continue

            ev_type = str(obj.get("type") or "")
            status = str(obj.get("status") or "")
            content = str(obj.get("content") or "")
            error_txt = str(obj.get("error") or "")

            if status == "CANCELED":
                canceled_steps += 1

            if ev_type == "CHECKPOINT":
                checkpoints += 1
                continue

            if ev_type == "USER_INPUT":
                pending_calls.clear()
                user_turns += 1
                stripped = content.strip()
                if stripped and len(stripped) <= 160 and CORRECTION_RE.search(stripped):
                    correction_hints += 1
                continue

            if ev_type == "SYSTEM_MESSAGE":
                if DEV_FLOW_MARKER in content:
                    hooks["dev_flow_gate"] += 1
                continue

            if ev_type == "PLANNER_RESPONSE":
                pending_calls.clear()
                planner_turns += 1
                if cycle_active:
                    cycle_planner_turns += 1

                model = str(obj.get("model") or "")
                if model:
                    models[model] += 1

                input_tokens += int(obj.get("input_tokens") or 0)
                cache_read_tokens += int(obj.get("cache_read_tokens") or 0)
                output_tokens += int(obj.get("output_tokens") or 0)

                for tc in obj.get("tool_calls") or []:
                    if not isinstance(tc, dict):
                        continue
                    tname = str(tc.get("name") or "")
                    targs = tc.get("args") if isinstance(tc.get("args"), dict) else {}
                    if not tname:
                        continue
                    tools[tname] += 1
                    tool_total += 1
                    pending_calls.append({"name": tname, "args": targs})

                    if tname in EDIT_TOOLS and not cycle_active:
                        cycle_active = True
                        cycle_planner_turns = 1
                        cycle_had_test = False

                    if tname == "read_file":
                        fpath = unquote_arg(targs.get("Path") or targs.get("path"))
                        m = SKILL_PATH_RE.search(fpath)
                        if m:
                            sk = m.group(1)
                            skills_used[sk] += 1
                            session_skills.add(sk)

                    if tname == "invoke_subagent":
                        st = unquote_arg(targs.get("TypeName")) or "unknown"
                        sm = unquote_arg(targs.get("Model")) or "inherit"
                        subagents[f"{st} ({sm})"] += 1
                continue

            if ev_type == "GENERIC":
                call = pending_calls.popleft() if pending_calls else None
                cname = call["name"] if call else ""
                cargs = call["args"] if call else {}
                exit_code = obj.get("exit_code")
                has_err = status == "ERROR" or bool(error_txt) or (isinstance(exit_code, int) and exit_code != 0)
                if has_err:
                    tool_errors += 1

                combined = f"{error_txt}\n{content}" if error_txt else content
                if cname != "read_file":
                    if SAFETY_DENY_MARKER in combined:
                        if SAFETY_CANARY_MARKER in combined:
                            hooks["safety_gate_canary"] += 1
                        else:
                            hooks["safety_gate_block"] += 1
                    if cname in EDIT_TOOLS and POST_EDIT_MARKER in combined:
                        hooks["post_edit_check"] += 1
                    if DEV_FLOW_MARKER in combined:
                        hooks["dev_flow_gate"] += 1

                if cname == "run_command":
                    cmdline = unquote_arg(cargs.get("CommandLine") or cargs.get("command"))
                    if cmdline and TEST_CMD_RE.search(cmdline) and isinstance(exit_code, int):
                        if exit_code == 0:
                            test_runs_pass += 1
                            if cycle_active:
                                turns_to_green.append(cycle_planner_turns)
                                test_cycles += 1
                                if not cycle_had_test:
                                    first_pass_green += 1
                                cycle_active = False
                                cycle_planner_turns = 0
                                cycle_had_test = False
                        else:
                            test_runs_fail += 1
                            if cycle_active:
                                cycle_had_test = True

    installed_set = set(installed_skills)
    used_installed = {k: v for k, v in skills_used.most_common() if k in installed_set}
    used_other = {k: v for k, v in skills_used.most_common() if k not in installed_set}
    unused_skills = sorted(installed_set - set(used_installed.keys()))
    total_prompt_tokens = input_tokens + cache_read_tokens
    cache_hit_pct = round((cache_read_tokens / total_prompt_tokens) * 100.0, 1) if total_prompt_tokens > 0 else 0.0
    tool_err_pct = round((tool_errors / tool_total) * 100.0, 1) if tool_total > 0 else 0.0
    first_pass_pct = round((first_pass_green / test_cycles) * 100.0, 1) if test_cycles > 0 else None
    median_ttg = round(statistics.median(turns_to_green), 1) if turns_to_green else None

    return {
        "sessions_analyzed": len(files),
        "turns": {
            "user": user_turns,
            "planner": planner_turns,
            "avg_planner_per_session": round(planner_turns / len(files), 1) if files else 0.0,
        },
        "context": {
            "checkpoints": checkpoints,
            "input_tokens": input_tokens,
            "cache_read_tokens": cache_read_tokens,
            "output_tokens": output_tokens,
            "cache_hit_pct": cache_hit_pct,
        },
        "models": dict(models.most_common()),
        "subagents": dict(subagents.most_common()),
        "tools": {
            "total": tool_total,
            "errors": tool_errors,
            "error_rate_pct": tool_err_pct,
            "top": dict(tools.most_common(8)),
        },
        "hooks": {
            "safety_gate_block": hooks["safety_gate_block"],
            "safety_gate_canary": hooks["safety_gate_canary"],
            "post_edit_check": hooks["post_edit_check"],
            "dev_flow_gate": hooks["dev_flow_gate"],
        },
        "friction": {
            "canceled_steps": canceled_steps,
            "correction_hints": correction_hints,
        },
        "verification": {
            "test_runs_pass": test_runs_pass,
            "test_runs_fail": test_runs_fail,
            "edit_to_green_cycles": test_cycles,
            "first_pass_green_pct": first_pass_pct,
            "median_turns_to_green": median_ttg,
        },
        "skills": {
            "installed_count": len(installed_skills),
            "used_installed": used_installed,
            "used_other": used_other,
            "used": dict(skills_used.most_common()),
            "unused_installed": unused_skills,
        },
    }


def fmt_int(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def print_report(m: dict) -> None:
    s = m["sessions_analyzed"]
    print(f"=== Antigravity Dev Kit — Telemetría Offline ({s} sesiones) ===")
    if s == 0:
        print("No se encontraron archivos transcript.jsonl en el directorio indicado.")
        return

    t = m["turns"]
    c = m["context"]
    f = m["friction"]
    v = m["verification"]
    tl = m["tools"]
    hk = m["hooks"]
    sk = m["skills"]

    print(
        f"Turnos:       {t['user']} usuario · {t['planner']} planner "
        f"(media {t['avg_planner_per_session']}/sesión)"
    )
    print(
        f"Contexto:     {c['checkpoints']} compactaciones (CHECKPOINT) · "
        f"cache hit {c['cache_hit_pct']}% "
        f"(in {fmt_int(c['input_tokens'])} / cache {fmt_int(c['cache_read_tokens'])} / out {fmt_int(c['output_tokens'])})"
    )
    print(
        f"Herramientas: {tl['total']} llamadas · {tl['errors']} fallos/exit!=0 ({tl['error_rate_pct']}%)"
    )
    print(
        f"Hooks:        safety-gate {hk['safety_gate_block']} bloqueos "
        f"(+{hk['safety_gate_canary']} canarios) · post-edit-check {hk['post_edit_check']} · "
        f"dev-flow-gate {hk['dev_flow_gate']}"
    )
    print(
        f"Fricción:     {f['canceled_steps']} cancelaciones (Esc/CANCELED) · "
        f"{f['correction_hints']} mensajes correctivos (heurística)"
    )
    ttg = f"{v['median_turns_to_green']} turnos" if v["median_turns_to_green"] is not None else "N/D"
    fpg = f"{v['first_pass_green_pct']}%" if v["first_pass_green_pct"] is not None else "N/D"
    print(
        f"Verificación: {v['test_runs_pass']} tests OK / {v['test_runs_fail']} FAIL · "
        f"verde a la 1ª: {fpg} ({v['edit_to_green_cycles']} ciclos) · mediana turns-to-green: {ttg}"
    )

    print("\nModelos (llamadas planner):")
    if m["models"]:
        for name, cnt in m["models"].items():
            pct = round((cnt / max(t["planner"], 1)) * 100.0, 1)
            print(f"  - {name:<28s} {cnt:4d} ({pct:5.1f}%)")
    else:
        print("  (sin datos)")

    print("\nSubagentes (invoke_subagent):")
    if m["subagents"]:
        for name, cnt in m["subagents"].items():
            print(f"  - {name:<28s} {cnt:4d}")
    else:
        print("  - 0 delegaciones en esta ventana")

    used_inst = sk["used_installed"]
    used_other = sk["used_other"]
    print(f"\nSkills de plugins ({len(used_inst)} activadas / {sk['installed_count']} instaladas):")
    if used_inst:
        for name, cnt in list(used_inst.items())[:12]:
            print(f"  - {name:<28s} {cnt:4d}")
    else:
        print("  - Ninguna skill de plugin leída en esta ventana")

    if used_other:
        other_str = ", ".join(f"{k}({v})" for k, v in list(used_other.items())[:8])
        print(f"  Otras (built-in/repo): {other_str}")

    if sk["unused_installed"]:
        preview = ", ".join(sk["unused_installed"][:10])
        more = f" (+{len(sk['unused_installed']) - 10} más)" if len(sk["unused_installed"]) > 10 else ""
        print(f"  Sin uso en esta ventana ({len(sk['unused_installed'])}): {preview}{more}")
        if s >= 15:
            print("  Sugerencia: revisa candidatas a opt-in con `install.py --skip-skills ...`")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Analizador offline (0 tokens) de métricas sobre transcript.jsonl locales."
    )
    parser.add_argument(
        "limit",
        nargs="?",
        type=int,
        default=30,
        help="Número máximo de sesiones más recientes a analizar (default: 30; 0 = todas).",
    )
    parser.add_argument("--brain-dir", type=pathlib.Path, default=default_brain_dir())
    parser.add_argument("--plugins-dir", type=pathlib.Path, default=default_plugins_dir())
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emitir métricas en JSON.")
    args = parser.parse_args()

    files = discover_transcripts(args.brain_dir, args.limit)
    installed = discover_installed_skills(args.plugins_dir)
    metrics = analyze_transcripts(files, installed)

    if args.as_json:
        print(json.dumps(metrics, ensure_ascii=False, indent=2))
    else:
        print_report(metrics)
    return 0


if __name__ == "__main__":
    sys.exit(main())
