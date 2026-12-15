import builtins
import importlib.util
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch


MODULE_PATH = Path(__file__).resolve().parents[1] / "src" / "FileIO" / "f_io.py"
SPEC = importlib.util.spec_from_file_location("pytunes_f_io_test", MODULE_PATH)
f_io = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(f_io)


class SettingsIOTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.settings_path = Path(self.temp_dir.name) / "settings.json"
        self.original_filename = f_io.Handler.filename
        self.original_encryption_setting = f_io.ENABLE_SETTINGS_ENCRYPTION
        f_io.Handler.filename = self.settings_path
        f_io.ENABLE_SETTINGS_ENCRYPTION = False

    def tearDown(self):
        f_io.Handler.filename = self.original_filename
        f_io.ENABLE_SETTINGS_ENCRYPTION = self.original_encryption_setting
        self.temp_dir.cleanup()

    def test_plaintext_mode_does_not_import_crypto_or_keyring(self):
        original_import = builtins.__import__

        def forbid_encryption_dependencies(name, *args, **kwargs):
            if name == "keyring" or name == "cryptography" or name.startswith("cryptography."):
                raise AssertionError(f"Unexpected encryption dependency import: {name}")
            return original_import(name, *args, **kwargs)

        settings = {"theme": "Light"}
        with patch("builtins.__import__", side_effect=forbid_encryption_dependencies):
            self.assertTrue(f_io.Write().write(settings))
            self.assertEqual(f_io.Read().read(), settings)
            self.assertEqual(self.settings_path.read_text(encoding="utf-8"), json.dumps(settings))

            self.settings_path.unlink()
            self.assertEqual(f_io.Read().read(), f_io.DEFAULT_SETTINGS)
            self.assertEqual(
                json.loads(self.settings_path.read_text(encoding="utf-8")),
                f_io.DEFAULT_SETTINGS,
            )

    def test_encryption_is_opt_in_and_encrypted_input_is_preserved_when_disabled(self):
        keyring_store = {}
        fake_keyring = types.ModuleType("keyring")
        fake_keyring.get_password = lambda service, username: keyring_store.get((service, username))
        fake_keyring.set_password = lambda service, username, value: keyring_store.__setitem__(
            (service, username), value
        )

        settings = {"theme": "Encrypted"}
        with patch.dict(sys.modules, {"keyring": fake_keyring}):
            f_io.ENABLE_SETTINGS_ENCRYPTION = True
            self.assertTrue(f_io.Write().write(settings))
            encrypted_contents = self.settings_path.read_bytes()
            self.assertNotEqual(encrypted_contents, json.dumps(settings).encode("utf-8"))
            self.assertEqual(f_io.Read().read(), settings)

        f_io.ENABLE_SETTINGS_ENCRYPTION = False
        with self.assertRaisesRegex(ValueError, "enable ENABLE_SETTINGS_ENCRYPTION"):
            f_io.Read().read()
        self.assertEqual(self.settings_path.read_bytes(), encrypted_contents)


if __name__ == "__main__":
    unittest.main()
