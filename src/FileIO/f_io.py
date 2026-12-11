from . import *

SETTINGS_PATH = Path(__file__).resolve().parents[2] / "settings.json"
DEFAULT_SETTINGS = {
    "fname": "",
    "sname": "",
    "theme": "Dark",
    "cacheLoc": "cache/.cache",
    "font": {
        "font-family": "Helvetica",
        "font-size": 14
    },
    "useScreenDimsForWH": True,
    "dims": [1280, 720],
    "playlists": {},
    "songs": {},
}

"""
Example JSON:
    "fname": "John",
    "sname": "Doe",
    "theme": "Dark",
    "cacheLoc": "cache/.cache",
    "font": {
        "font-family": "Helvetica",
        "font-size": 14
    },
    "useScreenDimsForWH": True,
    "dims": [1280, 720],
    "playlists": {
        "0": {
            "name": "Playlist1",
            "songs": [
                1000,
                1001,
                1002,
                1003
            ]
        },
        "1": {
            "name": "Playlist2",
            "songs": [
                1003,
                1004,
                1005,
                1006
            ]
        }
    },
    "songs": {
        "1000": {
            "name": "Try to love me",
            "artist": "Manix",
            "album": "Try to love me [EP]",
            "coverImg": "/path/to/images/1000.img",
            "rating": "5",
            "plays": "124",
            "genre": "Drum and Bass"
        },
        "1001": {
            "name": "A Trip to Trumpton",
            "artist": "Urban Hype",
            "album": "I Feel the Heat",
            "coverImg": "/path/to/images/1001.img",
            "rating": "4",
            "plays": "67",
            "genre": "Drum and Bass"
        },
    },
"""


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