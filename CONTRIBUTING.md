# Contributing to onekey-cli

Thank you for helping make AI coding tools and terminals accessible to everyone!

## Principles

1. **Zero mandatory dependencies:** Keep the core strictly on the Python standard library so anyone can install and trust it instantly.
2. **Never require chorded shortcuts:** Every interactive flow must work cleanly with single keys (`1`-`9`, `0`, `q`, `Enter`).
3. **Cross-platform:** Avoid OS-only assumptions without safe fallbacks (Windows, macOS, Linux).

## Running Tests Locally

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

## Ideas Welcome

- Accessible prompt presets for Codex, Claude Code, and open-source maintenance
- Better cross-platform clipboard or TTS feedback helpers (optional extras only)
- Documentation translations and assistive hardware setup guides
