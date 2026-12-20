"""Command-line and single-key interactive interface for onekey-cli."""

import argparse
import shutil
import sys
from typing import Callable, List, Optional

from . import __version__
from .clipboard import copy_text
from .config import (
    add_item,
    get_config_path,
    get_item,
    init_config,
    list_deck_ids,
    load_config,
    remove_item,
    save_config,
)
from .runner import CommandRunner


def _detect_agent_tools():
    checks = [
        ("python", sys.executable),
        ("git", shutil.which("git")),
        ("claude", shutil.which("claude")),
        ("codex", shutil.which("codex")),
        ("pytest", shutil.which("pytest")),
    ]
    return checks


def _print_deck(cfg, deck_id: str) -> None:
    deck = cfg["decks"][deck_id]
    print(f"\n== {deck_id.upper()}: {deck.get('title', deck_id)} ==")
    if deck.get("description"):
        print(f"   {deck['description']}")
    items = deck.get("items", {})
    if not items:
        print("   (empty deck)")
        return
    for key in sorted(items.keys()):
        item = items[key]
        kind = item.get("kind", "command")
        tag = "PROMPT" if kind == "prompt" else "CMD"
        preview = item.get("command") if kind == "command" else item.get("text", "")
        if len(preview) > 58:
            preview = preview[:55] + "..."
        print(f"   [{key}] {item.get('label', key):<24} ({tag})  {preview}")


def run_interactive(
    cfg,
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], None] = print,
) -> int:
    """Single-key interactive menu requiring zero chorded shortcuts (no Ctrl/Alt)."""
    runner = CommandRunner(max_lines=int(cfg.get("settings", {}).get("max_lines", 40)))
    deck_ids = list_deck_ids(cfg)

    output_fn("onekey-cli  |  Single-key mode (no Ctrl/Alt shortcuts needed)")
    output_fn("Type a number and press Enter. Press 0 to go back, q to quit.")

    while True:
        output_fn("\nDecks:")
        for idx, did in enumerate(deck_ids, start=1):
            title = cfg["decks"][did].get("title", did)
            output_fn(f"  [{idx}] {did:<8} {title}")
        output_fn("  [q] Quit")

        try:
            choice = input_fn("\nSelect deck > ").strip().lower()
        except EOFError:
            return 0
        if choice in ("q", "quit", "exit"):
            return 0
        if not choice.isdigit() or not (1 <= int(choice) <= len(deck_ids)):
            output_fn("Please enter a valid deck number or 'q'.")
            continue

        deck_id = deck_ids[int(choice) - 1]
        while True:
            _print_deck(cfg, deck_id)
            output_fn("   [0] Back    [q] Quit")
            try:
                key = input_fn(f"\n[{deck_id}] Key > ").strip().lower()
            except EOFError:
                return 0
            if key in ("q", "quit", "exit"):
                return 0
            if key == "0":
                break
            item = get_item(cfg, deck_id, key)
            if not item:
                output_fn(f"No action bound to key '{key}'.")
                continue
            if item.get("kind") == "prompt":
                txt = item.get("text", "")
                output_fn(f"\n--- PROMPT: {item.get('label', key)} ---\n{txt}\n")
                _, msg = copy_text(txt)
                output_fn(msg)
            else:
                res = runner.run(item.get("command", ""))
                if res.output:
                    output_fn(f"\n{res.output}")
                output_fn(f"\n[Exit code: {res.exit_code}]")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="onekey",
        description=(
            "Single-key accessibility layer for AI coding agents (Claude Code, Codex) "
            "and terminal workflows. Built for mouth-stick, single-finger, and switch users."
        ),
    )
    parser.add_argument("--version", action="version", version=f"onekey-cli {__version__}")
    sub = parser.add_subparsers(dest="subcommand")

    p_list = sub.add_parser("list", help="List available decks and single-key bindings.")
    p_list.add_argument("deck", nargs="?", help="Optional deck id to show (e.g. ai, git, dev).")

    p_run = sub.add_parser("run", help="Run a command or print a prompt bound to <deck> <key>.")
    p_run.add_argument("deck", help="Deck id (e.g. git, dev, ai).")
    p_run.add_argument("key", help="Single-key binding (e.g. 1, 2, 3).")
    p_run.add_argument("--dry-run", action="store_true", help="Print the command without executing it.")
    p_run.add_argument(
        "--max-lines",
        type=int,
        default=None,
        help="Truncate output after N lines (0 = unlimited).",
    )
    p_run.add_argument("--copy", action="store_true", help="Copy prompt items to clipboard.")

    p_prompt = sub.add_parser("prompt", help="Display (and optionally copy) an AI prompt from the 'ai' deck.")
    p_prompt.add_argument("key", help="Prompt key in the 'ai' deck (e.g. 1..6).")
    p_prompt.add_argument("--copy", action="store_true", help="Copy prompt text to clipboard.")

    p_add = sub.add_parser("add", help="Add or update a single-key macro in your config.")
    p_add.add_argument("deck", help="Deck id (created if new).")
    p_add.add_argument("key", help="Single-key binding.")
    p_add.add_argument("label", help="Short human-readable label.")
    p_add.add_argument("value", help="Shell command or prompt text.")
    p_add.add_argument("--kind", choices=["command", "prompt"], default="command", help="Macro type.")

    p_rm = sub.add_parser("remove", help="Remove a single-key macro from your config.")
    p_rm.add_argument("deck", help="Deck id.")
    p_rm.add_argument("key", help="Key binding to remove.")

    sub.add_parser("doctor", help="Check Python, Git, AI agent CLIs, and config status.")

    p_init = sub.add_parser("init-config", help="Write the default editable JSON config file.")
    p_init.add_argument("--overwrite", action="store_true", help="Overwrite an existing config file.")

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    cfg = load_config()

    if args.subcommand is None:
        return run_interactive(cfg)

    if args.subcommand == "list":
        if args.deck:
            if args.deck not in cfg["decks"]:
                print(f"Error: unknown deck '{args.deck}'. Available: {', '.join(list_deck_ids(cfg))}", file=sys.stderr)
                return 2
            _print_deck(cfg, args.deck)
        else:
            for did in list_deck_ids(cfg):
                _print_deck(cfg, did)
        return 0

    if args.subcommand == "run":
        if args.deck not in cfg["decks"]:
            print(f"Error: unknown deck '{args.deck}'.", file=sys.stderr)
            return 2
        item = get_item(cfg, args.deck, args.key)
        if not item:
            print(f"Error: key '{args.key}' not found in deck '{args.deck}'.", file=sys.stderr)
            return 2
        if item.get("kind") == "prompt":
            text = item.get("text", "")
            print(text)
            if args.copy:
                _, msg = copy_text(text)
                print(msg)
            return 0
        default_max = int(cfg.get("settings", {}).get("max_lines", 40))
        runner = CommandRunner(max_lines=default_max)
        res = runner.run(item.get("command", ""), dry_run=args.dry_run, max_lines=args.max_lines)
        if res.output:
            print(res.output)
        return res.exit_code

    if args.subcommand == "prompt":
        item = get_item(cfg, "ai", args.key)
        if not item:
            print(f"Error: AI prompt key '{args.key}' not found.", file=sys.stderr)
            return 2
        text = item.get("text", "")
        print(text)
        if args.copy:
            _, msg = copy_text(text)
            print(msg)
        return 0

    if args.subcommand == "add":
        add_item(cfg, args.deck, args.key, args.label, args.value, kind=args.kind)
        saved = save_config(cfg)
        print(f"Saved [{args.deck}:{args.key}] '{args.label}' to {saved}")
        return 0

    if args.subcommand == "remove":
        if not remove_item(cfg, args.deck, args.key):
            print(f"Error: key '{args.key}' not found in deck '{args.deck}'.", file=sys.stderr)
            return 2
        saved = save_config(cfg)
        print(f"Removed [{args.deck}:{args.key}] from {saved}")
        return 0

    if args.subcommand == "doctor":
        cfg_path = get_config_path()
        print(f"onekey-cli {__version__}")
        print(f"Config path : {cfg_path} ({'exists' if cfg_path.exists() else 'using built-in defaults'})")
        print(f"Decks loaded: {', '.join(list_deck_ids(cfg))}")
        print("\nEnvironment checks:")
        for name, loc in _detect_agent_tools():
            status = f"OK ({loc})" if loc else "not found (optional)"
            print(f"  {name:<8}: {status}")
        return 0

    if args.subcommand == "init-config":
        cfg_path, created = init_config(overwrite=args.overwrite)
        if created:
            print(f"Created config file at {cfg_path}")
        else:
            print(f"Config already exists at {cfg_path} (use --overwrite to reset).")
        return 0

    parser.print_help()
    return 1
