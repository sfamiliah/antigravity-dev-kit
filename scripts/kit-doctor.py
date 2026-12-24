#!/usr/bin/env python3
"""Health check (doctor) for Antigravity Dev Kit (stdlib only, read-only)."""

from __future__ import annotations

import argparse
import filecmp
import json
import os
import pathlib
import re
import shutil
import stat
import subprocess
import sys
import time

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
PLUGINS_SRC = REPO_ROOT / "plugins"
LOCK_FILE = REPO_ROOT / "dependencies.lock.json"
MANAGED_PLUGINS = ("core-guardrails", "core-dev-skills", "c7-docs", "cbm-graph")
ON_DEMAND_MCPS = ("c7-docs", "cbm-graph")
OSV_ECOSYSTEMS = ("Maven", "npm", "PyPI")
OSV_MAX_AGE_DAYS = 14
IGNORE_NAMES = {"__pycache__", ".ruff_cache", ".DS_Store"}


def run_cmd(cmd: list[str], timeout: float = 10.0) -> tuple[int, str]:
    try:
        r = subprocess.run(cmd, check=False, capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout + r.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 1, str(exc)


def default_plugins_dir() -> pathlib.Path:
    return pathlib.Path.home() / ".gemini" / "config" / "plugins"


def default_cache_dir() -> pathlib.Path:
    raw = os.environ.get("AGY_OSV_CACHE") or os.environ.get("XDG_CACHE_HOME")
    return pathlib.Path(raw) if raw else pathlib.Path.home() / ".cache"


def load_lock() -> dict:
    if not LOCK_FILE.is_file():
        return {}
    try:
        return json.loads(LOCK_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def check_plugins_sync(target_dir: pathlib.Path, lock: dict) -> tuple[str, str]:
    if not target_dir.is_dir():
        return "FAIL", f"Directorio destino no existe: {target_dir}"

    tp_items = lock.get("thirdPartyCoreDevItems", [])
    tp_skills = {it["targetName"] for it in tp_items if str(it.get("kind", "")).startswith("skill")}
    tp_agents = {it["targetName"] for it in tp_items if str(it.get("kind", "")).startswith("agent")}

    diffs: list[str] = []
    for name in MANAGED_PLUGINS:
        src = PLUGINS_SRC / name
        dst = target_dir / name
        if not dst.is_dir():
            diffs.append(f"{name}: no instalado")
            continue
        for src_file in sorted(src.rglob("*")):
            if any(part in IGNORE_NAMES for part in src_file.parts) or src_file.suffix == ".pyc":
                continue
            rel = src_file.relative_to(src)
            dst_file = dst / rel
            if src_file.is_dir():
                if not dst_file.is_dir():
                    diffs.append(f"{name}/{rel}: falta carpeta")
                continue
            if not dst_file.is_file():
                diffs.append(f"{name}/{rel}: falta archivo")
            elif not filecmp.cmp(src_file, dst_file, shallow=False):
                diffs.append(f"{name}/{rel}: difiere del repo")

        # Check unexpected extra files (ignoring declared 3p items in core-dev-skills)
        for dst_file in sorted(dst.rglob("*")):
            if any(part in IGNORE_NAMES for part in dst_file.parts) or dst_file.suffix == ".pyc":
                continue
            rel = dst_file.relative_to(dst)
            if name == "core-dev-skills":
                parts = rel.parts
                if len(parts) >= 2 and parts[0] == "skills" and parts[1] in tp_skills:
                    continue
                if len(parts) >= 2 and parts[0] == "agents" and parts[1] in tp_agents:
                    continue
            if not (src / rel).exists():
                diffs.append(f"{name}/{rel}: extra no declarado")

    if diffs:
        preview = "; ".join(diffs[:4])
        extra = f" (+{len(diffs) - 4} más)" if len(diffs) > 4 else ""
        return "FAIL", f"Deriva en plugins propios: {preview}{extra}"
    return "OK", f"4/4 plugins propios sincronizados con el repo ({target_dir})"


def check_mcp_idle(target_dir: pathlib.Path) -> tuple[str, str]:
    enabled_mcps: list[str] = []
    cfg_path = target_dir.parent / "config.json"

    if cfg_path.is_file():
        try:
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            plugins_cfg = cfg.get("plugins") if isinstance(cfg, dict) else None
            if isinstance(plugins_cfg, dict):
                for name in ON_DEMAND_MCPS:
                    entry = plugins_cfg.get(name)
                    if isinstance(entry, dict) and entry.get("enabled") is True:
                        enabled_mcps.append(name)
        except (OSError, json.JSONDecodeError):
            pass
    elif target_dir.resolve() == default_plugins_dir().resolve() and shutil.which("agy"):
        rc, out = run_cmd(["agy", "plugin", "list", "--json"], timeout=5.0)
        if rc == 0:
            try:
                for item in json.loads(out):
                    if item.get("name") in ON_DEMAND_MCPS and item.get("enabled") is True:
                        enabled_mcps.append(str(item["name"]))
            except json.JSONDecodeError:
                pass

    if enabled_mcps:
        return "WARN", f"MCP activo en reposo ({', '.join(enabled_mcps)}). Apaga con: agy-mcp <c7|cbm> off"
    return "OK", "MCPs bajo demanda desactivados (0 tokens MCP en reposo)"


def check_manifest_and_perms(target_dir: pathlib.Path) -> tuple[str, str]:
    manifest = target_dir.parent / ".antigravity-dev-kit-manifest.json"
    cfg_path = target_dir.parent / "config.json"
    warnings: list[str] = []

    if not manifest.is_file():
        warnings.append("falta .antigravity-dev-kit-manifest.json (reinstalación con install.py lo regenera)")
    if os.name == "posix" and cfg_path.is_file():
        mode = stat.S_IMODE(cfg_path.stat().st_mode)
        if mode & 0o077:
            warnings.append(f"config.json tiene permisos {oct(mode)} (recomendado 0600)")

    if warnings:
        return "WARN", "; ".join(warnings)
    return "OK", "Manifiesto de reversión presente y permisos de config.json correctos"


def check_agy_validate(target_dir: pathlib.Path) -> tuple[str, str]:
    if not shutil.which("agy"):
        return "WARN", "`agy` no encontrado en PATH; validación de plugins omitida"

    failures: list[str] = []
    checked = 0
    for name in (*MANAGED_PLUGINS, "superpowers"):
        p_dir = target_dir / name
        if not p_dir.is_dir():
            continue
        checked += 1
        strict = name != "cbm-graph" or bool(shutil.which("codebase-memory-mcp"))
        cmd = ["agy", "plugin", "validate"] + (["--strict"] if strict else []) + [str(p_dir)]
        rc, out = run_cmd(cmd, timeout=8.0)
        if rc != 0:
            first_line = out.splitlines()[0] if out else f"exit {rc}"
            failures.append(f"{name}: {first_line}")

    if checked == 0:
        return "FAIL", "No se encontraron plugins para validar"
    if failures:
        return "FAIL", "; ".join(failures)
    return "OK", f"{checked}/{checked} plugins pasan `agy plugin validate`"


def extract_version(text: str) -> str | None:
    m = re.search(r"\b(\d+\.\d+\.\d+)\b", text)
    return m.group(1) if m else None


def check_toolchain(lock: dict) -> tuple[str, str]:
    tools = lock.get("externalTools", [])
    if not tools:
        return "WARN", "dependencies.lock.json sin externalTools"

    version_cmds = {
        "codebase-memory-mcp": ["codebase-memory-mcp", "--version"],
        "osv-scanner": ["osv-scanner", "--version"],
        "gitleaks": ["gitleaks", "version"],
        "ruff": ["ruff", "--version"],
    }
    mismatches: list[str] = []
    missing: list[str] = []
    matched = 0

    for item in tools:
        tid = str(item.get("id", ""))
        if tid == "repomix-docker":
            expected_image = str(item.get("image", ""))
            repomix_bin = shutil.which("repomix")
            if not repomix_bin:
                missing.append("repomix")
                continue
            try:
                content = pathlib.Path(repomix_bin).read_text(encoding="utf-8", errors="ignore")
                if expected_image in content and "--network=none" in content:
                    matched += 1
                else:
                    mismatches.append("repomix (digest o --network=none no coincide)")
            except OSError:
                mismatches.append("repomix (ilegible)")
            continue

        if tid not in version_cmds:
            continue
        expected = str(item.get("version", "")).lstrip("v")
        if not shutil.which(version_cmds[tid][0]):
            missing.append(tid)
            continue
        rc, out = run_cmd(version_cmds[tid], timeout=5.0)
        got = extract_version(out) if rc == 0 else None
        if got == expected:
            matched += 1
        else:
            mismatches.append(f"{tid}: {got or 'desconocida'} != {expected}")

    notes: list[str] = []
    if mismatches:
        notes.append("desalineadas: " + ", ".join(mismatches))
    if missing:
        notes.append("opcionales no instaladas: " + ", ".join(missing))
    if notes:
        return "WARN", f"{matched}/{len(tools)} exactas; " + "; ".join(notes)
    return "OK", f"{matched}/{len(tools)} herramientas externas exactas con dependencies.lock.json"


def check_osv_cache(cache_dir: pathlib.Path) -> tuple[str, str]:
    base = cache_dir / "osv-scalibr"
    if not base.is_dir():
        return "WARN", f"Sin caché OSV offline en {base} (ejecuta scripts/update-osv-db.sh)"

    now = time.time()
    present: list[str] = []
    missing: list[str] = []
    stale: list[str] = []

    for eco in OSV_ECOSYSTEMS:
        z = base / eco / "all.zip"
        if not z.is_file():
            missing.append(eco)
            continue
        age_days = int((now - z.stat().st_mtime) // 86400)
        present.append(f"{eco}({age_days}d)")
        if age_days > OSV_MAX_AGE_DAYS:
            stale.append(f"{eco}:{age_days}d")

    if stale or missing:
        parts: list[str] = []
        if present:
            parts.append("presentes: " + ", ".join(present))
        if missing:
            parts.append("faltan: " + ", ".join(missing))
        if stale:
            parts.append(f">{OSV_MAX_AGE_DAYS}d: " + ", ".join(stale))
        return "WARN", "; ".join(parts) + " — refresca con scripts/update-osv-db.sh"
    return "OK", f"Caché OSV offline fresca en {base}: " + ", ".join(present)


def check_kit_tests() -> tuple[str, str]:
    test_script = REPO_ROOT / "scripts" / "test-kit.py"
    if not test_script.is_file():
        return "FAIL", f"No existe {test_script}"
    rc, out = run_cmd([sys.executable, str(test_script)], timeout=30.0)
    if rc != 0:
        tail = " | ".join(out.splitlines()[-3:]) if out else f"exit {rc}"
        return "FAIL", f"test-kit.py falló: {tail}"
    passed = sum(1 for line in out.splitlines() if line.startswith("[PASS]"))
    return "OK", f"test-kit.py {passed}/{passed} PASS"


def main() -> int:
    parser = argparse.ArgumentParser(description="Diagnóstico rápido de salud de Antigravity Dev Kit.")
    parser.add_argument("--target-dir", type=pathlib.Path, default=default_plugins_dir())
    parser.add_argument("--cache-dir", type=pathlib.Path, default=default_cache_dir())
    parser.add_argument("--skip-tests", action="store_true", help="Omitir ejecución de scripts/test-kit.py.")
    parser.add_argument("--strict-warnings", action="store_true", help="Devolver código 1 también ante WARN.")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emitir resultado en JSON.")
    args = parser.parse_args()

    lock = load_lock()
    results: list[dict[str, str]] = []

    checks = [
        ("plugins_sync", check_plugins_sync(args.target_dir, lock)),
        ("mcp_idle", check_mcp_idle(args.target_dir)),
        ("manifest_perms", check_manifest_and_perms(args.target_dir)),
        ("agy_validate", check_agy_validate(args.target_dir)),
        ("toolchain_lock", check_toolchain(lock)),
        ("osv_cache", check_osv_cache(args.cache_dir)),
    ]
    if not args.skip_tests:
        checks.append(("kit_tests", check_kit_tests()))

    for name, (status, detail) in checks:
        results.append({"check": name, "status": status, "detail": detail})

    ok_n = sum(1 for r in results if r["status"] == "OK")
    warn_n = sum(1 for r in results if r["status"] == "WARN")
    fail_n = sum(1 for r in results if r["status"] == "FAIL")

    if args.as_json:
        print(json.dumps({"summary": {"ok": ok_n, "warn": warn_n, "fail": fail_n}, "checks": results}, ensure_ascii=False, indent=2))
    else:
        for r in results:
            print(f"[{r['status']:4s}] {r['check']:<15s} {r['detail']}")
        print(f"\nResumen: {ok_n} OK · {warn_n} WARN · {fail_n} FAIL")

    if fail_n > 0 or (args.strict_warnings and warn_n > 0):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
