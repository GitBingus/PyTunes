# PyTunes

PyTunes is a Python desktop music player and local music library. It is currently
run from its source directory rather than installed as a packaged application.

## Features

- Play downloaded music, with controls for play/pause, previous/next, seeking,
  volume, shuffle, and repeat.
- Organize songs into playlists and browse the library by recently added or most
  played. Songs can also be rated from one to five stars.
- Import songs from an Apple Music playlist link. PyTunes reads the playlist's
  track and artist names, looks up metadata through the iTunes Search API, and
  uses `yt-dlp` to search for and download matching audio.
- Show track details such as album, artwork, duration, ratings, and play counts
  when that information is available.
- Play local files with the extensions `.mp3`, `.wav`, `.flac`, `.m4a`, `.ogg`,
  `.opus`, `.aac`, `.wma`, and `.webm`.

## Requirements and limitations

- Python 3.10 or later and [uv](https://docs.astral.sh/uv/).
- FFmpeg installed and available on `PATH`. Downloads are extracted to MP3 using
  yt-dlp's FFmpeg post-processor; FFmpeg is not bundled by this project.
- An internet connection for Apple Music playlist import, iTunes metadata
  lookups, and audio downloads.
- The provided launcher and some application code use Windows-specific paths or
  APIs. Windows is the documented target; Linux and macOS have not been verified.
- Spotify import is not supported in the current GUI. PyTunes does not stream
  music from Apple Music; the Apple Music link is used to read playlist
  information before matching and downloading audio.

## Install and run on Windows

Install Python and uv, then install FFmpeg and make sure `ffmpeg` is available
from a new terminal. From PowerShell:

```powershell
git clone https://github.com/GitBingus/PyTunes.git
cd PyTunes
uv sync
.\run.cmd
```

`uv sync` creates the project's `.venv` and installs the dependencies in
`pyproject.toml` using the checked-in `uv.lock`. The Windows launcher starts the
GUI without opening a console. To run it from a terminal instead:

```powershell
uv run python -m src.main
```

PyTunes is configured as a source-tree application, not as a package for
`pip install` or a standalone executable. Run it from the repository directory.

## First launch and everyday use

On first launch, follow the setup screens and choose whether to import music.
For an Apple Music import, paste a playlist URL, select tracks, and confirm the
import. PyTunes downloads matching audio into `downloads/`; track metadata and
your library are saved locally. Importing and downloading can take time and
depends on the availability of the external services.

In the library, double-click a song to play it. Use the player controls to pause,
skip, seek, change volume, shuffle, or cycle repeat modes. The sidebar provides
Recently Added, Most Played, and your playlists. You can create playlists and
add, rename, or remove them from the app.

## Local data and configuration

PyTunes creates `settings.json` in the repository directory on first run. It
stores the library, playlists, and application settings. The built-in defaults
include a dark theme, Helvetica at 14 points, screen-based window sizing, and
`cache/.cache` for cached track metadata.

Downloaded audio is stored in `downloads/`. The `cacheLoc` setting controls the
metadata cache location. The current GUI does not expose a general preferences
screen; theme, font, cache, and window-size settings are represented in
`settings.json`.
