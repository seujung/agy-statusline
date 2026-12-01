import glob
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest


REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS_DIR = os.path.join(REPO_DIR, "scripts")
STATUSLINE_PY = os.path.join(SCRIPTS_DIR, "statusline.py")
INSTALL_PY = os.path.join(SCRIPTS_DIR, "install.py")

sys.path.insert(0, SCRIPTS_DIR)
import install  # noqa: E402
import statusline  # noqa: E402


class TestStatusline(unittest.TestCase):
    def test_exact_user_example_output(self):
        payload = {
            "model": {"display_name": "Orchestrator (Neon)"},
            "context_window": {
                "used_percentage": 0,
                "total_input_tokens": 0,
                "context_window_size": 1048576,
            },
            "quota": {
                "gemini-5h": {"remaining_fraction": 0.99, "reset_in_seconds": 17760},
                "3p-5h": {"remaining_fraction": 1.0, "reset_in_seconds": 18000},
                "gemini-weekly": {"remaining_fraction": 0.79, "reset_in_seconds": 259200},
                "3p-weekly": {"remaining_fraction": 1.0, "reset_in_seconds": 604800},
            },
        }
        expected = (
            "🤖 Orchestrator (Neon)  │  🧠 ctx 0% (0/1M)  │  "
            "⏱ 5h Gemini 1% (4h56m)  │  ⏱ 5h 3p 0%  │  "
            "📅 7d Gemini 21% (3d0h)  │  📅 7d 3p 0%"
        )
        self.assertEqual(statusline.format_statusline(payload, env={}), expected)

    def test_real_last_payload_schema(self):
        payload = {
            "model": {
                "id": "Gemini 4 Neon (High)",
                "display_name": "Gemini 4 Neon (High)",
                "effort": "high",
            },
            "context_window": {
                "total_input_tokens": 91002,
                "total_output_tokens": 29801,
                "context_window_size": 1048576,
                "used_percentage": 8.678627014160156,
            },
            "quota": {
                "3p-5h": {"remaining_fraction": 1, "reset_in_seconds": 17999},
                "3p-weekly": {"remaining_fraction": 1, "reset_in_seconds": 604799},
                "gemini-5h": {"remaining_fraction": 0.8702303, "reset_in_seconds": 16825},
                "gemini-weekly": {"remaining_fraction": 0.77605474, "reset_in_seconds": 585625},
            },
        }
        expected = (
            "🤖 Gemini 4 Neon (High)  │  🧠 ctx 9% (91k/1M)  │  "
            "⏱ 5h Gemini 13% (4h40m)  │  ⏱ 5h 3p 0%  │  "
            "📅 7d Gemini 22% (6d18h)  │  📅 7d 3p 0%"
        )
        self.assertEqual(statusline.format_statusline(payload, env={}), expected)

    def test_env_customization_options(self):
        payload = {
            "model": {"id": "Gemini 4 Neon (High)", "display_name": "Gemini 4 Neon (High)"},
            "context_window": {"used_percentage": 12, "context_window_size": 1048576},
            "quota": {
                "gemini-5h": {"remaining_fraction": 0.9, "reset_in_seconds": 3600},
                "3p-5h": {"remaining_fraction": 1.0, "reset_in_seconds": 18000},
                "gemini-weekly": {"remaining_fraction": 0.8, "reset_in_seconds": 86400},
                "3p-weekly": {"remaining_fraction": 1.0, "reset_in_seconds": 604800},
            },
        }

        remaining_out = statusline.format_statusline(
            payload, env={"AGY_STATUSLINE_QUOTA_MODE": "remaining"}
        )
        self.assertIn("⏱ 5h Gemini 90% (1h0m)", remaining_out)
        self.assertIn("⏱ 5h 3p 100% (5h0m)", remaining_out)

        auto_short_out = statusline.format_statusline(
            payload,
            env={
                "AGY_STATUSLINE_POOLS": "auto",
                "AGY_STATUSLINE_SHORT_MODEL": "1",
            },
        )
        self.assertEqual(
            auto_short_out,
            "🤖 Gemini 4 Neon(H)  │  🧠 ctx 12% (126k/1M)  │  "
            "⏱ 5h Gemini 10% (1h0m)  │  📅 7d Gemini 20% (1d0h)",
        )

        show_zero_reset = statusline.format_statusline(
            payload, env={"AGY_STATUSLINE_HIDE_RESET_AT_ZERO": "0"}
        )
        self.assertIn("⏱ 5h 3p 0% (5h0m)", show_zero_reset)
        self.assertIn("📅 7d 3p 0% (7d0h)", show_zero_reset)

    def test_rate_limits_fallback_and_invalid_stdin(self):
        now = time.time()
        payload = {
            "model": {"display_name": "Orchestrator (Neon)"},
            "context_window": {"used_percentage": 0, "context_window_size": 0},
            "rate_limits": {
                "five_hour": {"used_percentage": 5, "resets_at": now + 3660},
                "seven_day": {"used_percentage": 0, "resets_at": now + 86400},
            },
        }
        out = statusline.format_statusline(payload, env={})
        self.assertIn("🧠 ctx 0%", out)
        self.assertIn("⏱ 5h 5% (1h", out)
        self.assertIn("📅 7d 0%", out)
        self.assertNotIn("📅 7d 0% (", out)

        for bad_input in ("", "   ", "{not json"):
            proc = subprocess.run(
                [sys.executable, STATUSLINE_PY],
                input=bad_input,
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0)
            self.assertEqual(proc.stdout, "")
            self.assertEqual(proc.stderr, "")


class TestInstall(unittest.TestCase):
    def test_dry_run_makes_no_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            settings_path = os.path.join(tmp, "settings.json")
            install_dir = os.path.join(tmp, "bin")
            rc = install.main(
                ["--settings-path", settings_path, "--install-dir", install_dir, "--dry-run"]
            )
            self.assertEqual(rc, 0)
            self.assertFalse(os.path.exists(settings_path))
            self.assertFalse(os.path.exists(install_dir))

    def test_install_backup_preserves_keys_and_uninstall(self):
        with tempfile.TemporaryDirectory() as tmp:
            settings_path = os.path.join(tmp, "settings.json")
            install_dir = os.path.join(tmp, "installed")
            with open(settings_path, "w", encoding="utf-8") as f:
                json.dump({"theme": "dark", "existing": 123}, f)

            rc = install.main(
                ["--settings-path", settings_path, "--install-dir", install_dir]
            )
            self.assertEqual(rc, 0)

            copied_script = os.path.join(install_dir, "statusline.py")
            self.assertTrue(os.path.exists(copied_script))
            backups = glob.glob(settings_path + ".bak.*")
            self.assertEqual(len(backups), 1)

            with open(settings_path, "r", encoding="utf-8") as f:
                updated = json.load(f)
            self.assertEqual(updated["theme"], "dark")
            self.assertEqual(updated["existing"], 123)
            self.assertEqual(
                updated["statusLine"],
                {
                    "type": "command",
                    "command": f"python3 {os.path.abspath(copied_script)}",
                    "enabled": True,
                    "stack_with_default": False,
                },
            )

            rc_un = install.main(["--settings-path", settings_path, "--uninstall"])
            self.assertEqual(rc_un, 0)
            with open(settings_path, "r", encoding="utf-8") as f:
                after_un = json.load(f)
            self.assertNotIn("statusLine", after_un)
            self.assertEqual(after_un["theme"], "dark")

    def test_in_place_install(self):
        with tempfile.TemporaryDirectory() as tmp:
            settings_path = os.path.join(tmp, "settings.json")
            install_dir = os.path.join(tmp, "unused")
            rc = install.main(
                [
                    "--settings-path",
                    settings_path,
                    "--install-dir",
                    install_dir,
                    "--in-place",
                    "--stack",
                ]
            )
            self.assertEqual(rc, 0)
            self.assertFalse(os.path.exists(install_dir))
            with open(settings_path, "r", encoding="utf-8") as f:
                updated = json.load(f)
            self.assertEqual(
                updated["statusLine"]["command"],
                f"python3 {os.path.abspath(STATUSLINE_PY)}",
            )
            self.assertTrue(updated["statusLine"]["stack_with_default"])


if __name__ == "__main__":
    unittest.main()
