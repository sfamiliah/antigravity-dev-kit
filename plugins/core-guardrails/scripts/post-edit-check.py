#!/usr/bin/env python3
"""Cross-platform PostToolUse ultralight read-only syntax/lint check (<3s, never mutates)."""

import ast
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tomllib
import xml.etree.ElementTree as ET

MAX_CHARS = 1500


def emit(msg: str | None = None) -> None:
    """Emit optional overwriteResult and exit 0."""
    out = {"overwriteResult": msg[:MAX_CHARS]} if msg else {}
    sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
    sys.exit(0)


def run_cmd(cmd: list[str], cwd: str | None = None, timeout: float = 2.5) -> tuple[int, str]:
    """Run a read-only check command safely with bounded timeout."""
    try:
        r = subprocess.run(cmd, cwd=cwd, check=False, capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout + r.stderr).strip()
    except (OSError, subprocess.TimeoutExpired):
        return 0, ""


def find_local_bin(file_path: pathlib.Path, stop_dir: pathlib.Path, name: str) -> pathlib.Path | None:
    """Locate a project-local node_modules/.bin binary walking up to stop_dir."""
    names = [f"{name}.cmd", name] if os.name == "nt" else [name]
    cur = file_path.parent
    for _ in range(12):
        for n in names:
            cand = cur / "node_modules" / ".bin" / n
            if cand.is_file():
                return cand
        if cur == stop_dir or cur == cur.parent:
            break
        cur = cur.parent
    return None


def is_42_project(file_path: pathlib.Path, stop_dir: pathlib.Path) -> bool:
    """Return True when file_path belongs to a 42 project (avoids false positives elsewhere)."""
    for part in file_path.parts:
        low = part.lower()
        if low == "42" or low.startswith(("42-", "42_")):
            return True
    cur = file_path.parent
    for _ in range(10):
        if (cur / ".norminette").exists() or (cur / ".42").exists():
            return True
        if cur == stop_dir or cur == cur.parent:
            break
        cur = cur.parent
    return False


def check_file(p: pathlib.Path, cwd: pathlib.Path) -> str | None:
    """Validate syntax/lint of an edited file without modifying it."""
    ext = p.suffix.lower()
    if ext == ".json":
        try:
            json.loads(p.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            return f"JSON inválido en {p.name}: {exc}"
        return None
    if ext == ".toml":
        try:
            tomllib.loads(p.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError) as exc:
            return f"TOML inválido en {p.name}: {exc}"
        return None
    if ext == ".xml":
        try:
            ET.fromstring(p.read_text(encoding="utf-8"))
        except (OSError, ET.ParseError) as exc:
            return f"XML inválido en {p.name}: {exc}"
        return None
    if ext in {".c", ".h"}:
        if is_42_project(p, cwd) and shutil.which("norminette"):
            rc, out = run_cmd(["norminette", str(p)], timeout=2.5)
            if rc != 0 and out:
                return f"Norminette detectó incidencias en {p.name}:\n{out}"
        return None
    if ext == ".py":
        try:
            ast.parse(p.read_text(encoding="utf-8"), filename=str(p))
        except (OSError, SyntaxError, ValueError) as exc:
            return f"Error de sintaxis Python en {p.name}:\n{exc}"
        if shutil.which("ruff"):
            rc, out = run_cmd(["ruff", "check", "--no-fix", "--quiet", str(p)])
            if rc != 0 and out:
                return f"Ruff detectó incidencias en {p.name}:\n{out}"
        return None
    if ext in {".sh", ".bash"} and shutil.which("bash"):
        rc, out = run_cmd(["bash", "-n", str(p)])
        if rc != 0:
            return f"Error de sintaxis Shell en {p.name}:\n{out}"
        return None
    if ext in {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}:
        biome = find_local_bin(p, cwd, "biome")
        if biome:
            rc, out = run_cmd([str(biome), "check", "--no-errors-on-unmatched", str(p)], cwd=str(cwd), timeout=3.0)
            if rc != 0 and out:
                return f"Biome detectó incidencias en {p.name}:\n{out}"
            return None
        eslint = find_local_bin(p, cwd, "eslint")
        if eslint:
            rc, out = run_cmd([str(eslint), "--no-warn-ignored", str(p)], cwd=str(cwd), timeout=3.0)
            if rc != 0 and out:
                return f"ESLint detectó incidencias en {p.name}:\n{out}"
    return None


def main() -> None:
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        emit()
    if payload.get("error"):
        emit()
    args = (payload.get("toolCall") or {}).get("args") or {}
    raw_path = args.get("Path") or args.get("path") or args.get("TargetFile") or args.get("file_path") or ""
    if not raw_path:
        emit()
    p = pathlib.Path(str(raw_path))
    if not p.is_file():
        emit()
    cwd = pathlib.Path(str(payload.get("cwd") or p.parent))
    err = check_file(p, cwd)
    if err:
        emit(f"Archivo guardado, pero post-edit-check detectó problemas:\n{err}")
    emit()


if __name__ == "__main__":
    main()
