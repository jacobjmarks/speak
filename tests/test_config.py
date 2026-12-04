import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from speak import config


class ConfigTest(unittest.TestCase):
    """Settings retain defaults, migrate old keys, and round-trip through disk."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.settings_file = self.root / "settings.json"
        self.paths = patch.multiple(config, APP_DIR=self.root, SETTINGS_FILE=self.settings_file)
        self.paths.start()
        self.addCleanup(self.paths.stop)

    def test_loads_defaults_and_migrates_legacy_settings(self):
        self.settings_file.write_text(
            '{"cleanup_enabled": false, "hold_to_talk": false, "check_updates": true, '
            '"live_preview": false}',
            encoding="utf-8",
        )

        settings = config.load_settings()

        self.assertEqual("off", settings["tidy"])
        self.assertEqual("toggle", settings["shortcut_mode"])
        self.assertEqual("auto", settings["updates"])
        self.assertEqual("off", settings["live_preview"])
        self.assertNotIn("cleanup_enabled", settings)

        self.settings_file.write_text('{"tidy": "balanced"}', encoding="utf-8")
        self.assertEqual("auto", config.load_settings()["tidy"])

    def test_onboarding_done_flag_defaults_and_explicit_values(self):
        # Fresh install (no settings file) should have onboarding_done = False
        self.assertFalse(config.load_settings()["onboarding_done"])

        # Existing settings without onboarding_done should also have onboarding_done = False
        self.settings_file.write_text('{"tidy": "fast"}', encoding="utf-8")
        self.assertFalse(config.load_settings()["onboarding_done"])

        # Explicitly setting onboarding_done = false should still be respected
        self.settings_file.write_text('{"onboarding_done": false}', encoding="utf-8")
        self.assertFalse(config.load_settings()["onboarding_done"])

        # Explicitly setting onboarding_done = true should skip onboarding
        self.settings_file.write_text('{"onboarding_done": true}', encoding="utf-8")
        self.assertTrue(config.load_settings()["onboarding_done"])

    def test_invalid_json_falls_back_to_defaults_skips_setup_and_save_round_trips(self):
        self.settings_file.write_text("{", encoding="utf-8")
        settings, problem = config.read_settings()
        self.assertEqual({**config.DEFAULTS, "onboarding_done": True}, settings)
        self.assertEqual(config.DAMAGED, problem)

        settings = {**config.DEFAULTS, "hotkey": "ctrl+space"}
        config.save_settings(settings)

        self.assertEqual((settings, None), config.read_settings())

    def test_damaged_settings_are_kept_as_a_backup(self):
        self.settings_file.write_text('{"hotkey": "ctrl+space"', encoding="utf-8")

        config.save_settings(config.load_settings())

        backup = self.settings_file.with_name("settings.json.bak")
        self.assertEqual('{"hotkey": "ctrl+space"', backup.read_text(encoding="utf-8"))

    def test_a_read_that_fails_then_recovers_returns_the_real_settings(self):
        self.settings_file.write_text('{"hotkey": "f9", "onboarding_done": true}', encoding="utf-8")
        real_read = Path.read_text
        failures = [PermissionError("locked"), PermissionError("locked")]

        def flaky(path, *args, **kwargs):
            if path == self.settings_file and failures:
                raise failures.pop()
            return real_read(path, *args, **kwargs)

        with patch.object(Path, "read_text", flaky), patch("speak.config.time.sleep") as sleep:
            settings, problem = config.read_settings()

        self.assertEqual(("f9", True, None), (settings["hotkey"], settings["onboarding_done"], problem))
        self.assertEqual(2, sleep.call_count)

    def test_a_read_that_keeps_failing_is_reported_and_skips_setup(self):
        self.settings_file.write_text('{"hotkey": "f9"}', encoding="utf-8")

        with patch.object(Path, "read_text", side_effect=PermissionError("locked")), \
                patch("speak.config.time.sleep"):
            settings, problem = config.read_settings()

        self.assertEqual((config.UNREADABLE, True, config.DEFAULTS["hotkey"]),
                         (problem, settings["onboarding_done"], settings["hotkey"]))
        self.assertEqual('{"hotkey": "f9"}', self.settings_file.read_text(encoding="utf-8"))

    def test_a_save_that_fails_then_recovers_is_written(self):
        real_replace = config.os.replace
        failures = [PermissionError("locked")]

        def flaky(src, dst):
            if failures:
                raise failures.pop()
            real_replace(src, dst)

        with patch("speak.config.os.replace", flaky), patch("speak.config.time.sleep"):
            config.save_settings({**config.DEFAULTS, "hotkey": "f9"})

        self.assertEqual("f9", config.load_settings()["hotkey"])

    def test_a_save_that_keeps_failing_raises_and_keeps_previous_settings_file(self):
        config.save_settings({**config.DEFAULTS, "hotkey": "ctrl+space"})

        with patch("speak.config.os.replace", side_effect=OSError("disk full")), \
                patch("speak.config.time.sleep"):
            with self.assertRaises(OSError):
                config.save_settings({**config.DEFAULTS, "hotkey": "f9"})

        self.assertEqual("ctrl+space", config.load_settings()["hotkey"])

    def test_old_advanced_switch_opens_every_more_options_section_once(self):
        for stored, expected in (({"advanced_settings": True}, list(config.ADVANCED_SECTIONS)),
                                 ({"advanced_settings": False}, []),
                                 ({"advanced_settings": True, "expanded_sections": []}, []),
                                 ({"expanded_sections": ["gone", 3, "typing"]}, ["typing"]),
                                 ({"expanded_sections": "typing"}, [])):
            with self.subTest(stored=stored):
                self.settings_file.write_text(json.dumps(stored), encoding="utf-8")

                settings = config.load_settings()

                self.assertEqual(expected, settings["expanded_sections"])
                self.assertNotIn("advanced_settings", settings)

    def test_unknown_language_selection_falls_back_to_automatic_detection(self):
        for value in ("xx", ["en"], None):
            with self.subTest(value=value):
                self.settings_file.write_text(
                    json.dumps({"language": value}),
                    encoding="utf-8",
                )
                self.assertEqual("auto", config.load_settings()["language"])

    def test_malformed_stored_values_fall_back_to_defaults(self):
        for content in ("[]", "null", '"text"', '{"model": ["x"], "cleanup_model": {"a": 1}}'):
            with self.subTest(content=content):
                self.settings_file.write_text(content, encoding="utf-8")
                settings = config.load_settings()
                self.assertEqual(config.DEFAULTS["model"], settings["model"])
                self.assertEqual("auto", settings["cleanup_model"])


if __name__ == "__main__":
    unittest.main()
