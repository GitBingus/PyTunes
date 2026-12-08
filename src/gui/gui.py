from . import *

from dotenv import load_dotenv

load_dotenv()

CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")
REDIRECT_URI = os.getenv("SPOTIFY_REDIRECT_URI")

SCOPE = (
    "playlist-read-private "
    "playlist-read-collaborative "
    "user-library-read"
)

class App(ctk.CTk):
    font_family: str
    font_size: int
    theme: str
    useScreenDimsForWH: bool
    dims: list[int]
    playlists: list[str | dict]
    songs: list[str | dict]

    sources = {
        0: "applemusic",
        1: 'spotify',
    }

    def __init__(self):
        super().__init__()

        if self.useScreenDimsForWH:
            w, h = self._get_screen_dim()

        else:
            w, h = self.dims

        self.title("PyTunes")
        self.geometry(f"{(w // 2)}x{(h // 2)}")

        lg.debug(f"{self.winfo_width()}x{self.winfo_height()}")

        print(self.font_size, self.font_family, self.theme)

        x = self._get_music_fromExternal(0)

    # gets screen size, for geometry
    def _get_screen_dim(self):
        w: int = self.winfo_screenwidth()
        h: int = self.winfo_screenheight()

        return w, h

    def _get_music_fromExternal(self, source: int):
        name = self.sources[source]

        if name == 'spotify':
        #     sound.readSpotify(CLIENT_ID, CLIENT_SECRET, REDIRECT_URI, SCOPE)
        #     I dont have premium so i will assume this works ??!!
            pass

        elif name == 'applemusic':
            r = []

            apple = sound.readAppleMusic("https://music.apple.com/gb/playlist/bangers-and-mash/pl.u-b3b8Rx9cKzmPa19")
            songs = apple.get_songs()

            for song in songs:
                search = f'{song["title"]} {song["artist"]}'

                r += search

            sound.checkYT(r)
        

def run():
    gui = App()
    gui.mainloop()