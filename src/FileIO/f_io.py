import json
from pathlib import Path
from typing import Any

SETTINGS_PATH = Path(__file__).resolve().parents[2] / "settings.json"
ENABLE_SETTINGS_ENCRYPTION = True  # Set to False to disable encryption of settings file

DEFAULT_SETTINGS = {
    "fname": "",
    "sname": "",
    "theme": "Dark",
    "cacheLoc": "cache/.cache",
    "loop": -1,
    "shuffle": False,
    "font": {
        "font-family": "Helvetica",
        "font-size": 14
    },
    "useScreenDimsForWH": True,
    "dims": [1280, 720],
    "playlists": {},
    "songs": {},
}

TMP_FILE = Path(__file__).resolve().parents[2] / ".tmp"

SERVICE = "PyTunes"
USERNAME = "file-encryption-key-v1"


def get_or_create_key() -> bytes:
    import keyring
    from cryptography.fernet import Fernet

    saved_key = keyring.get_password(SERVICE, USERNAME)

    if saved_key is None:
        saved_key = Fernet.generate_key().decode("ascii")
        keyring.set_password(SERVICE, USERNAME, saved_key)

    key = saved_key.encode("ascii")
    Fernet(key)  # validate the key before returning it

    return key


def _get_cipher():
    from cryptography.fernet import Fernet

    return Fernet(get_or_create_key())


class Handler:
    filename = SETTINGS_PATH


class Read(Handler):
    def read(self) -> Any:
        try:
            raw = Path(self.filename).read_bytes()

        except FileNotFoundError:
            Write().write(DEFAULT_SETTINGS)
            return DEFAULT_SETTINGS.copy()

        plaintext = raw
        if ENABLE_SETTINGS_ENCRYPTION:
            from cryptography.fernet import InvalidToken

            try:
                plaintext = _get_cipher().decrypt(raw)
            except InvalidToken:
                # Preserve compatibility with settings saved before encryption.
                plaintext = raw

        try:
            data = json.loads(plaintext.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError(
                f"Settings file is unreadable: {self.filename}. "
                "If it is encrypted, enable ENABLE_SETTINGS_ENCRYPTION to read it."
            ) from exc

        return data


class Write(Handler):
    def write(self, data: Any) -> bool:
        plaintext = json.dumps(data, ensure_ascii=False, indent=4).encode("utf-8")
        if ENABLE_SETTINGS_ENCRYPTION:
            output = _get_cipher().encrypt(plaintext)
        else:
            output = plaintext

        temp_file = Path(str(self.filename) + ".tmp")
        temp_file.write_bytes(output)
        temp_file.replace(self.filename)

        return True
