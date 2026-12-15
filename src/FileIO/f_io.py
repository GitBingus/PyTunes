from . import *

SETTINGS_PATH = Path(__file__).resolve().parents[2] / "settings.json"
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
    saved_key = keyring.get_password(SERVICE, USERNAME)

    if saved_key is None:
        saved_key = Fernet.generate_key().decode("ascii")
        keyring.set_password(SERVICE, USERNAME, saved_key)

    key = saved_key.encode("ascii")
    Fernet(key)  # validate the key before returning it
    
    return key


cipher = Fernet(get_or_create_key())
encodedDefaults = f"{DEFAULT_SETTINGS}".encode("UTF-8")


class Handler:
    filename = SETTINGS_PATH


class Read(Handler):
    def read(self) -> Any:
        try:
            raw = Path(self.filename).read_bytes()

        except FileNotFoundError:
            Write().write(DEFAULT_SETTINGS)
            return DEFAULT_SETTINGS.copy()

        try:
            plaintext = cipher.decrypt(raw)
        except InvalidToken:
            # Migration path for existing plaintext JSON.
            plaintext = raw

        try:
            data = json.loads(plaintext.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            # Do not replace the file when decryption/parsing fails.
            raise ValueError(f"Settings file is unreadable: {self.filename}") from exc

        return data


class Write(Handler):
    def write(self, data: Any) -> bool:
        plaintext = json.dumps(data, ensure_ascii=False).encode("utf-8")
        encrypted = cipher.encrypt(plaintext)

        temp_file = Path(str(self.filename) + ".tmp")
        temp_file.write_bytes(encrypted)
        temp_file.replace(self.filename)

        return True