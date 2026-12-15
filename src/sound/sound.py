from . import *

pygame.mixer.init()

AUDIO_TYPES = {
    ".mp3",
    ".wav",
    ".flac",
    ".m4a",
    ".ogg",
    ".opus",
    ".aac",
    ".wma",
    ".webm",
}

MASTER_VOLUME = 1 / 3

BROWSERS = ("firefox", ) # chrome does not work on Windows
COOKIE_FILE = Path(__file__).resolve().parents[2] / "cookies.txt"

def _cookie_attempts():
    """Cookie options to try in order, ending with no cookies at all."""
    if COOKIE_FILE.is_file():
        yield "cookies.txt", {"cookiefile": str(COOKIE_FILE)}
    for browser in BROWSERS:
        yield browser, {"cookiesfrombrowser": (browser,)}
    yield "no cookies", {}


def find_audio(song_id: int, folder: str = "downloads") -> Path | None:
    folder_path = Path(folder)

    for file in folder_path.glob(f"{song_id}.*"):
        if file.is_file() and file.suffix.lower() in AUDIO_TYPES:
            return file # SONG CHANGE HERE

    return None


class GetAudioMetadata:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "PyTunes/1.0"
        })

        self.cacheLoc = FileIO.f_io.Read().read()["cacheLoc"]

        cache_path = Path(self.cacheLoc)
        cache_path.parent.mkdir(parents=True, exist_ok=True)

        if cache_path.exists():
            try:
                with cache_path.open("r", encoding="utf-8") as c:
                    self.cache = json.load(c)
            except (json.JSONDecodeError, OSError):
                self.cache = {}
        else:
            self.cache = {}
                

    @staticmethod
    def _retry_delay(response, fallback):
        """Read Retry-After as seconds or an HTTP date."""
        retry_after = response.headers.get("Retry-After")

        if retry_after:
            try:
                return max(1, float(retry_after))
            except ValueError:
                try:
                    retry_date = parsedate_to_datetime(retry_after)
                    return max(1, retry_date.timestamp() - time.time())
                except (TypeError, ValueError, OverflowError):
                    pass

        return fallback

    def search_song(self, song_id, name, artist, on_wait=None):
        url = "https://itunes.apple.com/search"

        song_id = str(song_id)

        # Check cache before making an API request
        cached = self.cache.get(str(song_id))

        if cached is not None and "duration_ms" in cached:
            lg.info(f"Cache hit: {name} - {artist}")
            return cached

        lg.info(f"Cache miss: {name} - {artist}")

        params = {
            "term": f"{name} {artist}",
            "entity": "song",
            "media": "music",
            "country": "gb",
            "limit": 20
        }

        rate_limit_attempt = 0
        server_attempt = 0

        while True:
            try:
                response = self.session.get(
                    url,
                    params=params,
                    timeout=15
                )

                if response.status_code in (403, 429):
                    rate_limit_attempt += 1

                    fallback = min(
                        30 * (2 ** min(rate_limit_attempt - 1, 4)),
                        300
                    )

                    delay = self._retry_delay(response, fallback)
                    response.close()

                    lg.warning(
                        f"iTunes rate limited {name} - {artist}. "
                        f"Retrying in {delay:.0f} seconds."
                    )

                    # Keep the GUI informed while waiting.
                    remaining = int(delay)
                    while remaining > 0:
                        if on_wait:
                            on_wait(remaining)

                        time.sleep(min(1, remaining))
                        remaining -= 1

                    continue

                if response.status_code in (500, 502, 503, 504):
                    server_attempt += 1
                    response.close()

                    if server_attempt >= 4:
                        raise requests.HTTPError(
                            f"iTunes server error: {response.status_code}"
                        )

                    time.sleep(5 * server_attempt)
                    continue

                response.raise_for_status()
                results = response.json().get("results", [])
                break

            except requests.RequestException:
                # Network errors are not treated as successful lookups.
                server_attempt += 1

                if server_attempt >= 4:
                    raise

                time.sleep(5 * server_attempt)

        best_match = None
        best_score = 0

        for result in results:
            track_score = SequenceMatcher(
                None,
                name.lower(),
                result.get("trackName", "").lower()
            ).ratio()

            artist_score = SequenceMatcher(
                None,
                artist.lower(),
                result.get("artistName", "").lower()
            ).ratio()

            score = (track_score * 0.6) + (artist_score * 0.4)

            if score > best_score:
                best_score = score
                best_match = result

        if not best_match or best_score < 0.65:
            result = {
                "album": None,
                "coverImg": None,
                "genre": None,
                "duration_ms": None
            }

            self.cache[song_id] = result
            self._save_cache()

            return result

        artwork = best_match.get("artworkUrl100")

        result = {
            "album": best_match.get("collectionName"),
            "coverImg": artwork.replace(
                "100x100bb",
                "600x600bb"
            ) if artwork else None,
            "genre": best_match.get("primaryGenreName"),
            "duration_ms": best_match.get("trackTimeMillis")
        }

        self.cache[song_id] = result
        self._save_cache()

        return result

    def _save_cache(self):
        cache_path = Path(self.cacheLoc)
        cache_path.parent.mkdir(parents=True, exist_ok=True)

        with cache_path.open("w", encoding="utf-8") as c:
            json.dump(self.cache, c, indent=4)


def download(
    search: str,
    folder: str = "downloads",
    song_id: str | None = None
) -> bool:
    """Download a song using its ID as the filename."""

    folder_path = Path(folder)
    folder_path.mkdir(parents=True, exist_ok=True)

    # Use song ID as filename, falling back to search if unavailable.
    filename = yt_dlp.utils.sanitize_filename(
        str(song_id) if song_id is not None else search
    )

    def exists() -> bool:
        return any(
            f.stem == filename and f.suffix.lower() in AUDIO_TYPES
            for f in folder_path.iterdir()
        )

    if exists():
        return False


    base_opts = {
        "outtmpl": str(folder_path / f"{filename}.%(ext)s"),
        "format": "bestaudio/best",
        "noplaylist": True,

        "quiet": True,
        "no_warnings": True,

        "socket_timeout": 20,
        "retries": 5,
        "extractor_retries": 3,
        "fragment_retries": 5,
        "file_access_retries": 3,
        "throttledratelimit": 100 * 1024,

        "postprocessors": [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "320",
        }],
         "postprocessor_args": {
            "ExtractAudio": ["-af", "loudnorm=I=-16:TP=-1.5:LRA=11"],
        },
    }

    last_error = None


    for label, extra in _cookie_attempts():
        if label == "cookies.txt":
            lg.info(f"Using {label}")

        else:
            lg.warning(f"Using {label}")

            
        try:
            with yt_dlp.YoutubeDL({**base_opts, **extra}) as ydl:
                ydl.download([f"ytsearch1:{search}"])
            break

        except yt_dlp.utils.YoutubeDLError as e:
            last_error = e
            lg.warning(f"Download with {label} failed: {e}")

    else:
        raise last_error
    
    if not exists():
        raise RuntimeError("No file was downloaded")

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


def set_volume(value):
    global MASTER_VOLUME

    MASTER_VOLUME = float(value) / 3
    pygame.mixer.music.set_volume(MASTER_VOLUME)


class Play:
    def __init__(self, song_ID: int, songs, queue):
        self.song_ID: int = song_ID
        self.metadata = songs
        self.queue = queue

        self.volume = MASTER_VOLUME

        self._offset = 0.0      # where in the track playback (re)started, in seconds
        self._paused = False

        self._play()


    def load(self, song_path):
        pygame.mixer.music.load(song_path)
        pygame.mixer.music.set_volume(self.volume)


    def set_queue(self, queue: list[str]) -> None:
        self.queue = list(queue)


    def _play(self):
        self._offset = 0.0
        self.duration = 0.0
        self._paused = False
        self._started = False

        try:
            audio_file = find_audio(self.song_ID)

            if audio_file is None:
                raise FileNotFoundError(
                    f"Audio file for {self.song_ID} not found"
                )

            self.duration = self._read_duration(audio_file)

            pygame.mixer.music.load(str(audio_file))
            pygame.mixer.music.set_volume(MASTER_VOLUME)
            pygame.mixer.music.play()
            self._started = True   # only once playback really began

        except Exception as e:
            lg.error(f"Error playing {self.song_ID}: {e}")


    def _read_duration(self, audio_file: Path) -> float:
        """Length of the actual file, falling back to the iTunes figure."""
        try:
            audio = MutagenFile(audio_file)
            if audio is not None and audio.info.length:
                return float(audio.info.length)
        except Exception as e:
            lg.warning(f"Couldn't read length of {audio_file}: {e}")

        ms = self.metadata.get(str(self.song_ID), {}).get("duration_ms")
        return ms / 1000 if ms else 0.0


    def stop(self):
        pygame.mixer.music.stop()
        self._started = False


    def pause(self):
        self._paused = True
        pygame.mixer.music.pause()


    def unpause(self):
        self._paused = False
        pygame.mixer.music.unpause()


    @property
    def position(self) -> float:
        """Seconds into the track, including any seek offset."""
        return self._offset + max(pygame.mixer.music.get_pos(), 0) / 1000

    @property
    def finished(self) -> bool:
        """True once the track has played to its end (not paused, not failed)."""
        return (
            self._started
            and not self._paused
            and not pygame.mixer.music.get_busy()
        )

    def seek(self, seconds: float):
        limit = max(self.duration - 0.25, 0.0)
        self._offset = max(0.0, min(seconds, limit))
        pygame.mixer.music.play(start=self._offset)
        if self._paused:
            pygame.mixer.music.pause()


    def rewind(self):
        """Restart the song if more than 5 seconds in, otherwise go to the previous one."""
        if self.position > 5:
            self.seek(0.0)
            return

        song_ids = self.queue
        current_index = song_ids.index(str(self.song_ID))

        self.song_ID = song_ids[(current_index - 1) % len(song_ids)]
        self._play()

    def forward(self):
        song_ids = self.queue
        current_index = song_ids.index(str(self.song_ID))

        next_song_id = song_ids[(current_index + 1) % len(song_ids)]

        self.song_ID = next_song_id
        self._play()

    @property
    def elapsed(self):
        return self.position


if __name__ == '__main__': 
    g = GetAudioMetadata()

    print(g.cache)