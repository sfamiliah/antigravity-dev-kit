#!/usr/bin/env python3
"""Cross-platform, idempotent installer & uninstaller for Antigravity Dev Kit (stdlib only)."""

import argparse
import datetime
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tarfile
import tempfile

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
PLUGINS_SRC = REPO_ROOT / "plugins"
LOCK_FILE = REPO_ROOT / "dependencies.lock.json"
MANAGED_PLUGINS = ["core-guardrails", "core-dev-skills", "c7-docs", "cbm-graph"]

FORBIDDEN_UNICODE = {
    0x200B, 0x200C, 0x200D, 0x200E, 0x200F,
    0x202A, 0x202B, 0x202C, 0x202D, 0x202E,
    0x2060, 0x2066, 0x2067, 0x2068, 0x2069, 0xFEFF,
}


def default_plugins_dir() -> pathlib.Path:
    """Return Antigravity's global plugins directory for Linux, macOS, and Windows."""
    return pathlib.Path.home() / ".gemini" / "config" / "plugins"


def confirm(prompt: str, assume_yes: bool) -> bool:
    """Prompt the user unless --yes is passed; fail safe in non-interactive shells."""
    if assume_yes:
        return True
    if not sys.stdin.isatty():
        print(f"[ERROR] '{prompt}' requiere confirmación interactiva (o usa --yes).", file=sys.stderr)
        return False
    ans = input(f"{prompt} [s/N]: ").strip().lower()
    return ans in {"s", "si", "sí", "y", "yes"}


def scan_unicode(root: pathlib.Path) -> list[str]:
    """Return files containing invisible/bidi Unicode characters (Trojan Source check)."""
    hits: list[str] = []
    targets = [root] if root.is_file() else sorted(p for p in root.rglob("*") if p.is_file())
    for fp in targets:
        if ".git" in fp.parts:
            continue
        txt = fp.read_text(encoding="utf-8", errors="ignore")
        if any(ord(ch) in FORBIDDEN_UNICODE for ch in txt):
            hits.append(str(fp))
    return hits


def create_backup(
    plugins_dir: pathlib.Path,
    plugin_names: list[str],
    backup_dir: pathlib.Path,
    prefix: str = "plugins-backup",
) -> pathlib.Path | None:
    """Create a timestamped tar.gz backup of existing target plugins (never includes OAuth/secrets)."""
    existing = [plugins_dir / name for name in plugin_names if (plugins_dir / name).exists()]
    if not existing:
        return None
    backup_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.datetime.now(datetime.UTC).strftime("%Y%m%d_%H%M%S_%f")
    archive = backup_dir / f"{prefix}-{ts}.tar.gz"
    with tarfile.open(archive, "w:gz") as tf:
        for item in existing:
            for fp in sorted(item.rglob("*")):
                low = fp.name.lower()
                if "oauth" in low or low.endswith((".key", ".pem")) or low == "config.json":
                    continue
                tf.add(fp, arcname=str(fp.relative_to(plugins_dir)))
    return archive


def adapt_hooks_for_windows(hooks_path: pathlib.Path) -> None:
    """Replace python3 with python on Windows if python3 is unavailable."""
    if os.name != "nt" or shutil.which("python3"):
        return
    txt = hooks_path.read_text(encoding="utf-8")
    hooks_path.write_text(txt.replace("python3 ", "python "), encoding="utf-8")


def git_clone_pinned(repo: str, commit: str, dest: pathlib.Path) -> None:
    """Clone repository at exact pinned commit SHA without running arbitrary scripts."""
    subprocess.run(["git", "init", "-q", str(dest)], check=True)
    subprocess.run(["git", "-C", str(dest), "remote", "add", "origin", repo], check=True)
    subprocess.run(["git", "-C", str(dest), "fetch", "--depth", "1", "origin", commit], check=True)
    subprocess.run(["git", "-C", str(dest), "checkout", "-q", "FETCH_HEAD"], check=True)
    actual = subprocess.run(
        ["git", "-C", str(dest), "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    if actual != commit:
        raise RuntimeError(f"Commit mismatch for {repo}: expected {commit}, got {actual}")


def parse_csv_set(raw: str | None) -> set[str]:
    """Parse a comma-separated CLI option into a clean set of names."""
    if not raw:
        return set()
    return {part.strip() for part in raw.split(",") if part.strip()}


def install_third_party(
    plugins_dir: pathlib.Path,
    skip_plugins: set[str],
    skip_skills: set[str],
) -> list[str]:
    """Fetch pinned third-party skills from dependencies.lock.json, audit Unicode, and install."""
    if not shutil.which("git"):
        raise RuntimeError("git es obligatorio para --with-third-party.")
    lock = json.loads(LOCK_FILE.read_text(encoding="utf-8"))
    installed_extra_plugins: list[str] = []

    with tempfile.TemporaryDirectory(prefix="agy-devkit-3p-") as tmp:
        tmp_path = pathlib.Path(tmp)
        repo_cache: dict[tuple[str, str], pathlib.Path] = {}

        def get_repo(repo_url: str, commit: str) -> pathlib.Path:
            key = (repo_url, commit)
            if key not in repo_cache:
                dest = tmp_path / f"repo_{len(repo_cache)}"
                print(f"  [fetch] {repo_url} @ {commit[:10]}...")
                git_clone_pinned(repo_url, commit, dest)
                repo_cache[key] = dest
            return repo_cache[key]

        # 1. Third-party standalone plugins (superpowers without hooks/)
        for entry in lock.get("thirdPartyPlugins", []):
            if entry["targetPlugin"] in skip_plugins or entry["id"] in skip_plugins:
                print(f"  [skip] plugin {entry['targetPlugin']}")
                continue
            repo_dir = get_repo(entry["repo"], entry["commit"])
            src_skills = repo_dir / entry["sourceSubdir"]
            if scan_unicode(src_skills):
                raise RuntimeError(f"Unicode invisible detectado en {entry['id']}")
            dst_plugin = plugins_dir / entry["targetPlugin"]
            if dst_plugin.exists():
                shutil.rmtree(dst_plugin)
            dst_plugin.mkdir(parents=True)
            shutil.copytree(src_skills, dst_plugin / "skills")
            for sk in skip_skills:
                skipped_dir = dst_plugin / "skills" / sk
                if skipped_dir.is_dir():
                    shutil.rmtree(skipped_dir)
            manifest = {
                "name": entry["targetPlugin"],
                "displayName": "Superpowers",
                "version": "pinned",
                "description": "Pinned methodology and TDD skills installed without nested hooks.",
            }
            (dst_plugin / "plugin.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
            installed_extra_plugins.append(entry["targetPlugin"])

        # 2. Cherry-picked skills & agents into core-dev-skills
        if "core-dev-skills" in skip_plugins:
            return installed_extra_plugins
        cds_dir = plugins_dir / "core-dev-skills"
        for item in lock.get("thirdPartyCoreDevItems", []):
            if item["id"] in skip_skills or item["targetName"] in skip_skills:
                print(f"  [skip] skill/agent {item['id']}")
                continue
            repo_dir = get_repo(item["repo"], item["commit"])
            kind = item["kind"]
            if kind == "skill":
                src = next((repo_dir / c for c in item["sourceCandidates"] if (repo_dir / c).is_dir()), None)
                if not src:
                    raise RuntimeError(f"Ruta fuente no encontrada para {item['id']}")
                if scan_unicode(src):
                    raise RuntimeError(f"Unicode invisible detectado en {item['id']}")
                dst = cds_dir / "skills" / item["targetName"]
                if dst.exists():
                    shutil.rmtree(dst)
                shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".ruff_cache"))
                lic = repo_dir / "LICENSE"
                if lic.is_file() and not (dst / "LICENSE").exists():
                    shutil.copy2(lic, dst / "LICENSE")
            elif kind == "skill_stop_slop":
                dst = cds_dir / "skills" / item["targetName"]
                if dst.exists():
                    shutil.rmtree(dst)
                dst.mkdir(parents=True)
                for fn in ("SKILL.md", "LICENSE"):
                    if (repo_dir / fn).is_file():
                        shutil.copy2(repo_dir / fn, dst / fn)
                if (repo_dir / "references").is_dir():
                    shutil.copytree(repo_dir / "references", dst / "references")
                if scan_unicode(dst):
                    raise RuntimeError("Unicode invisible detectado en stop-slop")
            elif kind == "skill_impeccable_md_only":
                src = repo_dir / item["sourceSubdir"]
                dst = cds_dir / "skills" / item["targetName"]
                if dst.exists():
                    shutil.rmtree(dst)
                dst.mkdir(parents=True)
                shutil.copytree(src / "reference", dst / "reference")
                if (repo_dir / "LICENSE").is_file():
                    shutil.copy2(repo_dir / "LICENSE", dst / "LICENSE")
                skill_txt = (src / "SKILL.md").read_text(encoding="utf-8")
                s_idx = skill_txt.find("## Setup")
                e_idx = skill_txt.find("## Modes")
                if s_idx != -1 and e_idx != -1:
                    md_setup = (
                        "## Setup (Markdown-Only Mode)\n\n"
                        "1. Read `PRODUCT.md` and `DESIGN.md` directly if present; do not run `npx` or CLI scripts.\n"
                        "2. Load the matching playbook from `reference/` and read `reference/craft-floor.md` before UI edits.\n\n"
                    )
                    skill_txt = skill_txt[:s_idx] + md_setup + skill_txt[e_idx:]
                lines = [ln for ln in skill_txt.splitlines() if not ln.startswith("Utilities:")]
                (dst / "SKILL.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
                if scan_unicode(dst):
                    raise RuntimeError("Unicode invisible detectado en impeccable")
            elif kind == "agent_code_simplifier":
                src_file = repo_dir / item["sourceFile"]
                if scan_unicode(src_file):
                    raise RuntimeError("Unicode invisible detectado en code-simplifier")
                raw = src_file.read_text(encoding="utf-8")
                body = raw.split("---", 2)[2].lstrip("\n")
                body = body.replace("from CLAUDE.md", "from `AGENTS.md` / `GEMINI.md` and the project's language conventions")
                out = (
                    "---\n"
                    "name: code-simplifier\n"
                    "description: >-\n"
                    "  Simplifies and refines recently modified code for clarity, consistency, and maintainability\n"
                    "  while preserving exact functionality. Invoke after tests pass on non-trivial diffs.\n"
                    "subagent: true\n"
                    "mainAgent: false\n"
                    "tools: [read_file, edit_file, run_command]\n"
                    "---\n\n" + body
                )
                (cds_dir / "agents").mkdir(exist_ok=True)
                (cds_dir / "agents" / item["targetName"]).write_text(out, encoding="utf-8")
    return installed_extra_plugins


def do_install(
    plugins_dir: pathlib.Path,
    with_third_party: bool,
    assume_yes: bool,
    dry_run: bool,
    skip_plugins: set[str] | None = None,
    skip_skills: set[str] | None = None,
) -> int:
    """Install kit plugins idempotently with backup and overwrite confirmation."""
    skip_plugins = set(skip_plugins or set())
    skip_skills = set(skip_skills or set())
    known_plugins = set(MANAGED_PLUGINS) | {"superpowers"}
    unknown_plugins = sorted(skip_plugins - known_plugins)
    if unknown_plugins:
        print(f"[ERROR] Plugins desconocidos en --skip-plugins: {', '.join(unknown_plugins)}", file=sys.stderr)
        return 2

    manifest_path = plugins_dir.parent / ".antigravity-dev-kit-manifest.json"
    backup_dir = plugins_dir.parent / ".antigravity-dev-kit-backups"
    prev_manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.is_file() else None

    managed_to_install = [p for p in MANAGED_PLUGINS if p not in skip_plugins]
    target_plugins = list(managed_to_install)
    if with_third_party and "superpowers" not in skip_plugins:
        target_plugins.append("superpowers")

    collisions = [p for p in target_plugins if (plugins_dir / p).exists()]
    if collisions:
        msg = f"Se encontraron plugins existentes ({', '.join(collisions)}). ¿Crear backup y sobrescribir?"
        if not dry_run and not confirm(msg, assume_yes):
            print("Instalación cancelada sin cambios.")
            return 1

    if dry_run:
        print(f"[DRY-RUN] Destino: {plugins_dir}")
        print(f"[DRY-RUN] Plugins a instalar: {', '.join(target_plugins) if target_plugins else '(ninguno)'}")
        if skip_plugins:
            print(f"[DRY-RUN] Plugins omitidos: {', '.join(sorted(skip_plugins))}")
        if skip_skills:
            print(f"[DRY-RUN] Skills omitidas: {', '.join(sorted(skip_skills))}")
        return 0

    plugins_dir.mkdir(parents=True, exist_ok=True)

    # Preserve original pre-kit backup state (including None on clean installs) across re-runs
    if prev_manifest is not None:
        initial_backup = prev_manifest.get("initialBackup")
        initial_preexisting = prev_manifest.get("preexistingPlugins", [])
    else:
        bkp = create_backup(plugins_dir, target_plugins, backup_dir, prefix="initial-pre-kit")
        initial_backup = str(bkp) if bkp else None
        initial_preexisting = collisions

    # Always make a fresh safety backup when overwriting
    if collisions and prev_manifest:
        create_backup(plugins_dir, target_plugins, backup_dir, prefix="overwrite-backup")

    # When updating without --with-third-party, preserve declared third-party skills/agents inside core-dev-skills
    preserved_cds_dir: tempfile.TemporaryDirectory[str] | None = None
    if not with_third_party and "core-dev-skills" in managed_to_install:
        existing_cds = plugins_dir / "core-dev-skills"
        if existing_cds.is_dir():
            first_party_skills = {p.name for p in (PLUGINS_SRC / "core-dev-skills" / "skills").iterdir() if p.is_dir()}
            src_agents_dir = PLUGINS_SRC / "core-dev-skills" / "agents"
            first_party_agents = {p.name for p in src_agents_dir.iterdir() if p.is_file()} if src_agents_dir.is_dir() else set()
            lock_items = json.loads(LOCK_FILE.read_text(encoding="utf-8")).get("thirdPartyCoreDevItems", []) if LOCK_FILE.is_file() else []
            third_party_skills = {it["targetName"] for it in lock_items if str(it.get("kind", "")).startswith("skill")}
            third_party_agents = {it["targetName"] for it in lock_items if str(it.get("kind", "")).startswith("agent")}
            preserved_cds_dir = tempfile.TemporaryDirectory(prefix="agy-preserve-cds-")
            p_root = pathlib.Path(preserved_cds_dir.name)
            if (existing_cds / "skills").is_dir():
                for sk_dir in (existing_cds / "skills").iterdir():
                    if sk_dir.is_dir() and sk_dir.name in third_party_skills and sk_dir.name not in first_party_skills:
                        shutil.copytree(sk_dir, p_root / "skills" / sk_dir.name)
            if (existing_cds / "agents").is_dir():
                for ag_file in (existing_cds / "agents").iterdir():
                    if ag_file.is_file() and ag_file.name in third_party_agents and ag_file.name not in first_party_agents:
                        (p_root / "agents").mkdir(exist_ok=True)
                        shutil.copy2(ag_file, p_root / "agents" / ag_file.name)

    try:
        for name in managed_to_install:
            src = PLUGINS_SRC / name
            dst = plugins_dir / name
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".ruff_cache"))
            if name == "core-guardrails":
                adapt_hooks_for_windows(dst / "hooks.json")

        if preserved_cds_dir is not None:
            p_root = pathlib.Path(preserved_cds_dir.name)
            dst_cds = plugins_dir / "core-dev-skills"
            if (p_root / "skills").is_dir():
                for sk_dir in (p_root / "skills").iterdir():
                    shutil.copytree(sk_dir, dst_cds / "skills" / sk_dir.name)
            if (p_root / "agents").is_dir():
                shutil.copytree(p_root / "agents", dst_cds / "agents", dirs_exist_ok=True)
    finally:
        if preserved_cds_dir is not None:
            preserved_cds_dir.cleanup()

    installed = list(managed_to_install)
    if with_third_party:
        installed.extend(install_third_party(plugins_dir, skip_plugins, skip_skills))
    if prev_manifest:
        for prev_name in prev_manifest.get("installedPlugins", []):
            if prev_name not in installed and (plugins_dir / prev_name).exists():
                installed.append(prev_name)

    # Ensure on-demand MCP plugins start disabled in Antigravity without leaving uninstall residue
    config_path = plugins_dir.parent / "config.json"
    if prev_manifest and "configJsonPreexisted" in prev_manifest:
        config_preexisted = bool(prev_manifest["configJsonPreexisted"])
        disabled_by_kit: list[str] = list(prev_manifest.get("disabledByKit", []))
    else:
        config_preexisted = config_path.is_file()
        disabled_by_kit = []

    if shutil.which("agy") and plugins_dir.resolve() == default_plugins_dir().resolve():
        existing_cfg_plugins: dict = {}
        if config_path.is_file():
            try:
                cfg = json.loads(config_path.read_text(encoding="utf-8"))
                if isinstance(cfg, dict) and isinstance(cfg.get("plugins"), dict):
                    existing_cfg_plugins = cfg["plugins"]
            except (json.JSONDecodeError, OSError):
                existing_cfg_plugins = {}
        for opt_mcp in ("c7-docs", "cbm-graph"):
            if opt_mcp in managed_to_install and opt_mcp not in existing_cfg_plugins:
                res = subprocess.run(["agy", "plugin", "disable", opt_mcp], check=False, capture_output=True, text=True)
                if res.returncode == 0 and opt_mcp not in disabled_by_kit:
                    disabled_by_kit.append(opt_mcp)

    manifest_data = {
        "installedPlugins": sorted(set(installed)),
        "preexistingPlugins": sorted(set(initial_preexisting)),
        "initialBackup": initial_backup,
        "disabledByKit": sorted(set(disabled_by_kit)),
        "configJsonPreexisted": config_preexisted,
        "updatedAtUtc": datetime.datetime.now(datetime.UTC).isoformat(),
    }
    manifest_path.write_text(json.dumps(manifest_data, indent=2) + "\n", encoding="utf-8")

    print(f"Instalación completada en: {plugins_dir}")
    if initial_backup:
        print(f"Backup previo guardado en: {initial_backup}")
    print("Plugins gestionados:", ", ".join(manifest_data["installedPlugins"]))
    print(
        "Siguiente paso: ejecuta `agy plugin validate --strict` en core-guardrails, core-dev-skills y c7-docs "
        "(y sin --strict en cbm-graph si no tienes codebase-memory-mcp), luego prueba `echo __SAFETY_GATE_CANARY__`."
    )
    return 0


def do_uninstall(plugins_dir: pathlib.Path, assume_yes: bool, dry_run: bool) -> int:
    """Remove installed kit plugins and restore pre-install backup if one existed."""
    manifest_path = plugins_dir.parent / ".antigravity-dev-kit-manifest.json"
    if not manifest_path.is_file():
        print(f"No se encontró manifiesto en {manifest_path}. Nada que desinstalar.")
        return 0

    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    installed = data.get("installedPlugins", [])
    initial_backup = data.get("initialBackup")

    if dry_run:
        print(f"[DRY-RUN] Eliminaría: {', '.join(installed)}")
        if initial_backup:
            print(f"[DRY-RUN] Restauraría backup original: {initial_backup}")
        return 0

    if not confirm(f"¿Desinstalar {', '.join(installed)} de {plugins_dir}?", assume_yes):
        print("Desinstalación cancelada.")
        return 1

    for name in installed:
        target = plugins_dir / name
        if target.exists():
            shutil.rmtree(target)

    if initial_backup and pathlib.Path(initial_backup).is_file():
        with tarfile.open(initial_backup, "r:gz") as tf:
            if sys.version_info >= (3, 12):
                tf.extractall(path=plugins_dir, filter="data")
            else:
                for member in tf.getmembers():
                    dest = (plugins_dir / member.name).resolve()
                    if not str(dest).startswith(str(plugins_dir.resolve())):
                        raise RuntimeError(f"Ruta insegura en backup: {member.name}")
                tf.extractall(path=plugins_dir)
        print(f"Configuración original restaurada desde: {initial_backup}")

    disabled_by_kit = data.get("disabledByKit", [])
    config_path = plugins_dir.parent / "config.json"
    if disabled_by_kit and config_path.is_file():
        try:
            cfg = json.loads(config_path.read_text(encoding="utf-8"))
            if isinstance(cfg, dict) and isinstance(cfg.get("plugins"), dict):
                for opt_mcp in disabled_by_kit:
                    cfg["plugins"].pop(opt_mcp, None)
                if not cfg["plugins"]:
                    cfg.pop("plugins", None)
                if not cfg and not data.get("configJsonPreexisted", True):
                    config_path.unlink()
                else:
                    fd, tmp_name = tempfile.mkstemp(dir=config_path.parent, prefix=".config.", suffix=".tmp")
                    try:
                        with os.fdopen(fd, "w", encoding="utf-8") as tmp_fp:
                            tmp_fp.write(json.dumps(cfg, indent=2) + "\n")
                        os.chmod(tmp_name, 0o600)
                        os.replace(tmp_name, config_path)
                    except Exception:
                        if os.path.exists(tmp_name):
                            os.unlink(tmp_name)
                        raise
        except (json.JSONDecodeError, OSError):
            pass

    manifest_path.unlink()
    print("Desinstalación completada.")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Instalador/desinstalador idempotente para Antigravity Dev Kit.")
    parser.add_argument("--target-dir", type=pathlib.Path, default=default_plugins_dir(), help="Directorio destino de plugins.")
    parser.add_argument("--with-third-party", action="store_true", help="Clonar y auditar skills de terceros fijadas en dependencies.lock.json.")
    parser.add_argument("--skip-plugins", default="", help="Lista separada por comas de plugins a omitir (ej. cbm-graph,c7-docs).")
    parser.add_argument("--skip-skills", default="", help="Lista separada por comas de skills/agentes de terceros a omitir (ej. animate).")
    parser.add_argument("--uninstall", action="store_true", help="Desinstalar el kit y restaurar el backup previo si existía.")
    parser.add_argument("--yes", "-y", action="store_true", help="No pedir confirmación interactiva.")
    parser.add_argument("--dry-run", action="store_true", help="Mostrar acciones sin modificar nada.")
    args = parser.parse_args()

    if args.uninstall:
        sys.exit(do_uninstall(args.target_dir, args.yes, args.dry_run))
    sys.exit(
        do_install(
            args.target_dir,
            args.with_third_party,
            args.yes,
            args.dry_run,
            skip_plugins=parse_csv_set(args.skip_plugins),
            skip_skills=parse_csv_set(args.skip_skills),
        )
    )


if __name__ == "__main__":
    main()
