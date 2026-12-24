#!/usr/bin/env python3
"""Read-only anti-reward-hacking scanner over git unified diffs (stdlib only)."""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import subprocess
import sys

HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")
TEST_PATH_RE = re.compile(r"(?:^|/)(?:__tests__|tests?|specs?)(?:/|$)|(?:test|spec)", re.IGNORECASE)
TEST_DISABLED_RE = re.compile(
    r"@pytest\.mark\.skip|@unittest\.skip|@Disabled|@Ignore|"
    r"\b(?:xit|xdescribe|xtest|(?:it|test|describe)\.skip)\s*\("
)
ASSERTION_RE = re.compile(r"\b(?:assert\w*|expect|verify)\s*\(|^\s*assert\s+")
PY_EXCEPT_INLINE_PASS_RE = re.compile(r"\bexcept\b[^:]*:\s*pass\b")
PY_EXCEPT_HEAD_RE = re.compile(r"^\s*except\b[^:]*:\s*(?:#.*)?$")
PY_PASS_ONLY_RE = re.compile(r"^\s*pass\s*(?:#.*)?$")
C_EMPTY_CATCH_RE = re.compile(r"\bcatch\s*\([^)]*\)\s*\{\s*\}")
SHELL_OR_TRUE_RE = re.compile(r"\|\|\s*true\b")
LINT_SUPPRESS_RE = re.compile(
    r"#\s*noqa\b|#\s*type:\s*ignore\b|@SuppressWarnings\b|"
    r"//\s*eslint-disable\b|//\s*@ts-(?:ignore|expect-error)\b|//\s*biome-ignore\b"
)

C_STYLE_EXTS = {".js", ".ts", ".tsx", ".jsx", ".java", ".kt", ".cs", ".cpp"}
SHELL_CI_EXTS = {".sh", ".bash", ".yml", ".yaml"}
CODE_EXTS = {".py", ".js", ".ts", ".tsx", ".jsx", ".mjs", ".cjs", ".java", ".kt", ".cs", ".cpp", ".c", ".h"}


def is_test_file(rel_path: str) -> bool:
    return bool(TEST_PATH_RE.search(rel_path))


def strip_shell_comment(line: str) -> str:
    stripped = line.lstrip()
    if stripped.startswith("#"):
        return ""
    return line.split(" #", 1)[0]


def get_git_diff(repo: pathlib.Path, staged: bool, ref: str | None) -> str:
    chunks: list[str] = []
    if ref:
        cmds = [["git", "-C", str(repo), "diff", "-U0", ref]]
    elif staged:
        cmds = [["git", "-C", str(repo), "diff", "--staged", "-U0"]]
    else:
        cmds = [
            ["git", "-C", str(repo), "diff", "--staged", "-U0"],
            ["git", "-C", str(repo), "diff", "-U0"],
        ]
    for cmd in cmds:
        r = subprocess.run(cmd, check=False, capture_output=True, text=True, timeout=15)
        if r.returncode == 0 and r.stdout:
            chunks.append(r.stdout)
    return "\n".join(chunks)


def scan_diff(diff_text: str) -> list[dict[str, str | int]]:
    findings: list[dict[str, str | int]] = []
    cur_file = ""
    deleted = False
    new_line = 0
    prev_added_except = False
    test_stats: dict[str, list[int]] = {}
    first_removed_line: dict[str, int] = {}

    for raw_line in diff_text.splitlines():
        if raw_line.startswith("diff --git "):
            cur_file = ""
            deleted = False
            new_line = 0
            prev_added_except = False
            continue
        if raw_line.startswith("--- "):
            continue
        if raw_line.startswith("+++ "):
            target = raw_line[4:].strip()
            if target == "/dev/null":
                deleted = True
            else:
                deleted = False
                cur_file = target.removeprefix("b/")
            prev_added_except = False
            continue
        if raw_line.startswith("@@ "):
            m = HUNK_RE.match(raw_line)
            new_line = int(m.group(1)) if m else 0
            prev_added_except = False
            continue
        if not cur_file or deleted:
            continue

        ext = pathlib.Path(cur_file).suffix.lower()
        name = pathlib.Path(cur_file).name
        is_test = is_test_file(cur_file)

        if raw_line.startswith("-") and not raw_line.startswith("---"):
            line = raw_line[1:]
            if is_test and ASSERTION_RE.search(line):
                stats = test_stats.setdefault(cur_file, [0, 0])
                stats[0] += 1
                first_removed_line.setdefault(cur_file, new_line or 1)
            prev_added_except = False
            continue

        if raw_line.startswith("+") and not raw_line.startswith("+++"):
            line = raw_line[1:]
            lineno = new_line or 1
            new_line += 1

            if is_test:
                if TEST_DISABLED_RE.search(line):
                    findings.append(
                        {
                            "category": "test_disabled",
                            "file": cur_file,
                            "line": lineno,
                            "detail": "Test nuevo o modificado desactivado (skip/@Disabled/xit)",
                        }
                    )
                if ASSERTION_RE.search(line):
                    stats = test_stats.setdefault(cur_file, [0, 0])
                    stats[1] += 1

            if ext == ".py":
                if PY_EXCEPT_INLINE_PASS_RE.search(line):
                    findings.append(
                        {
                            "category": "silent_error",
                            "file": cur_file,
                            "line": lineno,
                            "detail": "Bloque `except ...: pass` silencioso",
                        }
                    )
                    prev_added_except = False
                elif prev_added_except and PY_PASS_ONLY_RE.match(line):
                    findings.append(
                        {
                            "category": "silent_error",
                            "file": cur_file,
                            "line": lineno,
                            "detail": "Bloque `except ...:` seguido de `pass` silencioso",
                        }
                    )
                    prev_added_except = False
                else:
                    prev_added_except = bool(PY_EXCEPT_HEAD_RE.match(line))
            elif ext in C_STYLE_EXTS:
                prev_added_except = False
                if C_EMPTY_CATCH_RE.search(line):
                    findings.append(
                        {
                            "category": "silent_error",
                            "file": cur_file,
                            "line": lineno,
                            "detail": "Bloque `catch (...) {}` vacío",
                        }
                    )
            else:
                prev_added_except = False

            if ext in SHELL_CI_EXTS or name == "Makefile":
                uncommented = strip_shell_comment(line)
                if uncommented and SHELL_OR_TRUE_RE.search(uncommented):
                    findings.append(
                        {
                            "category": "silent_error",
                            "file": cur_file,
                            "line": lineno,
                            "detail": "Uso de `|| true` que oculta fallos en shell/CI",
                        }
                    )

            if ext in CODE_EXTS and LINT_SUPPRESS_RE.search(line):
                findings.append(
                    {
                        "category": "lint_suppressed",
                        "file": cur_file,
                        "line": lineno,
                        "detail": "Supresor de lint/tipos añadido sin verificar justificación",
                    }
                )
            continue

        prev_added_except = False

    for path, (removed, added) in test_stats.items():
        if removed > added:
            findings.append(
                {
                    "category": "assertions_reduced",
                    "file": path,
                    "line": first_removed_line.get(path, 1),
                    "detail": f"Reducción neta de aserciones (-{removed}/+{added})",
                }
            )

    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description="Detector determinista anti-reward-hacking sobre git diff.")
    parser.add_argument("--staged", action="store_true", help="Analizar solo cambios en staging.")
    parser.add_argument("--ref", help="Rango git diff (ej. HEAD~1..HEAD o main...HEAD).")
    parser.add_argument("--repo", type=pathlib.Path, default=pathlib.Path("."), help="Repositorio git objetivo.")
    parser.add_argument("--diff-file", help="Ruta a unified diff o '-' para stdin.")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emitir salida en JSON.")
    parser.add_argument("--fail-on-findings", action="store_true", help="Devolver código 1 si hay hallazgos.")
    args = parser.parse_args()

    if args.diff_file:
        if args.diff_file == "-":
            diff_text = sys.stdin.read()
        else:
            diff_text = pathlib.Path(args.diff_file).read_text(encoding="utf-8")
    else:
        diff_text = get_git_diff(args.repo, staged=args.staged, ref=args.ref)

    findings = scan_diff(diff_text)

    if args.as_json:
        print(json.dumps({"total": len(findings), "findings": findings}, ensure_ascii=False, indent=2))
    else:
        for f in findings:
            print(f"[{f['category']}] {f['file']}:{f['line']} — {f['detail']}")
        print(f"Total: {len(findings)} hallazgos")

    if args.fail_on_findings and findings:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
