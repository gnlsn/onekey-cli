# onekey-cli

> **Zero-dependency, single-key accessibility layer for AI coding agents (Claude Code, OpenAI Codex) and terminal workflows.**
> Built by **Real StickMan (`@0xstickman`)**, paralyzed from the neck down for 20 years and coding every day with a wooden stick in his mouth.

## Why `onekey-cli` Exists

Modern AI coding tools like **Claude Code** and **OpenAI Codex** unlock superpowers for developers. Yet terminal workflows still assume two hands: chorded shortcuts (`Ctrl+Shift+P`, `Alt+B`), repetitive long prompts, and giant output scroll walls.

If you code with a **mouth stick**, a **single finger**, a **head pointer**, or an **assistive switch**, every chorded shortcut is a barrier.

`onekey-cli` removes that friction with **zero external dependencies**:

- **No chorded shortcuts ever:** Only single keys (`1`-`9`), `0` to go back, `q` to quit, and `Enter`.
- **AI Agent Prompt Deck (`ai`):** One key displays (and optionally copies) focused prompts for Claude Code, Codex, and other coding agents (`Explain last error`, `Write unit tests`, `Review git diff`, `Refactor safely`, `Fix failing tests`, `Check accessibility`).
- **Built-in `git` & `dev` Decks:** Everyday read-only checks and test commands bound to a single digit.
- **Scroll-wall protection:** Automatic output truncation (`--max-lines`, default `40`) prevents exhausting scrolling.
- **Zero-dependency Python:** Pure standard library, cross-platform (Windows, macOS, Linux), Python 3.9+.

## Quickstart

Install locally in editable mode (or straight from GitHub):

```bash
pip install -e .
```

Or run directly with no install:

```bash
PYTHONPATH=src python -m onekey_cli
```

### Interactive Single-Key Mode

```bash
onekey
```

Press `1` for AI prompts, `2` for Git, `3` for Dev checks. Press `0` to go back or `q` to quit.

### Scriptable CLI Commands

```bash
# List all decks and bindings
onekey list

# Show only the AI deck
onekey list ai

# Print (and copy to clipboard) prompt #1 for Claude Code / Codex
onekey prompt 1 --copy

# Dry-run or execute a single-key command
onekey run git 1 --dry-run
onekey run dev 3

# Truncate long output cleanly (0 = unlimited)
onekey run git 3 --max-lines 10

# Check local Python, Git, Claude Code, and Codex CLI availability
onekey doctor
```

## Custom Decks & Macros

Create an editable JSON config at `~/.onekey-cli/config.json` (or override via `ONEKEY_CONFIG`):

```bash
onekey init-config
onekey add myrepo 1 "Run tests" "python -m unittest discover -s tests -v"
onekey add ai 7 "Ship PR checklist" "Check tests, docs, and accessibility before opening a PR." --kind prompt
onekey remove myrepo 1
```

Example JSON snippet:

```json
{
  "version": 1,
  "settings": {
    "max_lines": 40
  },
  "decks": {
    "myrepo": {
      "title": "My Project",
      "description": "Custom one-key actions.",
      "items": {
        "1": { "label": "Run tests", "kind": "command", "command": "python -m unittest" }
      }
    }
  }
}
```

## Roadmap

- Direct optional piping into `claude` / `codex` CLI sessions with confirmation prompts
- Optional voice trigger adapter and switch-scanning timing mode
- Companion MCP server (`a11y-stick-mcp`) for automated keyboard & mouth-stick web audits

## Running Tests

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

## Author & License

Created by **GunaL Sen (`@0xstickman`)**, Founder of `@Stick_Dao`.
Licensed under the **MIT License**. See [LICENSE](LICENSE).
