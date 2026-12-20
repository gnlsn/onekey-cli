"""Default single-key decks and JSON configuration management for onekey-cli."""

import copy
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

DEFAULT_CONFIG: Dict[str, Any] = {
    "version": 1,
    "settings": {
        "max_lines": 40,
        "confirm_destructive": True,
    },
    "decks": {
        "ai": {
            "title": "AI Coding Agents (Claude Code / Codex)",
            "description": "Single-key prompts and checks without chorded shortcuts.",
            "items": {
                "1": {
                    "label": "Explain last error",
                    "kind": "prompt",
                    "text": (
                        "Explain the most recent error in plain language, list the "
                        "exact root cause, and propose the smallest safe fix."
                    ),
                },
                "2": {
                    "label": "Write unit tests",
                    "kind": "prompt",
                    "text": (
                        "Write focused unit tests covering happy paths, edge cases, "
                        "and error handling for the files we just changed."
                    ),
                },
                "3": {
                    "label": "Review git diff",
                    "kind": "prompt",
                    "text": (
                        "Review my current git diff for bugs, regressions, security "
                        "issues, and unnecessary complexity. Be concise."
                    ),
                },
                "4": {
                    "label": "Refactor safely",
                    "kind": "prompt",
                    "text": (
                        "Refactor this code for readability without changing behavior. "
                        "Keep edits minimal and verify with existing tests."
                    ),
                },
                "5": {
                    "label": "Fix failing tests",
                    "kind": "prompt",
                    "text": (
                        "Run the test suite, identify why tests fail, fix the root "
                        "cause, and re-run tests until all pass."
                    ),
                },
                "6": {
                    "label": "Check accessibility",
                    "kind": "prompt",
                    "text": (
                        "Audit this UI or CLI for keyboard-only, single-key, and "
                        "mouth-stick accessibility: focus order, target sizes, "
                        "chorded shortcuts, and clear text labels."
                    ),
                },
            },
        },
        "git": {
            "title": "Git Essentials",
            "description": "Everyday repository checks with a single keypress.",
            "items": {
                "1": {
                    "label": "Status (short)",
                    "kind": "command",
                    "command": "git status -sb",
                },
                "2": {
                    "label": "Diff summary",
                    "kind": "command",
                    "command": "git diff --stat",
                },
                "3": {
                    "label": "Last 5 commits",
                    "kind": "command",
                    "command": "git log -n 5 --oneline",
                },
                "4": {
                    "label": "List branches",
                    "kind": "command",
                    "command": "git branch -a",
                },
            },
        },
        "dev": {
            "title": "Developer Quick Checks",
            "description": "Common read-only checks and test commands.",
            "items": {
                "1": {
                    "label": "Run unittest suite",
                    "kind": "command",
                    "command": "python -m unittest",
                },
                "2": {
                    "label": "Run pytest (quiet)",
                    "kind": "command",
                    "command": "pytest -q",
                },
                "3": {
                    "label": "Python version",
                    "kind": "command",
                    "command": "python --version",
                },
                "4": {
                    "label": "List current directory",
                    "kind": "command",
                    "command": "dir" if os.name == "nt" else "ls -la",
                },
            },
        },
    },
}


def get_config_path() -> Path:
    """Return the active config file path (respecting ONEKEY_CONFIG env var)."""
    env_path = os.environ.get("ONEKEY_CONFIG", "").strip()
    if env_path:
        return Path(env_path).expanduser()
    return Path.home() / ".onekey-cli" / "config.json"


def _merge_defaults(user_cfg: Dict[str, Any]) -> Dict[str, Any]:
    merged = copy.deepcopy(DEFAULT_CONFIG)
    if isinstance(user_cfg.get("settings"), dict):
        merged["settings"].update(user_cfg["settings"])
    user_decks = user_cfg.get("decks")
    if isinstance(user_decks, dict):
        for deck_id, deck_data in user_decks.items():
            if not isinstance(deck_data, dict):
                continue
            if deck_id not in merged["decks"]:
                merged["decks"][deck_id] = {
                    "title": deck_data.get("title", deck_id),
                    "description": deck_data.get("description", ""),
                    "items": {},
                }
            else:
                if "title" in deck_data:
                    merged["decks"][deck_id]["title"] = deck_data["title"]
                if "description" in deck_data:
                    merged["decks"][deck_id]["description"] = deck_data["description"]
            items = deck_data.get("items")
            if isinstance(items, dict):
                merged["decks"][deck_id]["items"].update(copy.deepcopy(items))
    return merged


def load_config(path: Optional[Path] = None) -> Dict[str, Any]:
    """Load configuration merged over built-in defaults."""
    cfg_path = Path(path) if path else get_config_path()
    if not cfg_path.exists():
        return copy.deepcopy(DEFAULT_CONFIG)
    with cfg_path.open("r", encoding="utf-8") as fh:
        raw = json.load(fh)
    if not isinstance(raw, dict):
        raise ValueError(f"Config file must contain a JSON object: {cfg_path}")
    return _merge_defaults(raw)


def save_config(cfg: Dict[str, Any], path: Optional[Path] = None) -> Path:
    """Persist configuration JSON cleanly to disk."""
    cfg_path = Path(path) if path else get_config_path()
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    with cfg_path.open("w", encoding="utf-8") as fh:
        json.dump(cfg, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    return cfg_path


def init_config(path: Optional[Path] = None, overwrite: bool = False) -> Tuple[Path, bool]:
    """Write the default config file if absent (or when overwrite=True)."""
    cfg_path = Path(path) if path else get_config_path()
    if cfg_path.exists() and not overwrite:
        return cfg_path, False
    save_config(DEFAULT_CONFIG, cfg_path)
    return cfg_path, True


def add_item(
    cfg: Dict[str, Any],
    deck_id: str,
    key: str,
    label: str,
    value: str,
    kind: str = "command",
    deck_title: Optional[str] = None,
) -> Dict[str, Any]:
    """Add or replace a single-key macro in `cfg` and return the updated config."""
    key_str = str(key).strip()
    if not deck_id.strip():
        raise ValueError("Deck id cannot be empty.")
    if not key_str:
        raise ValueError("Key cannot be empty.")
    if kind not in ("command", "prompt"):
        raise ValueError(f"Unsupported item kind '{kind}'. Use 'command' or 'prompt'.")

    decks = cfg.setdefault("decks", {})
    if deck_id not in decks:
        decks[deck_id] = {
            "title": deck_title or deck_id.title(),
            "description": "Custom single-key deck.",
            "items": {},
        }
    entry: Dict[str, str] = {"label": label.strip(), "kind": kind}
    if kind == "command":
        entry["command"] = value
    else:
        entry["text"] = value
    decks[deck_id].setdefault("items", {})[key_str] = entry
    return cfg


def remove_item(cfg: Dict[str, Any], deck_id: str, key: str) -> bool:
    """Remove a single-key macro from a deck. Returns True if an item was removed."""
    items = cfg.get("decks", {}).get(deck_id, {}).get("items", {})
    if str(key) in items:
        del items[str(key)]
        return True
    return False


def get_item(cfg: Dict[str, Any], deck_id: str, key: str) -> Optional[Dict[str, Any]]:
    """Lookup a single-key entry inside a deck."""
    return cfg.get("decks", {}).get(deck_id, {}).get("items", {}).get(str(key))


def list_deck_ids(cfg: Dict[str, Any]) -> List[str]:
    """Return available deck identifiers in order."""
    return list(cfg.get("decks", {}).keys())
