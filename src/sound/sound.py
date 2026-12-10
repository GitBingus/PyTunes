from . import *

AUDIO_TYPES = {".mp3", ".m4a", ".webm", ".opus", ".ogg"}

def download(search: str, folder: str = "downloads") -> bool:
    """Download a song. Returns False if it was already there."""
    folder_path = Path(folder)
    folder_path.mkdir(parents=True, exist_ok=True)

    # name the file after the search, so we can find it next time
    name = yt_dlp.utils.sanitize_filename(search)

    def exists() -> bool:
        return any(f.stem == name and f.suffix in AUDIO_TYPES for f in folder_path.iterdir())

    if exists():
        return False

    opts = {
        "outtmpl": str(folder_path / f"{name.replace('%', '%%')}.%(ext)s"),
        "format": "bestaudio/best",
        "noplaylist": True,
    }

    with yt_dlp.YoutubeDL(opts) as ydl:
        ydl.download([f"ytsearch1:{search}"])

    if not exists():
        raise RuntimeError("no file was downloaded")

    return True


class readSpotify:
    def __init__(self, CLIENT_ID, CLIENT_SECRET, REDIRECT_URI, SCOPE):
        self.CLIENT_ID = CLIENT_ID
        self.CLIENT_SECRET = CLIENT_SECRET
        self.REDIRECT_URI = REDIRECT_URI
        self.SCOPE = SCOPE

        self.auth()

        playlists = self.get_playlists()

        for playlist in playlists:
            print(f"\nPlaylist: {playlist['name']}")

            songs = self.get_playlist_songs(playlist["id"])

            for song in songs:
                print(
                    song["name"],
                    "-",
                    ", ".join(song["artists"])
                )


    def auth(self):
        self.sp = spotipy.Spotify(
            auth_manager=SpotifyOAuth(
                client_id=self.CLIENT_ID,
                client_secret=self.CLIENT_SECRET,
                redirect_uri=self.REDIRECT_URI,
                scope=self.SCOPE,
                open_browser=True,
            )
        )

        lg.info("Successfully authenticated!")

    
    def get_playlists(self):
        playlists = []
        results = self.sp.current_user_playlists(limit=50)

        while results:
            playlists.extend(results["items"])

            if results["next"]:
                results = self.sp.next(results)
            else:
                break

        return playlists
    

    def get_playlist_songs(self, playlist_id):

        songs = []

        results = self.sp.playlist_items(
            playlist_id,
            limit=100
        )

        while results:
            for item in results["items"]:

                track = item.get("track")

                if track is None:
                    continue

                artists = [
                    artist["name"]
                    for artist in track["artists"]
                ]

                song = {
                    "name": track["name"],
                    "artists": artists,
                    "album": track["album"]["name"],
                    "duration_ms": track["duration_ms"],
                    "spotify_id": track["id"],
                    "url": track["external_urls"]["spotify"]
                }

                songs.append(song)

            if results["next"]:
                results = self.sp.next(results)

            else:
                break

        return songs
    

class readAppleMusic:
    def __init__(self, url):
        self.url = url
        self.songs = []

    def get_songs(self):
        response = requests.get(
            self.url,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=20
        )
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")
        songs = []

        def find_tracks(obj):
            if isinstance(obj, dict):
                descriptor = obj.get("contentDescriptor", {})
                identifiers = descriptor.get("identifiers", {})

                if (
                    descriptor.get("kind") == "song"
                    and identifiers.get("storeAdamID")
                    and obj.get("title")
                    and obj.get("artistName")
                ):
                    songs.append({
                        "title": obj["title"],
                        "artist": obj["artistName"]
                    })

                for value in obj.values():
                    find_tracks(value)

            elif isinstance(obj, list):
                for item in obj:
                    find_tracks(item)

        for script in soup.find_all("script"):
            content = script.get_text()

            if not content:
                continue

            try:
                data = json.loads(content)
                find_tracks(data)
            except (json.JSONDecodeError, TypeError):
                continue

        # Remove duplicate songs
        unique_songs = []
        seen = set()

        for song in songs:
            key = (song["title"], song["artist"])

            if key not in seen:
                seen.add(key)
                unique_songs.append(song)

        self.songs = unique_songs
        return self.songs