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

class Handler:
    filename = SETTINGS_PATH


class Read(Handler):
    def read(self) -> Any:
        try:
            with open(self.filename, "r", encoding="utf-8") as f:
                r = f.read()

                if r:
                    return json.loads(r)

                else:
                    return not Write().setDefaults()

        except FileNotFoundError:
            with open(self.filename, 'x+', encoding='utf-8'):
                self.read()


class Write(Handler):
    def write(self, data: Any) -> bool:
        with open(self.filename, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4)

        return True


    def setDefaults(self) -> bool:
        return self.write(DEFAULT_SETTINGS)