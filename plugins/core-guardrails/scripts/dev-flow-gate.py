#!/usr/bin/env python3
"""Opt-in Stop hook gate for Antigravity Dev Kit (stdlib only, 100% read-only).

Activates ONLY when a passive `.agy-dev-mode` marker file exists in the workspace
(current directory up to git root). Never executes commands from untrusted files,
never creates __pycache__, and guards against infinite loops via continuationActive.
"""

import ast
import json
import pathlib
import shutil
import subprocess
import sys

CHECKABLE_EXTS = {".py", ".json", ".sh", ".bash"}


def emit(decision: str, reason: str | None = None) -> None:
    out = {"decision": decision}
    if reason:
        out["reason"] = reason
    sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
    sys.exit(0)


def run_cmd(cmd: list[str], timeout: float = 2.0) -> tuple[int, str, str]:
    """Run a read-only command safely with bounded timeout (never raises on timeout/OSError)."""
    try:
        r = subprocess.run(cmd, check=False, capture_output=True, text=True, timeout=timeout)
        return r.returncode, r.stdout, r.stderr
    except (OSError, subprocess.TimeoutExpired):
        return 0, "", ""


def find_dev_mode_root(cwd: pathlib.Path) -> pathlib.Path | None:
    """Walk up from cwd to git root looking for `.agy-dev-mode`."""
    cur = cwd.resolve()
    for parent in [cur, *cur.parents]:
        if (parent / ".agy-dev-mode").exists():
            return parent
        if (parent / ".git").exists():
            break
    return None


def get_dirty_files(root: pathlib.Path) -> list[pathlib.Path]:
    """Return modified/untracked files inside git repo (read-only)."""
    if not shutil.which("git") or not (root / ".git").exists():
        return []
    rc, stdout, _ = run_cmd(["git", "-C", str(root), "status", "--porcelain", "-uall"], timeout=2.0)
    if rc != 0:
        return []
    files: list[pathlib.Path] = []
    for line in stdout.splitlines():
        if len(line) < 4:
            continue
        status = line[:2]
        if "D" in status:
            continue
        rel = line[3:].strip()
        if " -> " in rel:
            rel = rel.split(" -> ", 1)[1].strip()
        rel = rel.strip('"')
        p = root / rel
        if p.is_file() and p.suffix.lower() in CHECKABLE_EXTS:
            files.append(p)
    return files


def check_files(files: list[pathlib.Path], root: pathlib.Path) -> list[str]:
    """Run fast, read-only syntax and batched lint checks without mutating disk."""
    issues: list[str] = []
    valid_py: list[pathlib.Path] = []

    for path in files:
        if len(issues) >= 8:
            break
        ext = path.suffix.lower()
        rel = str(path.relative_to(root)) if path.is_relative_to(root) else str(path)

        if ext == ".py":
            try:
                ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
                valid_py.append(path)
            except SyntaxError as exc:
                issues.append(f"{rel}: SyntaxError línea {exc.lineno}: {exc.msg}")
            except (OSError, ValueError):
                pass
        elif ext == ".json":
            try:
                json.loads(path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError) as exc:
                issues.append(f"{rel}: JSON inválido ({exc})")
        elif ext in {".sh", ".bash"} and shutil.which("bash"):
            rc, stdout, stderr = run_cmd(["bash", "-n", str(path)], timeout=1.5)
            if rc != 0:
                issues.append(f"{rel} (bash -n): {(stderr or stdout).strip()}")

    if valid_py and len(issues) < 8 and shutil.which("ruff"):
        rc, stdout, _ = run_cmd(["ruff", "check", "--no-fix", "--quiet", *[str(p) for p in valid_py]], timeout=2.5)
        if rc != 0 and stdout.strip():
            for line in stdout.strip().splitlines():
                issues.append(f"ruff: {line}")
                if len(issues) >= 8:
                    break

    return issues


def main() -> None:
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        emit("allow")

    # Never interfere with cancellations, errors, token limits, or already-continued turns
    if payload.get("terminationReason") != "NO_TOOL_CALL":
        emit("allow")
    if payload.get("continuationActive") or int(payload.get("executionNum") or 0) >= 1:
        emit("allow")

    cwd_raw = str(payload.get("cwd") or "")
    if not cwd_raw:
        emit("allow")
    cwd = pathlib.Path(cwd_raw)
    if not cwd.is_dir():
        emit("allow")

    root = find_dev_mode_root(cwd)
    if root is None:
        emit("allow")

    dirty = get_dirty_files(root)
    if not dirty:
        emit("allow")

    issues = check_files(dirty[:25], root)
    if issues:
        summary = "\n".join(f"- {it}" for it in issues)
        emit(
            "continue",
            "dev-flow-gate (.agy-dev-mode activo): corrige estos errores antes de cerrar:\n" + summary,
        )

    emit("allow")


if __name__ == "__main__":
    main()
