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
    res = subprocess.run(
        ["git", "-C", str(root), "status", "--porcelain", "-uall"],
        check=False,
        capture_output=True,
        text=True,
        timeout=2.0,
    )
    if res.returncode != 0:
        return []
    files: list[pathlib.Path] = []
    for line in res.stdout.splitlines():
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


def check_file(path: pathlib.Path, root: pathlib.Path) -> list[str]:
    """Run fast, read-only syntax and lint checks on a single file."""
    issues: list[str] = []
    ext = path.suffix.lower()
    rel = str(path.relative_to(root)) if path.is_relative_to(root) else str(path)

    if ext == ".py":
        try:
            ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except SyntaxError as exc:
            issues.append(f"{rel}: SyntaxError línea {exc.lineno}: {exc.msg}")
            return issues
        except OSError:
            return issues
        if shutil.which("ruff"):
            r = subprocess.run(
                ["ruff", "check", "--no-fix", "--quiet", str(path)],
                check=False,
                capture_output=True,
                text=True,
                timeout=2.0,
            )
            if r.returncode != 0 and r.stdout.strip():
                issues.append(f"{rel} (ruff): {r.stdout.strip().splitlines()[0]}")
    elif ext == ".json":
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as exc:
            issues.append(f"{rel}: JSON inválido ({exc})")
    elif ext in {".sh", ".bash"} and shutil.which("bash"):
        r = subprocess.run(
            ["bash", "-n", str(path)],
            check=False,
            capture_output=True,
            text=True,
            timeout=2.0,
        )
        if r.returncode != 0:
            issues.append(f"{rel} (bash -n): {(r.stderr or r.stdout).strip()}")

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

    issues: list[str] = []
    for fp in dirty[:25]:
        issues.extend(check_file(fp, root))
        if len(issues) >= 8:
            break

    if issues:
        summary = "\n".join(f"- {it}" for it in issues)
        emit(
            "continue",
            "dev-flow-gate (.agy-dev-mode activo): corrige estos errores antes de cerrar:\n" + summary,
        )

    emit("allow")


if __name__ == "__main__":
    main()
