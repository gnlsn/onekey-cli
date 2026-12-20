import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from onekey_cli import __version__
from onekey_cli.cli import main, run_interactive
from onekey_cli.clipboard import copy_text
from onekey_cli.config import (
    DEFAULT_CONFIG,
    add_item,
    get_item,
    init_config,
    list_deck_ids,
    load_config,
    remove_item,
    save_config,
)
from onekey_cli.runner import CommandRunner, truncate_lines


class TestConfig(unittest.TestCase):
    def test_default_decks_present(self):
        cfg = load_config(Path(tempfile.gettempdir()) / "nonexistent-onekey-xyz.json")
        self.assertEqual(list_deck_ids(cfg), ["ai", "git", "dev"])
        self.assertIn("1", cfg["decks"]["ai"]["items"])
        self.assertEqual(cfg["decks"]["ai"]["items"]["1"]["kind"], "prompt")
        self.assertEqual(cfg["decks"]["git"]["items"]["1"]["command"], "git status -sb")

    def test_init_load_save_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "nested" / "config.json"
            created_path, created = init_config(cfg_path)
            self.assertTrue(created)
            self.assertEqual(created_path, cfg_path)
            self.assertTrue(cfg_path.exists())

            # Second call without overwrite does not replace
            _, created_again = init_config(cfg_path, overwrite=False)
            self.assertFalse(created_again)

            loaded = load_config(cfg_path)
            self.assertEqual(loaded["settings"]["max_lines"], DEFAULT_CONFIG["settings"]["max_lines"])

    def test_add_and_remove_custom_item(self):
        cfg = load_config(Path(tempfile.gettempdir()) / "nonexistent-onekey-xyz2.json")
        add_item(cfg, "custom", "1", "Say hi", "echo hello", kind="command")
        item = get_item(cfg, "custom", "1")
        self.assertIsNotNone(item)
        self.assertEqual(item["label"], "Say hi")
        self.assertEqual(item["command"], "echo hello")
        self.assertTrue(remove_item(cfg, "custom", "1"))
        self.assertFalse(remove_item(cfg, "custom", "1"))

    def test_add_prompt_item_and_validation(self):
        cfg = load_config(Path(tempfile.gettempdir()) / "nonexistent-onekey-xyz3.json")
        add_item(cfg, "ai", "9", "Quick summary", "Summarize this file in 3 bullets.", kind="prompt")
        self.assertEqual(get_item(cfg, "ai", "9")["text"], "Summarize this file in 3 bullets.")
        with self.assertRaises(ValueError):
            add_item(cfg, "ai", "x", "Bad", "noop", kind="invalid")

    def test_merge_preserves_defaults(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "config.json"
            save_config(
                {
                    "settings": {"max_lines": 15},
                    "decks": {
                        "extra": {
                            "title": "Extra Deck",
                            "items": {"1": {"label": "Ping", "kind": "command", "command": "echo pong"}},
                        }
                    },
                },
                cfg_path,
            )
            merged = load_config(cfg_path)
            self.assertEqual(merged["settings"]["max_lines"], 15)
            self.assertIn("ai", merged["decks"])
            self.assertIn("extra", merged["decks"])


class TestRunnerAndClipboard(unittest.TestCase):
    def test_truncate_lines_behavior(self):
        text = "\n".join(f"line {i}" for i in range(10))
        out, truncated, omitted = truncate_lines(text, 4)
        self.assertTrue(truncated)
        self.assertEqual(omitted, 6)
        self.assertIn("line 0", out)
        self.assertIn("6 more lines omitted", out)

        raw, truncated2, omitted2 = truncate_lines(text, 0)
        self.assertFalse(truncated2)
        self.assertEqual(omitted2, 0)
        self.assertEqual(raw, text)

    def test_runner_dry_run_records_history(self):
        runner = CommandRunner(max_lines=10)
        res = runner.run("git status -sb", dry_run=True)
        self.assertTrue(res.dry_run)
        self.assertEqual(res.exit_code, 0)
        self.assertIn("git status -sb", res.output)
        self.assertEqual(len(runner.history), 1)

    def test_runner_real_command_and_truncation(self):
        runner = CommandRunner(max_lines=3)
        cmd = f'"{sys.executable}" -c "print(\'\\n\'.join(str(i) for i in range(8)))"'
        res = runner.run(cmd)
        self.assertEqual(res.exit_code, 0)
        self.assertTrue(res.truncated)
        self.assertEqual(res.omitted_lines, 5)

    def test_copy_text_never_raises(self):
        ok, msg = copy_text("onekey-cli clipboard check")
        self.assertIsInstance(ok, bool)
        self.assertIsInstance(msg, str)
        self.assertTrue(len(msg) > 0)


class TestCLI(unittest.TestCase):
    def _run_cli(self, argv, env_config=None):
        buf = io.StringIO()
        old = os.environ.get("ONEKEY_CONFIG")
        try:
            if env_config is not None:
                os.environ["ONEKEY_CONFIG"] = str(env_config)
            with redirect_stdout(buf):
                rc = main(argv)
            return rc, buf.getvalue()
        finally:
            if old is None:
                os.environ.pop("ONEKEY_CONFIG", None)
            else:
                os.environ["ONEKEY_CONFIG"] = old

    def test_version_flag(self):
        buf = io.StringIO()
        with self.assertRaises(SystemExit) as ctx:
            with redirect_stdout(buf):
                main(["--version"])
        self.assertEqual(ctx.exception.code, 0)
        self.assertIn(__version__, buf.getvalue())

    def test_list_all_and_single_deck(self):
        rc, out = self._run_cli(["list"])
        self.assertEqual(rc, 0)
        self.assertIn("AI:", out)
        self.assertIn("GIT:", out)
        self.assertIn("DEV:", out)

        rc2, out2 = self._run_cli(["list", "git"])
        self.assertEqual(rc2, 0)
        self.assertIn("git status -sb", out2)
        self.assertNotIn("Explain last error", out2)

    def test_run_dry_run_and_prompt(self):
        rc, out = self._run_cli(["run", "git", "1", "--dry-run"])
        self.assertEqual(rc, 0)
        self.assertIn("[DRY-RUN]", out)
        self.assertIn("git status -sb", out)

        rc2, out2 = self._run_cli(["prompt", "1"])
        self.assertEqual(rc2, 0)
        self.assertIn("root cause", out2.lower())

    def test_init_add_remove_via_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "onekey.json"
            rc, out = self._run_cli(["init-config"], env_config=cfg)
            self.assertEqual(rc, 0)
            self.assertTrue(cfg.exists())
            self.assertIn("Created config file", out)

            rc_add, _ = self._run_cli(
                ["add", "custom", "1", "Hello", "echo hi", "--kind", "command"],
                env_config=cfg,
            )
            self.assertEqual(rc_add, 0)

            rc_run, out_run = self._run_cli(["run", "custom", "1", "--dry-run"], env_config=cfg)
            self.assertEqual(rc_run, 0)
            self.assertIn("echo hi", out_run)

            rc_rm, _ = self._run_cli(["remove", "custom", "1"], env_config=cfg)
            self.assertEqual(rc_rm, 0)

    def test_doctor_command(self):
        rc, out = self._run_cli(["doctor"])
        self.assertEqual(rc, 0)
        self.assertIn("Environment checks:", out)
        self.assertIn("python", out.lower())

    def test_interactive_single_key_flow(self):
        cfg = load_config(Path(tempfile.gettempdir()) / "nonexistent-onekey-xyz4.json")
        answers = iter(["1", "1", "0", "q"])
        lines = []
        rc = run_interactive(cfg, input_fn=lambda _prompt: next(answers), output_fn=lines.append)
        self.assertEqual(rc, 0)
        joined = "\n".join(lines)
        self.assertIn("Single-key mode", joined)
        self.assertIn("PROMPT: Explain last error", joined)


if __name__ == "__main__":
    unittest.main()
