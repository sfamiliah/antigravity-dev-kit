#!/usr/bin/env python3
"""Ultralight Leitner spaced-repetition CLI (1d/3d/7d/21d, stdlib only)."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import pathlib
import sys
import tempfile

INTERVALS_DAYS = (1, 3, 7, 21)


def default_store_path() -> pathlib.Path:
    env_store = os.environ.get("AGY_STUDY_STORE")
    if env_store:
        return pathlib.Path(env_store)
    return pathlib.Path.home() / ".local" / "share" / "agy-study" / "cards.json"


def parse_today(raw: str | None) -> dt.date:
    return dt.date.fromisoformat(raw) if raw else dt.date.today()


def load_store(path: pathlib.Path) -> dict:
    if not path.is_file():
        return {"schemaVersion": 1, "nextId": 1, "cards": []}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("cards"), list):
        raise TypeError(f"Formato inválido en {path}")
    return data


def save_store(path: pathlib.Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".cards-", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        os.replace(tmp_name, path)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def cmd_add(args: argparse.Namespace, store_path: pathlib.Path, today: dt.date) -> int:
    data = load_store(store_path)
    cid = int(data.get("nextId") or (max((int(c.get("id", 0)) for c in data["cards"]), default=0) + 1))
    card = {
        "id": cid,
        "topic": args.topic.strip(),
        "pitfall": args.pitfall.strip(),
        "question": args.question.strip(),
        "tag": (args.tag or "").strip(),
        "box": 1,
        "reps": 0,
        "created": today.isoformat(),
        "due": (today + dt.timedelta(days=INTERVALS_DAYS[0])).isoformat(),
    }
    data["cards"].append(card)
    data["nextId"] = cid + 1
    save_store(store_path, data)
    if args.as_json:
        print(json.dumps(card, ensure_ascii=False, indent=2))
    else:
        print(f"Ficha #{cid} guardada (caja 1, repaso {card['due']}): {card['topic']}")
    return 0


def cmd_due(args: argparse.Namespace, store_path: pathlib.Path, today: dt.date) -> int:
    data = load_store(store_path)
    cards = data["cards"]
    selected = cards if args.show_all else [c for c in cards if str(c.get("due", "")) <= today.isoformat()]
    selected.sort(key=lambda c: (str(c.get("due", "")), int(c.get("id", 0))))

    if args.as_json:
        print(json.dumps({"today": today.isoformat(), "count": len(selected), "cards": selected}, ensure_ascii=False, indent=2))
        return 0

    if not selected:
        print(f"0 fichas pendientes para {today.isoformat()} (total almacenadas: {len(cards)}).")
        return 0

    header = "Todas las fichas" if args.show_all else f"Fichas pendientes ({today.isoformat()})"
    print(f"=== {header}: {len(selected)} ===")
    for c in selected:
        tag = f" [{c['tag']}]" if c.get("tag") else ""
        print(f"\n#{c['id']} [caja {c['box']} · vence {c['due']}]{tag} — {c['topic']}")
        print(f"  Pregunta en frío: {c['question']}")
        print(f"  Fallo típico:     {c['pitfall']}")
    return 0


def cmd_grade(args: argparse.Namespace, store_path: pathlib.Path, today: dt.date) -> int:
    data = load_store(store_path)
    target = next((c for c in data["cards"] if int(c.get("id", -1)) == args.card_id), None)
    if target is None:
        print(f"[ERROR] No existe la ficha #{args.card_id}", file=sys.stderr)
        return 1

    old_box = int(target.get("box", 1))
    if args.result == "pass":
        new_box = min(old_box + 1, len(INTERVALS_DAYS))
    else:
        new_box = 1

    days = INTERVALS_DAYS[new_box - 1]
    target["box"] = new_box
    target["reps"] = int(target.get("reps", 0)) + 1
    target["lastReviewed"] = today.isoformat()
    target["due"] = (today + dt.timedelta(days=days)).isoformat()
    save_store(store_path, data)

    if args.as_json:
        print(json.dumps(target, ensure_ascii=False, indent=2))
    else:
        print(f"Ficha #{target['id']}: {args.result} → caja {new_box} (próximo repaso en {days}d: {target['due']})")
    return 0


def cmd_stats(args: argparse.Namespace, store_path: pathlib.Path, today: dt.date) -> int:
    data = load_store(store_path)
    cards = data["cards"]
    due_n = sum(1 for c in cards if str(c.get("due", "")) <= today.isoformat())
    boxes = {f"box_{i}": sum(1 for c in cards if int(c.get("box", 1)) == i) for i in range(1, len(INTERVALS_DAYS) + 1)}
    summary = {"today": today.isoformat(), "total": len(cards), "due": due_n, "boxes": boxes}
    if args.as_json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        box_str = " · ".join(f"C{i}({INTERVALS_DAYS[i - 1]}d): {boxes[f'box_{i}']}" for i in range(1, len(INTERVALS_DAYS) + 1))
        print(f"Repaso espaciado ({today.isoformat()}): {due_n} pendientes / {len(cards)} total | {box_str}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Repaso espaciado ultraligero Leitner (1d/3d/7d/21d).")
    parser.add_argument("--store", type=pathlib.Path, default=default_store_path(), help="Ruta al archivo cards.json.")
    parser.add_argument("--today", help="Fecha simulada YYYY-MM-DD (para pruebas deterministas).")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emitir salida en JSON.")

    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="Añadir una ficha de 3 líneas.")
    p_add.add_argument("--topic", required=True, help="Concepto principal.")
    p_add.add_argument("--pitfall", required=True, help="Fallo típico a evitar.")
    p_add.add_argument("--question", required=True, help="Pregunta en frío para autoevaluación.")
    p_add.add_argument("--tag", default="", help="Etiqueta opcional (ej. 42, sql, java).")

    p_due = sub.add_parser("due", help="Listar fichas pendientes hoy.")
    p_due.add_argument("--all", action="store_true", dest="show_all", help="Mostrar todas las fichas.")

    p_grade = sub.add_parser("grade", help="Registrar resultado de repaso (pass|fail).")
    p_grade.add_argument("card_id", type=int, help="ID numérico de la ficha.")
    p_grade.add_argument("result", choices=("pass", "fail"), help="Resultado del recuerdo en frío.")

    sub.add_parser("stats", help="Mostrar resumen de fichas por caja Leitner.")

    args = parser.parse_args()
    today = parse_today(args.today)

    if args.command == "add":
        return cmd_add(args, args.store, today)
    if args.command == "due":
        return cmd_due(args, args.store, today)
    if args.command == "grade":
        return cmd_grade(args, args.store, today)
    return cmd_stats(args, args.store, today)


if __name__ == "__main__":
    sys.exit(main())
