
from . import *

load_dotenv()

CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")
REDIRECT_URI = os.getenv("SPOTIFY_REDIRECT_URI")

SCOPE = (
    "playlist-read-private "
    "playlist-read-collaborative "
    "user-library-read"
)

SCROLLBAR_WIDTH = 10

TEXT_COLOUR = "#FFFFFF"  # default, updated in App.__init__() based on theme

LEFT_SIDEBAR_WIDTH = 150
RIGHT_SIDEBAR_BASE_WIDTH = 180

def get_system_locale():
    try:
        # Get the Windows system locale ID
        lcid = ctypes.windll.kernel32.GetUserDefaultLCID()

        # Convert it into a Babel-compatible locale identifier
        return locale.windows_locale.get(lcid, "en_GB")

    except AttributeError:
        # Fallback for non-Windows systems
        system_locale = locale.getlocale()[0]
        return system_locale or "en_GB"

def format_clock(seconds: float) -> str:
    minutes, secs = divmod(int(max(seconds, 0)), 60)
    return f"{minutes:02d}:{secs:02d}"

def format_duration(duration_ms: int | None) -> str:
    if duration_ms is None:
        return "None"

    total_seconds = duration_ms // 1000
    minutes, seconds = divmod(total_seconds, 60)

    return f"{minutes:02}:{seconds:02}"


def format_rating(rating: int | None) -> str:
    if rating is None:
        return "☆☆☆☆☆"
    
    return "★" * rating + "☆" * (5 - rating)

def apply_tree_style(app) -> dict:
    """Style every ttk.Treeview for the current theme. Safe to call repeatedly."""
    dark = app.theme.lower() == "dark"

    colours = {
        "background": "#242424" if dark else "#FFFFFF",
        "foreground": "#F2F2F2" if dark else "#202020",
        "alternate": "#2D2D2D" if dark else "#F0F0F0",
        "heading": "#303030" if dark else "#D9D9D9",
        "heading_hover": "#404040" if dark else "#C8C8C8",
        "selected": "#1F6AA5",
        "selected_text": "#FFFFFF"
    }

    style = ttk.Style(app)
    style.theme_use("default")

    style.configure(
        "Treeview",
        background=colours["background"],
        foreground=colours["foreground"],
        fieldbackground=colours["background"],
        rowheight=34,
        borderwidth=0,
        font=(app.font_family, 12)
    )
    style.map(
        "Treeview",
        background=[("selected", colours["selected"])],
        foreground=[("selected", colours["selected_text"])]
    )
    style.configure(
        "Treeview.Heading",
        background=colours["heading"],
        foreground=colours["foreground"],
        relief="flat",
        borderwidth=0,
        padding=(10, 9),
        font=(app.font_family, 12, "bold")
    )
    style.map(
        "Treeview.Heading",
        background=[("active", colours["heading_hover"])]
    )

    style.configure("Art.Treeview", rowheight=THUMB_SIZE + 8) # Adjust row height for art display

    return colours

THUMB_SIZE = 40
_thumb_cache: dict[str, "Image.Image"] = {}   # song_id -> PIL image, shared between views

class CTkMenu(ctk.CTkFrame):
    MAX_HEIGHT = 200
    MENU_WIDTH = 180

    def __init__(self, master, **kwargs):
        super().__init__(
            master,
            width=self.MENU_WIDTH,
            height=150,
            corner_radius=8,
            fg_color=("gray90", "gray14"),
            **kwargs
        )

        # Prevent children from determining the outer frame size.
        self.pack_propagate(False)

        # Inner scrollable area.
        self.content = ctk.CTkScrollableFrame(
            self,
            width=self.MENU_WIDTH,
            height=self.MAX_HEIGHT,
            corner_radius=8,
            fg_color="transparent",
            bg_color='transparent'
        )
        self.content.pack(fill="both", expand=True)

        self.options = []

        self.master.bind_all(
            "<Button-1>",
            self._dismiss_on_click,
            add="+"
        )

        self.master.bind_all(
            "<Escape>",
            self._dismiss_on_escape,
            add="+"
        )

        self.place_forget()


    def add_rating(self, command):
        rating_frame = ctk.CTkFrame(
            self.content,
            fg_color="transparent"
        )
        rating_frame.pack(fill="x", padx=4, pady=2)

        # Rating label
        ctk.CTkLabel(
            rating_frame,
            text="Rating",
            anchor="w"
        ).pack(fill="x", padx=8)

        stars = ctk.CTkFrame(
            rating_frame,
            fg_color="transparent"
        )
        stars.pack(fill="x", padx=4)

        for rating in range(1, 6):
            ctk.CTkButton(
                stars,
                text="★",
                width=28,
                fg_color="transparent",
                text_color="#E5B94C",
                command=lambda r=rating: (
                    self.hide(),
                    command(r)
                )
            ).pack(side="left", expand=True)

        self.options.append(rating_frame)
        self._update_size()


    def add_playlist_selector(self, playlists: dict, command):
        playlist_frame = ctk.CTkFrame(
            self.content,
            fg_color="transparent"
        )
        playlist_frame.pack(fill="x", padx=4, pady=2)

        expanded = {"value": False}

        header = ctk.CTkButton(
            playlist_frame,
            text="Add to Playlist                    >",
            anchor="w",
            fg_color="transparent",
            hover_color=("gray80", "gray25"),
        )
        header.pack(fill="x")

        options_frame = ctk.CTkFrame(
            playlist_frame,
            fg_color="transparent"
        )

        def toggle():
            if expanded["value"]:
                options_frame.pack_forget()
                expanded["value"] = False
                header.configure(text="Add to Playlist                    >")
            else:
                options_frame.pack(fill="x", padx=(12, 0))
                expanded["value"] = True
                header.configure(text="Add to Playlist                    ⌄")

            self._update_size()

        header.configure(command=toggle)

        if not playlists:
            ctk.CTkLabel(
                options_frame,
                text="No playlists available",
                text_color="gray"
            ).pack(fill="x", padx=8, pady=4)

        for playlist_name in playlists:
            button = ctk.CTkButton(
                options_frame,
                text=playlist_name,
                anchor="w",
                fg_color="transparent",
                hover_color=("gray80", "gray25"),
                command=lambda name=playlist_name: (
                    self.hide(),
                    command(name)
                )
            )
            button.pack(fill="x", padx=4, pady=1)

        self.options.append(playlist_frame)
        self._update_size()


    def add_command(self, label: str, command=None):
        def on_click():
            self.hide()
            if command:
                command()

        button = ctk.CTkButton(
            self.content,
            text=label,
            anchor="w",
            fg_color="transparent",
            hover_color=("gray80", "gray25"),
            command=on_click
        )

        button.pack(fill="x", padx=4, pady=2)
        self.options.append(button)

        self._update_size()

    def _update_size(self):
        self.update_idletasks()

        content_height = sum(
            option.winfo_reqheight() + 4
            for option in self.options
        ) + 8

        self.menu_height = min(
            content_height,
            self.MAX_HEIGHT
        )

    def show_at(self, x_root: int, y_root: int):
        self.master.update_idletasks()
        self._update_size()

        width = self.MENU_WIDTH
        parent = self.master
        window_top = parent.winfo_rooty()
        window_bottom = window_top + parent.winfo_height()
        available_height = max(0, window_bottom - window_top)
        height = min(self.menu_height, available_height)

        # Set outer frame dimensions
        self.configure(
            width=width,
            height=height
        )

        x = x_root - parent.winfo_rootx()
        y = y_root - window_top

        # Keep inside horizontal screen boundaries
        if x_root + width > self.winfo_screenwidth():
            x -= x_root + width - self.winfo_screenwidth()

        if y_root + height > window_bottom:
            y -= height

        y = min(max(y, 0), available_height - height)

        self.place(x=x, y=y)
        self.lift()

    def hide(self):
        self.place_forget()

    def _dismiss_on_click(self, event):
        if not self.winfo_ismapped():
            return

        x = self.winfo_rootx()
        y = self.winfo_rooty()
        width = self.winfo_width()
        height = self.winfo_height()

        inside = (
            x <= event.x_root < x + width
            and y <= event.y_root < y + height
        )

        if not inside:
            self.hide()

    def _dismiss_on_escape(self, event):
        if self.winfo_ismapped():
            self.hide()


class ProgressBar(ctk.CTkFrame):
    """Seekable progress bar with an 'elapsed / total' label."""

    def __init__(self, master, on_seek, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)

        self.on_seek = on_seek
        self.duration = 0.0
        self.dragging = False

        # Tiny requested width so it never forces the sidebar wider;
        # fill="x" stretches it to the real width.
        self.slider = ctk.CTkSlider(
            self, from_=0, to=1, width=10,
            command=self._on_slide, state="disabled"
        )
        self.slider.set(0)
        self.slider.pack(fill="x")

        self.time_label = ctk.CTkLabel(
            self, text="00:00 / 00:00", font=(self.winfo_toplevel().font_family, 12)
        )
        self.time_label.pack()

        self.slider.bind("<Button-1>", self._on_press)
        self.slider.bind("<ButtonRelease-1>", self._on_release)

    def update_state(self, position: float, duration: float):
        """Called by the app on a timer."""
        if duration != self.duration:
            self.duration = duration
            self.slider.configure(state="normal" if duration > 0 else "disabled")

        if self.dragging:  # don't fight the user's finger
            return

        self.slider.set(min(position / duration, 1) if duration > 0 else 0)
        self._show(position, duration)

    def _show(self, position: float, duration: float):
        self.time_label.configure(
            text=f"{format_clock(position)} / {format_clock(duration)}"
        )

    def _on_slide(self, fraction: float):
        # Fires on every click and drag movement: preview the time only.
        self._show(fraction * self.duration, self.duration)

    def _on_press(self, event):
        if self.duration > 0:
            self.dragging = True

    def _on_release(self, event):
        if not self.dragging:
            return
        self.dragging = False
        self.on_seek(self.slider.get() * self.duration)


class SongTable(ctk.CTkScrollableFrame):
    """
    A scrollable frame for displaying a list of songs.
    """
    def __init__(self, master, songs: list[dict], **kwargs):
        """
        Songs is a list of dictionaries, each containing at least "title" and "artist" keys.
        Eg: [{"title": "Song 1", "artist": "Artist A"}, {"title": "Song 2", "artist": "Artist B"}]
        """
        super().__init__(master, **kwargs)
        self.grid_columnconfigure(1, weight=1)
        self.rows: list[tuple[ctk.BooleanVar, dict]] = [] 

        ctk.CTkLabel(self, text="Add").grid(row=0, column=0, padx=10)
        ctk.CTkLabel(self, text="Song", anchor="w").grid(row=0, column=1, sticky="ew", padx=5)

        for song in songs:
            self.add_song(song)


    def add_song(self, song: dict):
        row = len(self.rows) + 1  # row 0 is the header
        var = ctk.BooleanVar(value=False)

        ctk.CTkCheckBox(self, text="", width=24, variable=var).grid(row=row, column=0, padx=10, pady=3)
        ctk.CTkLabel(self, text=f'{song["title"]} - {song["artist"]}', anchor="w").grid(
            row=row, column=1, sticky="ew", padx=5)

        self.rows.append((var, song))


    def get_selected(self) -> list[dict]:
        return [song for var, song in self.rows if var.get()]


class tlw(ctk.CTkToplevel):
    def __init__(self, master, geometry: str, *args, fg_color: str | Tuple[str, str] | None = None, **kwargs):
        super().__init__(master, *args, fg_color=fg_color, **kwargs)

        self.geometry(geometry)
        self.attributes("-topmost", True)


class GUIError(Exception):
    """Custom exception for GUI-related errors."""
    pass


class ShowError(GUIError):
    """Raised when an error needs to be displayed in the GUI."""
    def __init__(self, master, message: str):
        super().__init__(master, message)
        self.message = message
        self.master = master

        self.tlw = tlw(master, geometry="400x400", fg_color=("gray90", "gray14"))
        self.tlw.title("Error")
        self.tlw.focus_set()
        self.tlw.grab_set()
        self.tlw.transient(master)

        ctk.CTkLabel(self.tlw, text=message, font=(master.font_family, 14), wraplength=380).pack(pady=30)
        ctk.CTkButton(self.tlw, text="OK", command=self.tlw.destroy).pack(pady=10)

class Setup:
    """First-run setup, drawn inside the app's main panel."""

    def __init__(self, app: "App"):
        self.app = app
        self.panel = app.main
        self.progress: dict[str, str|int|bool] = {}
        self.finalsongs: dict[str, dict] = {}

    # building blocks

    def _title(self, text: str):
        ctk.CTkLabel(self.panel, text=text, font=(self.app.font_family, 36)).pack(pady=50)

    def _entry(self, placeholder: str, pady: int) -> ctk.CTkEntry:
        colour = "white" if self.app.theme.lower() == "dark" else "black"
        entry = ctk.CTkEntry(self.panel, placeholder_text=placeholder,
                             placeholder_text_color=colour, text_color=colour)
        entry.pack(pady=pady, ipady=3, ipadx=10)
        return entry

    def _button(self, text: str, command, pady=5, **kwargs) -> ctk.CTkButton:
        button = ctk.CTkButton(self.panel, text=text, command=command, **kwargs)
        button.pack(pady=pady)
        return button

    def _error_label(self) -> ctk.CTkLabel:
        label = ctk.CTkLabel(self.panel, text="", text_color="red")
        label.pack()
        return label

    # step 1: name

    def start(self):
        self.panel.clear()

        fname_entry = self._entry("Enter your first name", 50)
        sname_entry = self._entry("Enter your last name", 25)
        error_label = self._error_label()

        def on_continue():
            fname = fname_entry.get().strip()
            sname = sname_entry.get().strip()

            error = self._check_name(fname, "First name") or self._check_name(sname, "Last name")
            if error == -1: # remove
                self.progress["fname"] = 'George'
                self.progress['sname'] = 'Dawson'
                
            elif error:
                error_label.configure(text=error)
                return

            else:
                # only upper-case the first letter, so "McDonald" stays intact
                self.progress["fname"] = fname[0].upper() + fname[1:]
                self.progress["sname"] = sname[0].upper() + sname[1:]
            self._show_music_step()

        self._button("Continue", on_continue)

    # step 2: music

    def _show_music_step(self):
        # add loop and shuffle

        self.progress["loop"] = -1
        self.progress["shuffle"] = False

        self.panel.clear()
        self._title("Would you like to add music now?")
        self._button("Yes", self._show_platforms, fg_color="#2E8B57")
        self._button("Not now", self._show_no_music, fg_color="#B22222")

    def _show_no_music(self):
        lg.info("user - no music")
        self.panel.clear()
        self._title("No worries! You can add music at any time!")
        self._button("Continue", self._finish, pady=50)

    def _show_platforms(self):
        lg.info("user - add music")
        self.panel.clear()
        self._title("Great! To get started, please choose your\nmusic platform from the list below")
        self._button("Apple Music", self._show_link_entry, fg_color="#D3D3D3", text_color="#0E0E0E")
        self._button("Spotify", self._show_spotify, fg_color="#1DB954", text_color="#0E0E0E")

    def _show_spotify(self):
        self.panel.clear()
        self._title("Sorry! Spotify is not supported yet!")
        self._button("Continue", self._finish, pady=50)

    def _show_link_entry(self):
        self.panel.clear()
        error_label = self._error_label()
        self._title("Great! To get started, please enter your\nplaylist link!")
        link_entry = self._entry("Enter playlist here: ", 50)

        def on_continue():
            link = link_entry.get().strip()

            error = self._check_link(link)
            if error == "https://music.apple.com/gb/playlist/bangers-and-mash/pl.u-b3b8Rx9cKzmPa19":
                link = error

            elif error:
                error_label.configure(text=error)
                return

            try:
                songs = sound.readAppleMusic(link).get_songs()
            except Exception as e:
                lg.error(f"Couldn't read playlist: {e}")
                error_label.configure(text="Couldn't read that playlist")
                return

            self._show_song_table(songs)

        self._button("Continue", on_continue)

    # step 3: choose and download

    def _show_song_table(self, songs: list[dict]):
        self.panel.clear()

        table = SongTable(self.panel, songs, width=500, height=300)
        table.pack(padx=20, pady=20, fill="both", expand=True)

        def add_songs(chosen: list[dict]):
            for song in chosen:
                self.finalsongs[f'{song["title"]} - {song["artist"]}'] = song

        def add_all():
            for var, _ in table.rows:
                var.set(True)
            add_songs([song for _, song in table.rows])

        def on_confirm():
            if not self.finalsongs:
                lg.info("No songs selected")
                return

            if not COOKIE_FILE.is_file():
                cookieWarnTLW = ctk.CTkToplevel(self.app, fg_color=("gray90", "gray14"))
                cookieWarnTLW.title("Cookie Warning")

                cookieWarnTLW.transient()
                cookieWarnTLW.grab_set()
                cookieWarnTLW.focus_force()

                ctk.CTkLabel(
                    cookieWarnTLW,
                    text="To download songs, you need to provide your cookies from YouTube.\n\n"
                         "Please ensure you have a valid cookies.txt file in the root directory of the application.\n\n"
                         "Without this file, the download process may not work.",
                    font=(self.app.font_family, 14),
                    wraplength=480
                ).pack(padx=20, pady=20)

                bypass = ctk.CTkButton(
                    cookieWarnTLW,
                    text="Bypass",
                    fg_color="#B22222",
                    bg_color="transparent",
                    command=cookieWarnTLW.destroy
                )
                bypass.pack(pady=10)

                quit_button = ctk.CTkButton(
                    cookieWarnTLW,
                    text="Quit",
                    fg_color="#27B222",
                    bg_color="transparent",
                    command=lambda: self.app.destroy()
                )
                quit_button.pack(pady=10)

                cookieWarnTLW.wait_window()


            confirm.configure(state="disabled")  # stops a second batch starting
            pending = self._assign_song_ids()

            self.app.start_downloads(
                pending,
                on_finished=self._show_complete
            )

        self._button("Add selected", lambda: add_songs(table.get_selected()))
        self._button("Add all", add_all)
        confirm = self._button("Confirm", on_confirm)

    # step 4: finish
        
    def _show_complete(self, failed: list[dict] | None = None):
        if failed:
            self._show_retry(failed)
            return

        self.panel.clear()
        self._title("Setup completed!")
        self._button("Finish!", self._finish, pady=100)


    def _show_retry(self, failed: list[dict]):
        self.panel.clear()

        count = len(failed)
        self._title(f"{count} song{'s' if count != 1 else ''} failed to download")

        ctk.CTkLabel(
            self.panel,
            text="Tick the ones you'd like to try again.",
            font=(self.app.font_family, 16)
        ).pack()

        table = SongTable(self.panel, failed, width=500, height=300)
        table.pack(padx=20, pady=20, fill="both", expand=True)

        for var, _ in table.rows:   # start with everything ticked
            var.set(True)

        error_label = self._error_label()

        def on_retry():
            chosen = table.get_selected()

            if not chosen:
                error_label.configure(text="Tick at least one song, or press Skip")
                return

            retry_button.configure(state="disabled")
            skip_button.configure(state="disabled")

            # Anything left unticked is given up on.
            self._drop_songs([song for song in failed if song not in chosen])

            # On failure this screen comes back with whatever is still failing.
            self.app.start_downloads(chosen, on_finished=self._show_complete)

        def on_skip():
            self._drop_songs(failed)
            self._show_complete([])

        retry_button = self._button("Retry selected", on_retry)
        skip_button = self._button("Skip these", on_skip, fg_color="#B22222")


    def _drop_songs(self, songs: list[dict]):
        """Forget songs we've given up on so they aren't added to the library."""
        for song in songs:
            self.finalsongs.pop(f'{song["title"]} - {song["artist"]}', None)

    def _finish(self):
        self.panel.clear()

        self.app.import_progress.configure(
            text="Preparing import..."
        )

        self._save()

        
    def _save(self):
        # Start the import without blocking the GUI
        self.app.import_progress.configure(
            text="Preparing import..."
        )

        threading.Thread(
            target=self._save_worker,
            daemon=True
        ).start()
    
        
    def _save_worker(self):
        """Retrieve metadata and add songs one at a time."""
        try:
            data = io.Read().read()
            data.update(self.progress)

            songs = data.get("songs") or {}

            pending = list(self.finalsongs.values())
            total = len(pending)
            completed = 0
            start_time = time.perf_counter()

            itunes = sound.GetAudioMetadata()

            def update_status(message):
                self.app.after(
                    0,
                    lambda msg=message:
                        self.app.import_progress.configure(text=msg)
                )

            def update_rate_limit(wait):
                elapsed = time.perf_counter() - start_time

                if completed:
                    average = elapsed / completed
                    eta_seconds = average * (total - completed)
                    eta = self.app._format_time(eta_seconds)
                else:
                    eta = "calculating..."

                update_status(
                    f"Rate limited. Retrying in {wait}s "
                    f"({completed}/{total}) | ETA {eta}"
                )

            for song in pending:
                name = song["title"]
                artist = song["artist"]

                song_id = str(song["song_id"])

                # This will wait and retry if iTunes returns 403 or 429.
                # The song is not added until this lookup returns.
                metadata = itunes.search_song(
                    name=name,
                    artist=artist,
                    on_wait=update_rate_limit,
                    song_id=song_id
                )

                currentDt = dt.today()

                dateAdded = currentDt.date()
                timeAdded = currentDt.time()

                loc = get_system_locale()

                parsed_dt = (
                    f"{bd.format_date(dateAdded, locale=loc)}|"
                    f"{timeAdded.strftime('%X')}"
                )

                songs[song_id] = {
                    "name": name,
                    "artist": artist,
                    "album": metadata["album"],
                    "coverImg": metadata["coverImg"],
                    "rating": None,
                    "totalplays": 0,
                    "likedplays": 0,
                    "added": parsed_dt,
                    "genre": metadata["genre"],
                    "duration_ms": metadata.get("duration_ms"),
                }

                completed += 1

                # Save each completed song immediately.
                data["songs"] = songs
                io.Write().write(data)

                elapsed = time.perf_counter() - start_time
                average = elapsed / completed
                remaining = average * (total - completed)
                eta = self.app._format_time(remaining)

                update_status(
                    f"Adding songs: {completed}/{total} | ETA {eta}"
                )

            # Also saves the user's name if no songs were selected.
            data["songs"] = songs
            io.Write().write(data)

            lg.info(f"Saved setup data and {completed} songs.")

            self.app.after(
                0,
                lambda: self._finish_save(songs, completed)
            )

        except Exception as e:
            lg.exception("Import failed")

            self.app.after(
                0,
                lambda error=str(e):
                    self.app.import_progress.configure(
                        text=f"Import failed: {error}"
                    )
            )


    def _fetch_songID_fromName(self, name: str, artist: str):
        data = io.Read().read()
        songs = data.get("songs", {})

        for song_id, song in songs.items():
            if (
                song["name"].lower() == name.lower()
                and song["artist"].lower() == artist.lower()
            ):
                return song_id

        return None

    def _finish_save(self, songs, total):
        """Finalise the import on the GUI thread."""

        self.app.songs.clear()
        self.app.songs.update(songs)

        self.app.newUser = False

        self.app.import_progress.configure(
            text=f"Import complete! Added: {total} songs."
        ) 

        self._show_finished(total)


    def _show_finished(self, total):
        self.panel.clear()

        self._title("You're all set!")

        ctk.CTkLabel(
            self.panel,
            text=f"Successfully added {total} songs to your library!",
            font=(self.app.font_family, 16)
        ).pack(pady=10)

        self._button(
            "Start listening",
            self._finish_app,
            pady=50
        )


    def _finish_app(self):
        self.app.import_progress.configure(text="")
        self.panel.show_songs(self.app.songs)

    # validation

    @staticmethod
    def _check_name(name: str, label: str = "Name", max_len: int = 40) -> str | int | None:
        """Return an error message, or None if the name looks fine."""
        if not name:
            # return f"{label} is required"
            return -1
        if len(name) > max_len:
            return f"{label} must be {max_len} characters or fewer"
        if not all(c.isalpha() or c in " -'`." for c in name):
            return f"{label} contains numbers or symbols"
        if not name[0].isalpha() or not (name[-1].isalpha() or name[-1] == "."):
            return f"{label} has stray punctuation"
        if any(pair in name for pair in ("  ", "--", "''", "..")):
            return f"{label} has repeated spaces or punctuation"
        return None

    @staticmethod
    def _check_link(link: str, netloc: str | None=None) -> str | None:
        """Return an error message, or None if the link is an Apple Music playlist."""
        if not link:
            return "https://music.apple.com/gb/playlist/bangers-and-mash/pl.u-b3b8Rx9cKzmPa19" # CHANGE 

        if not netloc:
            netloc = "music.apple.com" # default to Apple Music if not specified

        try:
            url = urlparse(link)
        except ValueError:
            return "That isn't a valid link"

        if url.scheme != "https":
            return "Link must start with https://"
        if url.netloc != netloc:
            return f"Only {netloc} links are supported here"
        if netloc == "music.apple.com" and not re.fullmatch(r"/[a-z]{2}/playlist/(?:[^/]+/)?pl\.[A-Za-z0-9.\-]+/?", url.path):
            return "That isn't a playlist link"
        return None

    def _assign_song_ids(self):
        data = io.Read().read()
        existing_songs = data.get("songs") or {}

        next_id = max(
            (int(k) for k in existing_songs if k.isdigit()),
            default=999
        ) + 1

        pending = []

        for song in self.finalsongs.values():
            # Check whether this song already exists.
            song_id = next(
                (
                    sid for sid, saved in existing_songs.items()
                    if (
                        saved.get("name", "").casefold() == song["title"].casefold()
                        and saved.get("artist", "").casefold() == song["artist"].casefold()
                    )
                ),
                None
            )

            # Allocate a new ID if necessary.
            if song_id is None:
                song_id = str(next_id)
                next_id += 1

            song["song_id"] = str(song_id)
            pending.append(song)

        return pending


class App(ctk.CTk):
    fname: str
    sname: str
    font_family: str
    font_size: int
    theme: str
    useScreenDimsForWH: bool
    cacheLoc: str
    loop: int
    shuffle: bool
    dims: list[int]
    playlists: dict[str, dict]
    songs: dict[str, dict]

    LEFT_SIDEBAR_WIDTH = LEFT_SIDEBAR_WIDTH
    MIN_CENTRE_WIDTH = 350
    TARGET_FPS = 60
    FRAME_TIME = 1.0 / TARGET_FPS
    MAX_WORKERS = 6

    def __init__(self):
        super().__init__()

        self.selected_song_id = None
        self.current_song_id = None

        self.song_trees = []

        self.is_playing = False
        self.player = None

        self.media_queue = queue.Queue()
        self.songQueue: list[str] = list(self.songs)
        if self.shuffle:
            random.shuffle(self.songQueue)

        self.liked_play_after_id = None
        self.liked_play_song_id = None
        self.liked_play_elapsed = 0.0
        self.liked_play_started_at = None
        self.liked_play_counted = False

        if self.useScreenDimsForWH:
            w, h = self._get_screen_dim()
        else:
            w, h = self.dims

        global TEXT_COLOUR
        TEXT_COLOUR = "#FFFFFF" if self.theme.lower() == "dark" else "#000000"

        ctk.set_appearance_mode(self.theme.lower())
        self.minsize(300, 300)
        self.title("PyTunes")
        self.geometry(f"{(w // 2)}x{(h // 2)}")

        self.iconbitmap('icon.ico')

        self.font = ctk.CTkFont(self.font_family, self.font_size)

        self.newUser = self._check_newUser()
        self.left_visible = True
        self.right_visible = True

        # sidebars keep their width, the centre expands
        self.grid_columnconfigure(0, weight=0, minsize=LEFT_SIDEBAR_WIDTH)
        self.grid_columnconfigure(1, weight=1, minsize=self.MIN_CENTRE_WIDTH)
        self.grid_columnconfigure(2, weight=0, minsize=self.get_right_sidebar_width())
        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=1)

        TOOLBAR_HEIGHT = 160

        self.toolbar = ctk.CTkFrame(
            self,
            height=TOOLBAR_HEIGHT,
            corner_radius=0
        )

        self.toolbar.grid(
            row=0,
            column=0,
            columnspan=3,
            sticky="ew"
        )

        self.toolbar.grid_propagate(False) # prevents the toolbar from resizing to fit its children

        self.music_control = MusicControl(
            self.toolbar,
            height=60
        )

        self.music_control.pack(
            side="left",
            padx=25,
            pady=10
        )

        self.import_progress = ctk.CTkLabel(
            self.toolbar,
            text="",
            font=(self.font_family, 12)
        )

        self.import_progress.pack(side="right", padx=10)

        self.progress_label = ctk.CTkLabel(
            self.toolbar,
            text="",
            font=(self.font_family, 12)
        )

        self.progress_label.pack(side="right", padx=10)

        self.left_panel = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.left_panel.grid(row=1, column=0, sticky="nsew")
        self.left_panel.grid_columnconfigure(0, weight=1)
        self.left_panel.grid_rowconfigure(0, weight=1)    # the sidebar takes all spare height

        self.left = LeftSidebar(
            self.left_panel,
            plist_fromFile=self.playlists,
            songs=self.songs,
            width=LEFT_SIDEBAR_WIDTH
        )
        self.left.grid(row=0, column=0, sticky="nsew")

        self.fps_label = ctk.CTkLabel(self.left_panel, text="FPS: 0")
        self.fps_label.grid(row=1, column=0, sticky="w", padx=10, pady=(5, 0))

        self.dt_label = ctk.CTkLabel(self.left_panel, text="")
        self.dt_label.grid(row=2, column=0, sticky="w", padx=10, pady=(0, 5))

        self.main = MainPanel(self)
        self.main.grid(row=1, column=1, sticky="nsew", padx=5, pady=5)

        self.right = RightSidebar(self, width=self.get_right_sidebar_width())
        self.right.grid(row=1, column=2, sticky="nsew")

        self.running = True
        self.last_frame = time.perf_counter()
        self.after(0, self.heartbeat)
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.bind("<Configure>", self.on_resize, add="+")

        self._start_media_keys()

    # helpers

    def _start_media_keys(self):
        actions = {
            keyboard.Key.media_play_pause: "toggle",
            keyboard.Key.media_next: "next",
            keyboard.Key.media_previous: "previous",
        }

        def on_press(key):
            action = actions.get(key)
            if action:
                self.media_queue.put(action)

        self.media_listener = keyboard.Listener(on_press=on_press)
        self.media_listener.daemon = True
        self.media_listener.start()


    def _handle_media_keys(self):
        while not self.media_queue.empty():
            action = self.media_queue.get()

            if self.player is None:
                continue   # nothing loaded yet, so there's nothing to control

            if action == "toggle":
                self.music_control._toggle_playback()
            elif action == "next":
                self.forward()
            elif action == "previous":
                self.rewind()

    def start_liked_play_timer(self, song_id: str):
        self.stop_liked_play_timer()

        self.liked_play_song_id = song_id
        self.liked_play_elapsed = 0.0
        self.liked_play_counted = False

        self.resume_liked_play_timer()


    def resume_liked_play_timer(self):
        if self.liked_play_counted:
            return

        if self.liked_play_song_id is None:
            return

        self.liked_play_started_at = time.monotonic()
        self.liked_play_after_id = self.after(
            250,
            self._check_liked_play_timer
        )

    
    def shuffle_songs(self) -> list[str]:
        """Return a shuffled list of songs."""
        self.songQueue = list(self.songs)
        random.shuffle(self.songQueue)
        return self.songQueue


    def _check_liked_play_timer(self):
        if not self.is_playing:
            self.pause_liked_play_timer()
            return

        elapsed = time.monotonic() - self.liked_play_started_at
        self.liked_play_elapsed += elapsed
        self.liked_play_started_at = time.monotonic()

        if self.liked_play_elapsed >= 10:
            self.increment_liked_plays(self.liked_play_song_id)
            self.liked_play_counted = True
            self.liked_play_after_id = None
            return

        self.liked_play_after_id = self.after(
            250,
            self._check_liked_play_timer
        )


    def pause_liked_play_timer(self):
        if self.liked_play_started_at is not None:
            self.liked_play_elapsed += (
                time.monotonic() - self.liked_play_started_at
            )
            self.liked_play_started_at = None

        if self.liked_play_after_id is not None:
            self.after_cancel(self.liked_play_after_id)
            self.liked_play_after_id = None


    def stop_liked_play_timer(self):
        self.pause_liked_play_timer()

        self.liked_play_song_id = None
        self.liked_play_elapsed = 0.0
        self.liked_play_counted = False


    def get_right_sidebar_width(self):
        width = self.winfo_width()

        if width < 400:
            return 0

        if width < 800:
            return 140

        return int(width * 0.25)
    

    def register_song_tree(self, tree: ttk.Treeview):
        """Register a song table with the global event handlers."""

        if tree not in self.song_trees:
                self.song_trees.append(tree)
                tree.bind("<Destroy>", lambda e, t=tree: self._forget_song_tree(t), add="+")

        tree.bind(
            "<<TreeviewSelect>>",
            self._on_song_selected,
            add="+"
        )

        tree.bind(
            "<Double-1>",
            self._on_song_double_click,
            add="+"
        )

    
    def _forget_song_tree(self, tree: ttk.Treeview):
        if tree in self.song_trees:
            self.song_trees.remove(tree)


    def _on_song_selected(self, event):
        """Handle single-click song selection."""

        tree = event.widget
        selection = tree.selection()

        if not selection:
            return

        song_id = str(selection[0])

        if song_id not in self.songs:
            return

        self.selected_song_id = song_id

        song = self.songs[song_id]

        lg.info(
            f"Selected: {song['name']} - {song['artist']}"
        )


    def _on_song_double_click(self, event):
        """Handle double-click playback."""

        tree = event.widget

        # Find which row was double-clicked.
        song_id = tree.identify_row(event.y)
        self.song_ID = song_id

        if not song_id:
            return

        song_id = str(song_id)

        if song_id not in self.songs:
            return

        tree.selection_set(song_id)
        tree.focus(song_id)

        self.selected_song_id = song_id

        # Start/restart playback.
        self.play_song(song_id)

    def _get_screen_dim(self):
        return self.winfo_screenwidth(), self.winfo_screenheight()

    def _check_newUser(self) -> bool:
        return not io.Read().read()["songs"]

    # playback

    def save_library(self):
        data = io.Read().read()

        for song in self.songs.values():
            # Migrate old play counts if present.
            old_plays = song.pop("plays", None)

            song.setdefault(
                "totalplays",
                old_plays if old_plays is not None else 0
            )

            song.setdefault("likedplays", 0)

        data["songs"] = self.songs
        io.Write().write(data)

    def set_song_rating(self, song_id: str, rating: int | None):
        if song_id not in self.songs:
            return

        if rating is not None and rating not in range(1, 6):
            return

        self.songs[song_id]["rating"] = rating
        self.save_library()

        # Update the rating cell in any currently open song tables.
        for tree in getattr(self, "song_trees", []):
            if tree.winfo_exists() and "rating" in tree["columns"]:
                if tree.exists(song_id):
                    tree.set(
                        song_id,
                        "rating",
                        format_rating(rating) if rating is not None else "-"
                    )

        lg.info(
            f"Rated {self.songs[song_id]['name']}({song_id}): "
            f"{rating}/5" if rating is not None
            else f"Removed rating for {self.songs[song_id]['name']}"
        )

    def redownload_song(self, song_id: str):
        if song_id not in self.songs:
            return

        song = self.songs[song_id]

        self.tlw_redl = ctk.CTkToplevel(self)
        self.tlw_redl.title(f"Redownload {song['name']}")
        self.tlw_redl.geometry("400x300")
        self.tlw_redl.resizable(False, False)
        self.tlw_redl.grab_set()
        self.tlw_redl.transient(self)
        self.tlw_redl.focus_force()

        ctk.CTkLabel(
            self.tlw_redl,
            text=f"Redownload {song['name']} - {song['artist']}",
            font=(self.font_family, 24),
            wraplength=350
        ).pack(pady=20)

        ctk.CTkLabel(
            self.tlw_redl,
            text="Enter YouTube link to redownload the song, or leave blank to use the original link.",
            font=(self.font_family, 14),
            wraplength=350
        ).pack(pady=10)

        link_entry = ctk.CTkEntry(
            self.tlw_redl,
            placeholder_text="Enter YouTube link here",
            width=300
        )
        link_entry.pack(pady=10)

        go_B = ctk.CTkButton(
            self.tlw_redl,
            text="Redownload",
            command=lambda: self._redownload_song(song_id, link_entry.get().strip())
        )
        go_B.pack(pady=10)

    def _redownload_song(self, song_id: str|None, link: str, song_isNew=False):
        if song_id is None:
            numeric_ids = [
                int(str(key)) for key in self.songs
                if str(key).isdigit()
            ]
            song_id = str(max(numeric_ids, default=999) + 1)
        else:
            song_id = str(song_id)

        if not song_isNew and song_id not in self.songs:
            return

        song = None if song_isNew else self.songs[song_id]
        self.info = None

        def redownload(on_finished: Callable):
            """
            Redownloads song using link provided
            """

            folder_path = Path("downloads")
            folder_path.mkdir(parents=True, exist_ok=True)

            filename = yt_dlp.utils.sanitize_filename(
                str(song_id)
            )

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
            }

            last_error = None
            
            for label, extra in sound._cookie_attempts():
                if label == "cookies.txt":
                    lg.info(f"Using {label}")
        
                else:
                    lg.warning(f"Using {label}")
                    
                try:
                    with yt_dlp.YoutubeDL({**base_opts, **extra}) as ydl:
                        self.info = ydl.extract_info(link, download=True)
    
                        break
        
                except yt_dlp.utils.YoutubeDLError as e:
                    last_error = e
                    lg.warning(f"Download with {label} failed: {e}")
        
            else:
                raise last_error
        
            return on_finished()

        if link:
            try:
                self.tlw_redl.destroy()

            except AttributeError:
                pass

            def on_finished(failed: list[dict] | None = None):
                if failed:
                    self.tlw = tlw(self, "200x200")
                    ctk.CTkLabel(self.tlw,
                        text=f"Failed to redownload {failed[0]['title']} - {failed[0]['artist']}"
                    ).pack()

                    ctk.CTkButton(self.tlw, text="OK", command=self.tlw.destroy)
                    return

                if not song_isNew:
                    self.tlw = tlw(self, "200x200")
                    ctk.CTkLabel(self.tlw,
                        text=f"Successfully redownloaded {song['name']} - {song['artist']}"
                    ).pack()

                    ctk.CTkButton(self.tlw, text="OK", command=self.tlw.destroy)

                else:
                    info = self.info
                    if not isinstance(info, dict):
                        raise RuntimeError("YouTube returned no song metadata")

                    name = info.get("track") or info.get("title")
                    if not name:
                        raise RuntimeError("YouTube returned no song title")

                    artist = (
                        info.get("artist") or info.get("album_artist")
                        or info.get("creator") or info.get("uploader") or "Unknown"
                    )

                    metadata = {}

                    try:
                        itunes = sound.GetAudioMetadata()
                        metadata = itunes.search_song(
                            name=name,
                            artist=artist,
                            song_id=str(song_id)
                        ) or {}
                    except Exception as error:
                        lg.warning(
                            f"iTunes lookup failed for {name} - {artist}; "
                            f"using YouTube metadata: {error}"
                        )

                    currentDt = dt.today()
            
                    dateAdded = currentDt.date()
                    timeAdded = currentDt.time()

                    loc = get_system_locale()

                    parsed_dt = (
                        f"{bd.format_date(dateAdded, locale=loc)}|"
                        f"{timeAdded.strftime('%X')}"
                    )

                    print(metadata)

                    song = {
                        "name": name,
                        "artist": artist,
                        "album": metadata.get("album") or info.get("album"),
                        "coverImg": metadata.get("coverImg") or info.get("thumbnail"),
                        "rating": None,
                        "totalplays": 0,
                        "likedplays": 0,
                        "added": parsed_dt,
                        "genre": metadata.get("genre") or info.get("genre"),
                        "duration_ms": (
                            metadata.get("duration_ms")
                            if metadata.get("duration_ms") is not None
                            else (
                                int(info["duration"] * 1000)
                                if info.get("duration") is not None
                                else None
                            )
                        ),
                    }

                    print(song)

                    previous_song = self.songs.get(song_id)
                    self.songs[song_id] = song
                    try:
                        self.save_library()
                    except Exception:
                        if previous_song is None:
                            self.songs.pop(song_id, None)
                        else:
                            self.songs[song_id] = previous_song
                        raise

                    self.newUser = False
                    self.main.refresh_songs_if_visible()

                    self.newSongWindow.destroy()

                    self.tlw = tlw(self, "200x200")
                    ctk.CTkLabel(
                        self.tlw,
                        text="Successfully downloaded!"
                    ).pack()
                    ctk.CTkButton(
                        self.tlw,
                        text="OK",
                        command=self.tlw.destroy
                    ).pack(pady=10)
                

            redownload(on_finished=on_finished)
            return

        else:
            # fallback to default url
            ...

    def edit_song_metadata(self, song_id: str):
        song_id = str(song_id)
        if song_id not in self.songs:
            lg.warning(f"Cannot edit metadata: song ID {song_id} not found")
            return

        song = self.songs[song_id]

        self.tlw_editSong = ctk.CTkToplevel(self)
        self.tlw_editSong.title(f"Edit metadata for {song['name']}")
        self.tlw_editSong.geometry("520x600")
        self.tlw_editSong.resizable(False, False)
        self.tlw_editSong.transient(self)
        self.tlw_editSong.grab_set()
        self.tlw_editSong.focus_set()

        sframe = ctk.CTkScrollableFrame(
            self.tlw_editSong,
            width=500,
            height=580
        )
        sframe.pack(fill="both", expand=True)

        ctk.CTkLabel(
            sframe,
            text=f"Edit metadata for {song['name']} - {song['artist']}",
            font=(self.font_family, 22),
            wraplength=450
        ).pack(pady=(16, 8))

        ctk.CTkLabel(
            sframe,
            text="Leave blank to keep current value:",
            font=(self.font_family, 14),
            wraplength=450
        ).pack(pady=(0, 12))

        self.tlw_editSong.metadata_vars = {}
        self.tlw_editSong.metadata_entries = {}

        metadata_fields = (
            ("name", "Enter new song name", song["name"]),
            ("artist", "Enter new artist name", song["artist"]),
            ("album", "Enter new album name", song["album"]),
            ("genre", "Enter new genre", song["genre"]),
            ("coverImg", "Enter new cover image URL", song["coverImg"]),
        )

        for field, placeholder, current in metadata_fields:
            variable = ctk.StringVar(master=self.tlw_editSong, value="")
            entry = ctk.CTkEntry(
                sframe,
                placeholder_text=f"{placeholder} (current: {current})",
                width=420
            )
            entry.pack(pady=8)

            self.tlw_editSong.metadata_entries[field] = entry
            self.tlw_editSong.metadata_vars[field] = variable

        self.tlw_editSong.metadata_status = ctk.CTkLabel(
            sframe,
            text="",
            font=(self.font_family, 12),
            wraplength=450
        )
        self.tlw_editSong.metadata_status.pack(pady=(4, 8))

        ctk.CTkButton(
            sframe,
            text="Save changes",
            command=lambda: self._save_song_metadata(song_id)
        ).pack(pady=(4, 16))

    def _save_song_metadata(self, song_id: str):
        song_id = str(song_id)
        if song_id not in self.songs:
            lg.warning(f"Cannot save metadata: song ID {song_id} not found")
            return False

        dialog = getattr(self, "tlw_editSong", None)
        if dialog is None or not dialog.winfo_exists():
            return False

        song = self.songs[song_id]
        updates = {}
        for field, entry in dialog.metadata_entries.items():
            value = entry.get().strip()
            if value:
                updates[field] = value

        missing = object()
        previous_values = {
            field: song.get(field, missing)
            for field in updates
        }
        cover_changed = (
            "coverImg" in updates
            and previous_values["coverImg"] != updates["coverImg"]
        )
        song.update(updates)

        try:
            self.save_library()
        except Exception as error:
            for field, previous_value in previous_values.items():
                if previous_value is missing:
                    song.pop(field, None)
                else:
                    song[field] = previous_value
            dialog.metadata_status.configure(
                text=f"Could not save metadata: {error}"
            )
            lg.error(f"Failed to save metadata for song {song_id}: {error}")
            return False

        self.update_song_trees(song_id)

        if cover_changed:
            _thumb_cache.pop(song_id, None)
            for tree in self.song_trees:
                if not tree.exists(song_id):
                    continue

                playlist = tree.master
                images = getattr(playlist, "_images", None)
                pool = getattr(playlist, "_pool", None)
                fetch_thumbnail = getattr(playlist, "_fetch", None)
                if images is None or pool is None or fetch_thumbnail is None:
                    continue

                images.pop(song_id, None)
                tree.item(song_id, image=playlist._placeholder)
                cover_url = song.get("coverImg")
                if cover_url:
                    pool.submit(fetch_thumbnail, song_id, cover_url)

        if getattr(self, "current_song_id", None) == song_id:
            self.music_control.update_song_info(song_id)

        dialog.destroy()
        return True

    def add_song_to_playlist(self, song_id, playlist_name):
        if playlist_name not in self.playlists:
            return

        if song_id not in self.playlists[playlist_name]:
            self.playlists[playlist_name].append(song_id)

        data = io.Read().read()
        data["playlists"] = self.playlists
        io.Write().write(data)

    def increment_song_plays(self, song_id: str):
        if song_id not in self.songs:
            return

        song = self.songs[song_id]
        song["totalplays"] = song.get("totalplays", 0) + 1

        self.save_library()
        self.update_song_trees(song_id)


    def increment_liked_plays(self, song_id: str):
        if song_id not in self.songs:
            return

        song = self.songs[song_id]
        song["likedplays"] = song.get("likedplays", 0) + 1

        self.save_library()
        self.update_song_trees(song_id)


    def _song_cells(self, song_id: str) -> dict[str, str]:
        song = self.songs[song_id]
        duration = song.get("duration_ms")
        rating = song.get("rating")

        return {
            "song": Library.truncate_text(song.get("name", "Unknown")),
            "artist": Library.truncate_text(song.get("artist", "Unknown")),
            "album": Library.truncate_text(song.get("album") or "-"),
            "time": format_duration(duration) if duration is not None else "-",
            "rating": format_rating(rating) if rating is not None else "-",
            "plays": f"{song.get('likedplays', 0)}({song.get('totalplays', 0)})",
        }


    def update_song_trees(self, song_id: str):
        if song_id not in self.songs:
            return

        cells = self._song_cells(song_id)

        for tree in self.song_trees:
            if not tree.exists(song_id):
                continue

            # Only touch columns this tree actually has ("rank" is left alone).
            for column in tree["columns"]:
                if column in cells:
                    tree.set(song_id, column, cells[column])

    def play_song(self, song_id: str):
        self.import_progress.configure(
            text=""
        )

        if song_id not in self.songs:
            lg.warning(f"Song ID {song_id} not found in library")
            return

        song = self.songs[song_id]
        name = song["name"]
        artist = song["artist"]

        lg.info(f"Playing: {name} - {artist}")

        try:
            lg.debug(self.shuffle)
            self.player = sound.Play(song_id, self.songs, self.songQueue)
            if self.player._started:
                self.increment_song_plays(song_id)
                self.start_liked_play_timer(song_id)

            self.current_song_id = song_id
            self.music_control.song_ID = song_id

            self.music_control.update_song_info(song_id)
            self.is_playing = True

            self.music_control.play_button.configure(
                image=self.music_control.pause_icon
            )

        except Exception as e:
            lg.error(f"Failed to play {name} - {artist}: {e}")
            self.import_progress.configure(
                text=f"Failed to play {name} - {artist}: {e}"
            )


    def pause_song(self):
        if not self.is_playing or self.player is None:
            return

        self.player.pause()
        self.is_playing = False

        self.pause_liked_play_timer()

        self.music_control.play_button.configure(
            image=self.music_control.play_icon
        )


    def resume_song(self):
        if self.player is None or self.current_song_id is None:
            return

        self.player.unpause()
        self.is_playing = True

        self.resume_liked_play_timer()

        self.music_control.play_button.configure(
            image=self.music_control.pause_icon
        )


    def rewind(self):
        self.player.rewind()
        self._sync_current_song()

    def forward(self):
        self.player.forward()
        self._sync_current_song()

    def seek(self, seconds: float):
        if self.player is None:
            return
        self.player.seek(seconds)

    def _sync_current_song(self):
        song_id = str(self.player.song_ID)

        if song_id == self.current_song_id:
            return  # rewind just restarted the same song

        self.current_song_id = song_id
        if self.player._started:
            self.increment_song_plays(song_id)
            self.start_liked_play_timer(song_id)

        self.music_control.song_ID = song_id
        self.music_control.update_song_info(song_id)

        self.is_playing = True
        self.music_control.play_button.configure(
            image=self.music_control.pause_icon
        )

    def _check_track_end(self):
        if self.player is None or not self.player.finished:
            return

        # Loop song: restart the same track.
        if self.loop == 1:
            self.player.seek(0.0)
            return

        queue = self.player.queue
        at_end_of_list = bool(queue) and str(self.player.song_ID) == queue[-1]

        # Loop off: the list has run out, so cue the last song at 0:00, paused.
        if at_end_of_list and self.loop == -1:
            self.player.seek(0.0)
            self.pause_song()
            return

        # Otherwise carry on. Play.forward() wraps round to the first song,
        # which is exactly what "loop whole" (0) needs.
        self.forward()


    # downloads

    def start_downloads(self, songs: list[dict], on_finished=None):
        updates = queue.Queue()

        self.progress_label.configure(
            text=f"Downloading 0/{len(songs)}"
        )

        threading.Thread(
            target=self._download_all,
            args=(songs, updates),
            daemon=True
        ).start()

        self._poll_downloads(
            updates,
            time.perf_counter(),
            on_finished
        )


    def _download_all(self, songs: list[dict], updates: queue.Queue):
        """Download multiple songs concurrently."""

        total = len(songs)
        skipped = 0
        failed = 0
        failed_songs: list[dict] = []

        def download_one(song):
            search = f'{song["title"]} {song["artist"]}'
            song_id = str(song["song_id"])

            start = time.perf_counter()

            result = sound.download(
                search,
                song_id=song_id
            )

            elapsed = time.perf_counter() - start

            lg.info(
                f'Downloaded {song["title"]} ({song_id}) - {song["artist"]} '
                f'in {elapsed:.2f}s'
            )

            return result

        if total == 0:
            updates.put((0, 0, 0, 0, []))
            return

        workers = min(self.MAX_WORKERS, total)

        with ThreadPoolExecutor(max_workers=workers) as executor:

            # Submit all downloads immediately.
            futures = {
                executor.submit(download_one, song): song
                for song in songs
            }

            # Process each result as soon as it finishes.
            for done, future in enumerate(as_completed(futures), start=1):
                song = futures[future]

                try:
                    result = future.result()

                    if not result:
                        skipped += 1

                except Exception as e:
                    failed += 1
                    failed_songs.append(song)

                    lg.error(
                        f"Couldn't download "
                        f'{song["title"]} - {song["artist"]}: {e}'
                    )

                # Update GUI progress.
                updates.put((
                    done,
                    total,
                    skipped,
                    failed,
                    list(failed_songs)
                ))

    @staticmethod
    def _format_time(seconds: float) -> str:
        minutes, secs = divmod(round(seconds), 60)
        hours, minutes = divmod(minutes, 60)
        if hours:
            return f"{hours}h {minutes:02}m"
        return f"{minutes}m {secs:02}s"

    def _poll_downloads(self, updates: queue.Queue, start: float, on_finished=None):
        finished = False
        failed_songs = []

        while not updates.empty():
            done, total, skipped, failed, failed_songs = updates.get()
            finished = done == total
            elapsed = time.perf_counter() - start

            if finished:
                status = f"Finished {done}/{total} in {self._format_time(elapsed)}"
            else:
                downloaded = done - skipped
                eta = (self._format_time(elapsed / downloaded * (total - done))
                       if downloaded else "calculating...")
                status = f"Downloading {done}/{total}, ETA {eta}"

            self.progress_label.configure(text=f"{status} ({skipped} skipped, {failed} failed)")

        if not finished:
            self.after(200, self._poll_downloads, updates, start, on_finished)
        elif on_finished:
            on_finished(failed_songs)
            self.progress_label.destroy()  # remove the progress label

    # window

    def on_resize(self, event):
        if event.widget is not self:
            return

        width = event.width

        if width < 900 or not self.right_visible:
            self.right.grid_remove()
            self.grid_columnconfigure(2, minsize=0)

        else:
            right_width = self.get_right_sidebar_width()

            self.grid_columnconfigure(
                2,
                minsize=right_width
            )

            self.right.configure(width=right_width)
            self.right.grid()

    def on_close(self):
        self.media_listener.stop()
        self.running = False
        self.destroy()

    def heartbeat(self):
        if not self.running:
            return

        frame_start = time.perf_counter()
        dt = frame_start - self.last_frame
        self.last_frame = frame_start

        self.update_gui(dt)

        elapsed = time.perf_counter() - frame_start
        self.after(max(1, round((self.FRAME_TIME - elapsed) * 1000)), self.heartbeat)

    def update_gui(self, dt: float):
        from datetime import datetime
        self._handle_media_keys()
        self._check_track_end()
        self.fps_label.configure(text=f"FPS: {1 / dt if dt > 0 else 0:.1f}")
        self.dt_label.configure(text=f"{datetime.now().strftime('%X')}\n{datetime.now().strftime('%d/%m/%Y')}")

        self.left.update_frame(dt)
        self.main.update_frame(dt)
        self.right.update_frame(dt)

    def set_responsive_size(self):
        width = int(self.winfo_screenwidth() * 0.8)
        height = int(self.winfo_screenheight() * 0.8)
        self.geometry(f"{width}x{height}")


    def toggle_left(self):
        self.left_visible = not self.left_visible

        if self.left_visible:
            self.grid_columnconfigure(0, minsize=LEFT_SIDEBAR_WIDTH if self.left_visible else 0)
            self.left_panel.grid()
        else:
            self.left_panel.grid_remove()
            self.grid_columnconfigure(0, minsize=0)

    def toggle_right(self):
        self.right_visible = not self.right_visible

        if self.right_visible and self.winfo_width() >= 900:
            self.grid_columnconfigure(
                2,
                minsize=self.get_right_sidebar_width()
            )
            self.right.grid()
        else:
            self.right.grid_remove()
            self.grid_columnconfigure(2, minsize=0)


    # creation


    def add_playlist(self, songs: list[str]):
        """Add a new playlist to the library and save it."""

        data = io.Read().read()
        playlists = data.get("playlists") or {}

        print(f"Existing playlists: {list(playlists.keys())}")
        print(playlists)

        self.newPLWindow = ctk.CTkToplevel(self)
        self.newPLWindow.title("New Playlist")

        self.newPLWindow.geometry("250x200")

        # disable resizing
        self.newPLWindow.resizable(False, False)

        self.newPLWindow.grab_set()  # Make the window modal
        self.newPLWindow.transient(self)  # Keep it on top of the main window
        self.newPLWindow.focus_force()  # Force focus on the new window

        ctk.CTkLabel(
            self.newPLWindow,
            text="New Playlist",
            font=(self.font_family, 36)
        ).grid(row=0, column=0, columnspan=2, pady=(20, 10))

        self.playlist_name_entry = ctk.CTkEntry(
            self.newPLWindow,
            placeholder_text="Enter playlist name...",
            font=(self.font_family, 16)
        )
        self.playlist_name_entry.grid(row=1, column=0, columnspan=2, pady=10, padx=20)

        self.create_playlist_button = ctk.CTkButton(
            self.newPLWindow,
            text="Create Playlist",
            command=self._create_playlist
        )
        self.create_playlist_button.grid(row=2, column=0, columnspan=2, pady=10)

        self.newPLWindow.wait_window()  # Wait until the window is closed


    def add_song(self):
        self.newSongWindow = ctk.CTkToplevel(self)
        self.newSongWindow.title("New Song")

        self.newSongWindow.geometry("600x500")

        self.newSongWindow.resizable(False, False)

        self.newSongWindow.grab_set()  # Make the window modal
        self.newSongWindow.transient(self)  # Keep it on top of the main window
        self.newSongWindow.focus_force()  # Force focus on the new window

        ctk.CTkLabel(
            self.newSongWindow,
            text="New Song",
            font=(self.font_family, 36)
        ).grid(row=0, column=0, columnspan=2, pady=(20, 10))

        self.song_name_entry = ctk.CTkEntry(
            self.newSongWindow,
            width=400,
            placeholder_text="Enter song url from YouTube...",
            font=(self.font_family, 16)
        )
        self.song_name_entry.grid(row=1, column=0, columnspan=2, pady=10, padx=20)

        self.create_song_button = ctk.CTkButton(
            self.newSongWindow,
            text="Download Song",
            command=self._add_song
        )
        self.create_song_button.grid(row=2, column=0, columnspan=2, pady=10)

        self.progress_label = ctk.CTkLabel(
            self.newSongWindow,
            text="Press Download Song to start downloading the song.",
            font=(self.font_family, 12)
        )
        self.progress_label.grid(row=3, column=0, columnspan=2, pady=10)

        self.wait_window(self.newSongWindow)  # Wait until the window is closed
        self.newSongWindow.destroy()  # Destroy the window


    def _add_song(self):
        song_url = self.song_name_entry.get().strip()
        s = Setup(self)

        if not song_url:
            lg.debug("No song URL provided.")
            return

        if _:=s._check_link(song_url, "www.youtube.com"): # returns not None if the link is invalid
            lg.debug(f"Invalid song URL: {song_url} -- {_}")
            return

        lg.debug(f"Valid song URL: {song_url}")

        self.progress_label.configure(
            text="Link is valid. Downloading..."
        )

        try:
            self._redownload_song(song_id=None, link=song_url, song_isNew=True)
        except Exception as error:
            lg.exception("New song download failed")
            self.progress_label.configure(text=f"Download failed: {error}")


    def remove_song(self, song_id: str):
        if song_id not in self.songs:
            return

        del self.songs[song_id]

        data = io.Read().read()
        data["songs"] = self.songs
        io.Write().write(data)

        self.main.refresh_songs_if_visible()


    def _create_playlist(self):
        playlist_name = self.playlist_name_entry.get().strip()

        if not playlist_name:
            return

        data = io.Read().read()
        playlists = data.get("playlists") or {}

        playlists[playlist_name] = []

        data["playlists"] = playlists
        io.Write().write(data)

        self.playlists = playlists
        self.left.playlists_data = playlists
        self.left.refresh_playlists()
        self.newPLWindow.destroy()


    def open_playlist(self, playlist_name):
        self.main.show_playlist(playlist_name)


    # playlist control


    def remove_playlist(self, playlist_name):
        data = io.Read().read()
        playlists = data.get("playlists") or {}

        if playlist_name in playlists:
            del playlists[playlist_name]

        data["playlists"] = playlists
        io.Write().write(data)

        self.playlists = playlists
        self.left.playlists_data = playlists
        self.left.refresh_playlists()


    def rename_playlist(self, name):
        data = io.Read().read()
        playlists = data.get("playlists") or {}
        if name not in playlists:
            return

        self.tlw_changeName = ctk.CTkToplevel(self)
        self.tlw_changeName.title(f"Change name of {name}")
        self.tlw_changeName.geometry("400x300")
        self.tlw_changeName.resizable(False, False)
        self.tlw_changeName.grab_set()
        self.tlw_changeName.transient(self)
        self.tlw_changeName.focus_force()

        ctk.CTkLabel(
            self.tlw_changeName,
            text=f"Change name of {name}",
            font=(self.font_family, 24),
            wraplength=350
        ).pack(pady=20)

        ctk.CTkLabel(
            self.tlw_changeName,
            text="Enter new name:",
            font=(self.font_family, 16)
        ).pack(pady=10)

        newName = ctk.CTkEntry(
            self.tlw_changeName,
            placeholder_text=name,
            width=250,
            font=(self.font_family, 16)
        )
        newName.pack(pady=10)

        def on_confirm():
            new_name = newName.get().strip()
            if not new_name:
                ctk.CTkLabel(
                    self.tlw_changeName,
                    text="New name cannot be empty.",
                    font=(self.font_family, 14),
                    fg_color="transparent",
                    text_color="red"
                ).pack(pady=10)

                return

            if new_name == name:
                ctk.CTkLabel(
                    self.tlw_changeName,
                    text="New name is the same as the old name.",
                    font=(self.font_family, 14),
                    fg_color="transparent",
                    text_color="red"
                ).pack(pady=10)

                return

            data = io.Read().read()
            playlists = data.get("playlists") or {}

            if name in playlists:
                playlists[new_name] = playlists.pop(name)

            data["playlists"] = playlists
            io.Write().write(data)

            self.playlists = playlists
            self.left.playlists_data = playlists
            self.left.refresh_playlists()

            return self.tlw_changeName.destroy()

        ctk.CTkButton(
            self.tlw_changeName,
            text="Confirm",
            command=on_confirm,
            font=(self.font_family, 16)
        ).pack(pady=10)

        self.left.refresh_playlists()


    def add_songs_to_playlist(self, playlist_name: str):
        if playlist_name not in self.playlists:
            return

        self.s = Setup(self)

        self.tlw_AddSong = ctk.CTkToplevel(self)
        self.tlw_AddSong.title(f"Add Songs to {playlist_name}")
        self.tlw_AddSong.geometry("400x300")
        self.tlw_AddSong.resizable(False, False)
        self.tlw_AddSong.grab_set()
        self.tlw_AddSong.transient(self)
        self.tlw_AddSong.focus_force()

        # Store selected songs by their unique IDs
        self.finalsongs: dict[str, dict] = {}

        # Give SongTable the format it expects, while retaining each song ID
        songs = [
            {
                **song,
                "title": song["name"],
                "_song_id": song_id
            }
            for song_id, song in self.songs.items()
        ]

        self.tlw_AddSong.song_listbox = SongTable(
            self.tlw_AddSong,
            songs=songs
        )

        self.tlw_AddSong.song_listbox.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=10
        )

        # Add songs to the temporary selection
        def add_songs(chosen: list[dict]):
            for song in chosen:
                song_id = song["_song_id"]
                self.finalsongs[song_id] = song

            lg.info(f"{len(self.finalsongs)} songs currently selected")

        # Select every song and add it to the temporary selection
        def add_all():
            table = self.tlw_AddSong.song_listbox

            for var, _ in table.rows:
                var.set(True)

            add_songs(table.get_selected())

        # Commit the temporary selection to the playlist
        def on_confirm():
            if not self.finalsongs:
                lg.info("No songs selected")
                return

            confirm.configure(state="disabled")

            playlist = self.playlists[playlist_name]

            added = 0

            for song_id in self.finalsongs:
                if song_id not in playlist:
                    playlist.append(song_id)
                    added += 1

            # Save the updated playlists
            data = io.Read().read()
            data["playlists"] = self.playlists
            io.Write().write(data)

            lg.info(f"Added {added} songs to playlist {playlist_name}")

            self.tlw_AddSong.destroy()

        # Selection controls
        
        button_frame = ctk.CTkFrame(self.tlw_AddSong, fg_color="transparent")
        button_frame.pack(fill="x", padx=10, pady=(0, 10))

        # Add selected songs
        ctk.CTkButton(
            button_frame,
            text="Add selected",
            command=lambda: add_songs(
                self.tlw_AddSong.song_listbox.get_selected()
            )
        ).pack(side="left", expand=True, padx=5)

        # Add every song
        ctk.CTkButton(
            button_frame,
            text="Add all",
            command=add_all
        ).pack(side="left", expand=True, padx=5)

        # Continue and commit selection
        confirm = ctk.CTkButton(
            button_frame,
            text="Continue",
            command=on_confirm
        )
        confirm.pack(side="left", expand=True, padx=5)


class MusicControl(ctk.CTkFrame):
    TOOLBAR_TEXT_GAP = 12
    master_volume = 1 / 3

    def __init__(self, master, *args, **kwargs):
        super().__init__(master, *args, **kwargs)

        self.is_playing = False
        self.theme_text_colour = 'purple'

        self.app = self.winfo_toplevel()
        self.configure(fg_color="transparent")

        # init icons in order

        self.rewind_icon = self._load_icon("skip-back", 20, self.theme_text_colour)

        self.play_icon = self._load_icon("play", 24, self.theme_text_colour)
        self.pause_icon = self._load_icon("pause", 24, self.theme_text_colour)

        self.next_icon = self._load_icon("skip-forward", 20, self.theme_text_colour)

        self.volume_slider = ctk.CTkSlider(
            self.app.toolbar,
            from_=0,
            to=1,
            width=120,
            command=self.set_volume
        )

        self.volume_slider.set(1.0)
        self.volume_slider.pack(side="right", padx=20)

        self.loop0_icon = self._load_icon("repeat", 26, self.theme_text_colour)
        self.loop1_icon = self._load_icon("repeat-1", 26, self.theme_text_colour)
        self.notloop_icon = self._load_icon("repeat-off", 26, self.theme_text_colour)

        self.shuffle_on_icon = self._load_icon("shuffle", 26, "#22c55e")
        self.shuffle_off_icon = self._load_icon("shuffle", 26, "#ef4444")

        self.volume_icon = self._load_icon("volume-2", 24, self.theme_text_colour)
        self.mute_icon = self._load_icon("volume-x", 24, self.theme_text_colour)

        self.song_ID = None

        self.song_name_label, self.artist_label = self._init_song_info(
            self.app.toolbar,
            prefix="toolbar"
        )

        self._init_buttons()

        self.app.toolbar.bind("<Configure>", self._fit_toolbar_text, add="+")
        self.app.after_idle(self._fit_toolbar_text)


    def _fit_toolbar_text(self, event=None):
        toolbar_width = self.app.toolbar.winfo_width()
        if toolbar_width <= 1:
            return

        center = toolbar_width / 2
        controls_left = self.shuffle_button.winfo_x()
        left_edge = self.TOOLBAR_TEXT_GAP
        right_edge = min(
            toolbar_width - self.TOOLBAR_TEXT_GAP,
            controls_left - self.TOOLBAR_TEXT_GAP
        )
        available_width = max(1, int(right_edge - left_edge))
        right_space = controls_left - center - self.TOOLBAR_TEXT_GAP
        limit = min(available_width, max(150, int(2 * right_space)))
        text_center = min(
            max(center, left_edge + limit / 2),
            right_edge - limit / 2
        )

        if getattr(self, "_last_wrap", None) == limit:
            self.toolbar_song_info_frame.place_configure(
                relx=0,
                x=int(text_center)
            )
            return
        self._last_wrap = limit

        self.toolbar_song_info_frame.place_configure(
            relx=0,
            x=int(text_center),
            width=limit
        )
        self.song_name_label.configure(width=limit, wraplength=limit)
        self.artist_label.configure(width=limit, wraplength=limit)


    def set_volume(self, value):
        sound.set_volume(value)

        icon = self.mute_icon if float(value) == 0 else self.volume_icon
        self.volume_label.configure(image=icon)


    @staticmethod
    def _load_icon(name: str, size: int, color: str):
        """Load and render an SVG icon as a CTkImage."""

        icon_path = (
            Path(__file__).resolve().parent.parent
            / "assets"
            / "icons"
            / f"{name}.svg"
        )

        if not icon_path.exists():
            raise FileNotFoundError(f"Icon not found: {icon_path}")

        svg = icon_path.read_text(encoding="utf-8")
        svg = svg.replace("currentColor", color)

        png_data = cairosvg.svg2png(
            bytestring=svg.encode("utf-8"),
            output_width=size,
            output_height=size
        )

        image = Image.open(io_P.BytesIO(png_data))

        return ctk.CTkImage(
            light_image=image,
            dark_image=image,
            size=(size, size)
        )

    def _init_buttons(self):
        """
        Create and arrange volume buttons
        Place in REVERSE horizontal order
        """

        self.volume_label = ctk.CTkLabel(
            self.app.toolbar,
            image=self.volume_icon,
            text=""
        )

        self.volume_label.pack(side="right", padx=3, pady=5)


    def create_buttons(self, parent):
        self.controls_parent = parent

        self.button_group = ctk.CTkFrame(
            parent,
            fg_color="transparent"
        )
        self.button_group.pack(anchor="center")

        self.rewind_button = ctk.CTkButton(
            self.button_group,
            image=self.rewind_icon,
            text="",
            corner_radius=20,
            fg_color=("gray85", "gray20"),
            hover_color=("gray75", "gray30"),
            text_color=("gray10", "white"),
            command=self._rewind
        )
        self.rewind_button.grid(row=0, column=0, padx=4, pady=5)

        self.play_button = ctk.CTkButton(
            self.button_group,
            image=self.play_icon,
            text="",
            corner_radius=25,
            fg_color=("gray85", "gray20"),
            hover_color=("gray75", "gray30"),
            text_color=("gray10", "white"),
            command=self._toggle_playback
        )
        self.play_button.grid(row=0, column=1, padx=4, pady=5)

        self.next_button = ctk.CTkButton(
            self.button_group,
            image=self.next_icon,
            text="",
            corner_radius=20,
            fg_color=("gray85", "gray20"),
            hover_color=("gray75", "gray30"),
            text_color=("gray10", "white"),
            command=self._forward
        )
        self.next_button.grid(row=0, column=2, padx=4, pady=5)

        self.loop_button = ctk.CTkButton(
            self.app.toolbar,
            image=self.notloop_icon,
            text="",
            corner_radius=20,
            fg_color=("gray85", "gray20"),
            hover_color=("gray75", "gray30"),
            text_color=("gray10", "white"),
            command=self._toggle_loop
        )
        self.loop_button.pack(side='right', padx=3, pady=5)
    
        self.shuffle_button = ctk.CTkButton(
            self.app.toolbar,
            image=self.shuffle_off_icon,
            text="",
            corner_radius=20,
            fg_color=("gray85", "gray20"),
            hover_color=("gray75", "gray30"),
            text_color=("gray10", "white"),
            command=self._toggle_shuffle
        )
        self.shuffle_button.pack(side='right', padx=3, pady=5)

        self.app.after_idle(self.resize_controls)


    def resize_controls(self):
        if not hasattr(self, "controls_parent"):
            return

        width = self.app.winfo_width()

        # Scale with window width, capped at 44px.
        button_size = max(28, min(44, int(width * 0.035)))
        play_size = button_size + 8

        sizes = (button_size, play_size)

        if getattr(self, "_last_control_sizes", None) == sizes:
            return

        self._last_control_sizes = sizes

        # Scale the icons with the buttons.
        small_icon_size = int(button_size * 0.55)
        play_icon_size = int(play_size * 0.55)

        self.rewind_icon = self._load_icon(
            "skip-back", small_icon_size, self.theme_text_colour
        )

        self.next_icon = self._load_icon(
            "skip-forward", small_icon_size, self.theme_text_colour
        )

        self.play_icon = self._load_icon(
            "play", play_icon_size, self.theme_text_colour
        )

        self.pause_icon = self._load_icon(
            "pause", play_icon_size, self.theme_text_colour
        )

        self.rewind_button.configure(
            width=button_size,
            height=button_size,
            corner_radius=button_size // 2,
            image=self.rewind_icon
        )

        self.play_button.configure(
            width=play_size,
            height=play_size,
            corner_radius=play_size // 2,
            image=self.pause_icon if self.app.is_playing else self.play_icon
        )

        self.next_button.configure(
            width=button_size,
            height=button_size,
            corner_radius=button_size // 2,
            image=self.next_icon
        )

        self.loop_button.configure(
            width=button_size,
            height=button_size,
            corner_radius=button_size // 2,
            image=self._loop_icon()
        )

        self.shuffle_button.configure(
            width=button_size,
            height=button_size,
            corner_radius=button_size // 2,
            image=self._shuffle_icon()
        )

    def _init_song_info(self, parent, prefix=""):
        song_info_frame = ctk.CTkFrame(
            parent,
            fg_color="transparent"
        )

        if prefix == "toolbar":
            self.toolbar_song_info_frame = song_info_frame
            song_info_frame.place(
                relx=0.5,
                rely=0.5,
                anchor="center"
            )
        else:
            song_info_frame.pack(
                fill="x",
                padx=10,
                pady=(5, 10)
            )

        song_text_frame = ctk.CTkFrame(
            song_info_frame,
            fg_color="transparent"
        )
        song_text_frame.pack(fill="x", expand=True)

        name_label = ctk.CTkLabel(
            song_text_frame,
            text="Nothing Playing",
            font=(self.app.font_family, 20, "bold"),
            anchor="center",
            justify="center"
        )
        name_label.pack(fill="x")

        artist_label = ctk.CTkLabel(
            song_text_frame,
            text="",
            font=(self.app.font_family, 14),
            anchor="center",
            justify="center"
        )
        artist_label.pack(fill="x")

        return name_label, artist_label


    def update_song_info(self, song_id: str):
        self.song_ID = song_id
        song = self.app.songs[song_id]

        size = max(80, int(self.app.get_right_sidebar_width() * 0.9))
        url = song.get("coverImg")
        image = None

        if url:
            try:
                image = self._load_album_art(url, (size, size))
            except Exception as e:
                lg.warning(f"Couldn't load album art for {song['name']}: {e}")

        if image is None:
            image = self._placeholder_art((size, size))

        self.album_art_image = image
        self.app.right.album_art.configure(image=self.album_art_image)

        # Album is None for songs iTunes couldn't match.
        artist_text = " | ".join(filter(None, (song["artist"], song.get("album"))))

        # Toolbar
        self.song_name_label.configure(text=song["name"])
        self.artist_label.configure(text=artist_text)

        # Right sidebar
        self.app.right.song_name_label.configure(text=song["name"])
        self.app.right.artist_label.configure(text=artist_text) 


    def _load_album_art(self, url: str, size: tuple[int, int]):
        response = requests.get(url, timeout=10)
        response.raise_for_status()

        image = Image.open(io_P.BytesIO(response.content))
        self.app.right.album_art_image_original = image.copy()

        image = image.resize(size, Image.Resampling.LANCZOS)

        return ctk.CTkImage(
            light_image=image,
            dark_image=image,
            size=size
        )
    

    def _placeholder_art(self, size: tuple[int, int]):
        image = Image.new("RGB", (600, 600), "#2b2b2b")

        # Resizing reads album_art_image_original, so storing the placeholder
        # there keeps it scaling with the sidebar like real artwork.
        self.app.right.album_art_image_original = image

        image = image.resize(size, Image.Resampling.LANCZOS)
        return ctk.CTkImage(light_image=image, dark_image=image, size=size)
    

    def _toggle_playback(self):
        if self.app.is_playing:
            self.app.pause_song()

        else:
            song_id = self.app.selected_song_id

            if song_id is None:
                return

            self.app.resume_song()


    def _toggle_loop(self):
        # -1 (off) -> 0 (loop whole) -> 1 (loop song) -> -1
        self.app.loop = {-1: 0, 0: 1, 1: -1}[self.app.loop]
        self.loop_button.configure(image=self._loop_icon())


    def _loop_icon(self):
        return {
            -1: self.notloop_icon,
            0: self.loop0_icon,
            1: self.loop1_icon,
        }[self.app.loop]


    def _shuffle_icon(self):
        return self.shuffle_on_icon if self.app.shuffle else self.shuffle_off_icon

    def _toggle_shuffle(self):
        self.app.shuffle = not self.app.shuffle
        lg.info(f"Shuffle {'enabled' if self.app.shuffle else 'disabled'}")
        lg.info(f"Current song ID: {self.app.player.song_ID if self.app.player else None}")
        lg.info(f"Current shuffle state: {self.app.shuffle}")

        new_queue = (
            self.app.shuffle_songs()
            if self.app.shuffle
            else list(self.app.songs)
        )
        self.app.songQueue = new_queue

        if self.app.player:
            self.app.player.set_queue(new_queue)

        self.shuffle_button.configure(image=self._shuffle_icon())


    def _rewind(self):
        self.app.rewind()


    def _forward(self):
        self.app.forward()


class AutoHideScrollableFrame(ctk.CTkScrollableFrame):
    def __init__(self, master, delay: int = 3000, **kwargs):
        super().__init__(master, **kwargs)

        self.delay = delay
        self._hide_job = None
        self._bindings = []

        for event in ("<Motion>", "<MouseWheel>", "<B1-Motion>"):
            func_id = self.bind_all(event, self._on_activity, add="+")
            self._bindings.append((event, func_id))

        self._restart_timer()

    def _on_activity(self, event):
        if not self.winfo_exists():
            return

        # Ignore activity outside this frame and its children.
        if not str(event.widget).startswith(str(self)):
            return

        self._scrollbar.grid()
        self._restart_timer()

    def _restart_timer(self):
        if not self.winfo_exists():
            return

        if self._hide_job is not None:
            self.after_cancel(self._hide_job)

        self._hide_job = self.after(
            self.delay,
            self._hide_scrollbar
        )

    def _hide_scrollbar(self):
        self._hide_job = None

        if self.winfo_exists():
            self._scrollbar.grid_remove()

    def destroy(self):
        # Cancel any pending timer.
        if self._hide_job is not None:
            self.after_cancel(self._hide_job)
            self._hide_job = None

        # Remove only this instance's global event bindings.
        for event, func_id in self._bindings:
            self._unbind(("bind", "all", event), func_id)

        self._bindings.clear()

        super().destroy()


class Playlist(ctk.CTkFrame):
    def __init__(self, master, songs, **kwargs):
        super().__init__(master, **kwargs)

        self.app = self.winfo_toplevel()
        colours = apply_tree_style(self.app)

        self._images = {}                  # keeps PhotoImages alive
        self._results = queue.Queue()      # worker threads -> GUI thread
        self._pool = ThreadPoolExecutor(max_workers=4)
        self._poll_id = None

        self._placeholder = ImageTk.PhotoImage(
            Image.new("RGB", (THUMB_SIZE, THUMB_SIZE), colours["alternate"])
        )

        columns = ("song", "artist", "album", "time", "rating")

        self.tree = ttk.Treeview(
            self,
            columns=columns,
            show="tree headings",
            style="Art.Treeview",
            selectmode="browse"
        )

        headings = {
            "song": "Song",
            "artist": "Artist",
            "album": "Album",
            "time": "Time",
            "rating": "Rating",
        }

        widths = {
            "song": 240,
            "artist": 180,
            "album": 180,
            "time": 70,
            "rating": 100,
        }

        self.tree.heading("#0", text="")
        self.tree.column("#0", width=THUMB_SIZE + 24, minwidth=THUMB_SIZE + 24, stretch=False)

        for column in columns:
            self.tree.heading(column, text=headings[column], anchor="w")
            self.tree.column(
                column,
                width=widths[column],
                minwidth=60,
                anchor="w",
                stretch=column in ("song", "artist", "album")   # these share any spare width
            )

        self.tree.tag_configure("evenrow", background=colours["background"], foreground=colours["foreground"])
        self.tree.tag_configure("oddrow", background=colours["alternate"], foreground=colours["foreground"])

        self.tree.pack(fill="both", expand=True)

        for index, (song_id, song) in enumerate(songs.items()):
            self.tree.insert(
                "",
                "end",
                iid=str(song_id),
                image=self._placeholder,
                values=tuple(self.app._song_cells(str(song_id))[c] for c in columns),
                tags=("evenrow" if index % 2 == 0 else "oddrow",)
            )

            url = song.get("coverImg")
            if url:
                self._pool.submit(self._fetch, str(song_id), url)

        self.app.register_song_tree(self.tree)
        self._poll()

    def _fetch(self, song_id: str, url: str):
        """Runs on a worker thread. Never touch Tk widgets here."""
        try:
            img = _thumb_cache.get(song_id)

            if img is None:
                # iTunes serves any size: you stored the 600px URL, so ask for 100px.
                small = url.replace("600x600bb", "100x100bb")
                response = requests.get(small, timeout=10)
                response.raise_for_status()

                img = (
                    Image.open(io_P.BytesIO(response.content))
                    .convert("RGB")
                    .resize((THUMB_SIZE, THUMB_SIZE), Image.Resampling.LANCZOS)
                )
                _thumb_cache[song_id] = img

            self._results.put((song_id, img))

        except Exception as e:
            lg.warning(f"Couldn't load thumbnail for {song_id}: {e}")

    def _poll(self):
        while not self._results.empty():
            song_id, img = self._results.get()

            if not self.tree.exists(song_id):
                continue

            photo = ImageTk.PhotoImage(img)    # must be created on the GUI thread
            self._images[song_id] = photo
            self.tree.item(song_id, image=photo)

        self._poll_id = self.after(100, self._poll)

    def destroy(self):
        if self._poll_id is not None:
            self.after_cancel(self._poll_id)
            self._poll_id = None

        self._pool.shutdown(wait=False, cancel_futures=True)
        super().destroy()

class Library(ctk.CTkFrame):
    def __init__(self, master, songs: dict[str, dict], **kwargs):
        super().__init__(master, **kwargs)

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        app = self.winfo_toplevel()
        dark = app.theme.lower() == "dark"

        self.app = app

        # Theme colours
        colours = {
            "background": "#242424" if dark else "#FFFFFF",
            "foreground": "#F2F2F2" if dark else "#202020",
            "alternate": "#2D2D2D" if dark else "#F0F0F0",
            "heading": "#303030" if dark else "#D9D9D9",
            "heading_hover": "#404040" if dark else "#C8C8C8",
            "selected": "#1F6AA5",
            "selected_text": "#FFFFFF"
        }

        # Configure ttk styling
        style = ttk.Style(self)
        style.theme_use("default")

        style.configure(
            "Treeview",
            background=colours["background"],
            foreground=colours["foreground"],
            fieldbackground=colours["background"],
            rowheight=34,
            borderwidth=0,
            font=(app.font_family, 12)
        )

        style.map(
            "Treeview",
            background=[("selected", colours["selected"])],
            foreground=[("selected", colours["selected_text"])]
        )

        style.configure(
            "Treeview.Heading",
            background=colours["heading"],
            foreground=colours["foreground"],
            relief="flat",
            borderwidth=0,
            padding=(10, 9),
            font=(app.font_family, 12, "bold")
        )

        style.map(
            "Treeview.Heading",
            background=[("active", colours["heading_hover"])]
        )

        # Table columns
        columns = ("song", "artist", "album", "time", "rating", "plays")

        self.tree = ttk.Treeview(
            self,
            columns=columns,
            show="headings",
            style="Treeview",
            selectmode="browse"
        )

        headings = {
            "song": "Song",
            "artist": "Artist",
            "album": "Album",
            "time": "Time (mm:ss)",
            "rating": "Rating",
            "plays": "Plays"
        }

        widths = {
            "song": 250,
            "artist": 180,
            "album": 180,
            "time": 110,
            "rating": 100,
            "plays": 50
        }

        self.all_columns = ("song", "artist", "album", "time", "rating", "plays")
        self.visible_columns = self.all_columns

        self.tree.bind("<Configure>", self._on_resize, add="+")

        self.song_menu = CTkMenu(self.winfo_toplevel())

        self.song_menu.add_command(
            label="Play",
            command=lambda: self.app.play_song(self.context_song_id)
        )

        self.song_menu.add_rating(
            lambda value: self.app.set_song_rating(
                self.context_song_id, value
            )
        )

        self.song_menu.add_command(
            label="Remove rating",
            command=lambda: self.app.set_song_rating(
                self.context_song_id, None
            )
        )

        self.song_menu.add_command(
            label="Redownload",
            command=lambda: self.app.redownload_song(self.context_song_id)
        )

        self.song_menu.add_command(
            label="Edit metadata",
            command=lambda: self.app.edit_song_metadata(self.context_song_id)
        )

        self.song_menu.add_command(
            label="Remove Song",
            command=lambda: self.remove_song(self.context_song_id)
        )

        playlists = self.app.playlists

        self.song_menu.add_playlist_selector(
            playlists,
            lambda playlist_name: self.app.add_song_to_playlist(
                self.context_song_id,
                playlist_name
            )
        )

        self.tree.bind("<Button-3>", self._song_context_menu)

        for column in columns:
            self.tree.heading(column, text=headings[column])

            self.tree.column(
                column,
                width=widths[column],
                minwidth=60,
                anchor="w",
                stretch=False
            )

        # Alternating row colours
        self.tree.tag_configure(
            "evenrow",
            background=colours["background"],
            foreground=colours["foreground"]
        )

        self.tree.tag_configure(
            "oddrow",
            background=colours["alternate"],
            foreground=colours["foreground"]
        )

        # Scrollbar
        ttk.Scrollbar(
            self,
            orient="vertical",
            command=self.tree.yview
        ) 

        self.tree.grid(row=0, column=0, columnspan=2, sticky="nsew")

        # Populate table
        for index, (song_id, song) in enumerate(songs.items()):
            duration = song.get("duration_ms")

            if duration is not None:
                minutes, seconds = divmod(int(duration) // 1000, 60)
                time_text = f"{minutes:02d}:{seconds:02d}"
            else:
                time_text = "-"

            values = (
                self.truncate_text(song.get("name", "Unknown")),
                self.truncate_text(song.get("artist", "Unknown")),
                self.truncate_text(song.get("album") or "-"),
                time_text,
                format_rating(song.get("rating")) if song.get("rating") is not None else "-",
                f"{song.get("likedplays", 0)}({song.get("totalplays", 0)})"
            )

            tag = "evenrow" if index % 2 == 0 else "oddrow"

            self.tree.insert(
                "",
                "end",
                iid=str(song_id),
                values=values,
                tags=(tag,)
            )

        self.app = self.winfo_toplevel()
        self.app.register_song_tree(self.tree)

        self.after_idle(self.autofit_columns)


    def remove_song(self, song_id: str):
        if not self.tree.exists(song_id):
            return

        song = self.app.songs.get(song_id)
        if not song:
            return

        self.tlw = tlw(self,
                       geometry="400x300",
                    )

        self.tlw.title(f"Remove {song.get('name', 'Unknown')}")
        self.tlw.grab_set()
        self.tlw.transient()
        self.tlw.focus_force()

        def _confirm_remove(song_id: str):
            self.app.remove_song(song_id)
            self.tlw.destroy()

        ctk.CTkLabel(
            self.tlw,
            text=f"Are you sure you want to remove {song.get('name', 'Unknown')}?",
            font=(self.app.font_family, 16),
            wraplength=300,
            justify="center"
        ).pack(pady=20, padx=10)

        button_frame = ctk.CTkFrame(self.tlw, fg_color="transparent")
        button_frame.pack(pady=10, padx=10, fill="x", expand=True)

        yes_button = ctk.CTkButton( 
            button_frame,
            text="Yes",
            bg_color="transparent",
            fg_color=("gray85", "gray20"),
            hover_color=("gray75", "gray30"),
            command=lambda: _confirm_remove(song_id)
        )

        no_button = ctk.CTkButton(
            button_frame,
            text="No",
            bg_color="transparent",
            fg_color=("gray85", "gray20"),
            hover_color=("gray75", "gray30"),
            command=self.tlw.destroy
        )

        yes_button.pack(side="left", padx=10)
        no_button.pack(side="right", padx=10)


    def update_song(self, song_id: str):
        if not self.tree.exists(song_id):
            return

        song = self.app.songs.get(song_id)
        if not song:
            return

        self.tree.item(
            song_id,
            values=(
                song.get("name", ""),
                song.get("artist", ""),
                song.get("album", ""),
                format_duration(song.get("duration_ms", 0)),
                format_rating(song.get("rating", 0)),
                f"{song.get('likedplays', 0)}({song.get('totalplays', 0)})"
            )
        )


    def _on_resize(self, event):
        width = event.width

        if width < 850:
            columns = ("song", "artist", "album", "time")
        elif width < 950:
            columns = ("song", "artist", "album", "time", "rating")
        else:
            columns = self.all_columns

        if columns != self.visible_columns:
            self.visible_columns = columns
            self.tree.configure(displaycolumns=columns)

        # Prevent unused space after the final visible column.
        for column in self.all_columns:
            self.tree.column(
                column,
                stretch=(column == columns[-1])
            )


    @staticmethod
    def truncate_text(value: str, limit: int = 30) -> str:
        if len(value) > limit:
            return value[:limit - 3] + "..."
        return value


    def autofit_columns(self):
        font = tkfont.Font(
            family=self.app.font_family,
            size=12
        )
        heading_font = tkfont.Font(
            family=self.app.font_family,
            size=12,
            weight="bold"
        )

        for column in self.all_columns:
            # Measure the heading.
            max_width = heading_font.measure(
                self.tree.heading(column, "text")
            )

            # Measure every cell in the column.
            for item in self.tree.get_children():
                value = str(
                    self.tree.set(item, column)
                )

                max_width = max(
                    max_width,
                    font.measure(value)
                )

            # Add padding.
            self.tree.column(
                column,
                width=max_width + 30
            )


    def _song_context_menu(self, event):
        song_id = self.tree.identify_row(event.y)

        if not song_id:
            return

        self.context_song_id = song_id
        self.tree.selection_set(song_id)
        self.tree.focus(song_id)

        self.song_menu.show_at(event.x_root, event.y_root)


class MostPlayed(ctk.CTkFrame):
    REFRESH_TICKS = 60   # about once a second at 60 FPS

    def __init__(self, master, **kwargs):
        """
        A view that shows the most played songs in the library
        """
        super().__init__(master, **kwargs)
        self.app = self.winfo_toplevel()


        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1, uniform="rows")   # the table
        self.grid_rowconfigure(2, weight=1, uniform="rows")   # empty space below it

        self.topBar = ctk.CTkFrame(self, fg_color="transparent")
        self.topBar.grid(row=0, column=0, sticky="ew", padx=5, pady=5)
        
        
        ctk.CTkLabel(
            self.topBar,
            text="Most Played",
            font=(self.app.font_family, 32, "bold"),
            anchor="w"
        ).pack(fill="x", padx=5)

        self.summary_label = ctk.CTkLabel(
            self.topBar,
            text="",
            font=(self.app.font_family, 10, "bold"),
            anchor="w"
        )
        self.summary_label.pack(fill="x", padx=5)

        self._ticks = 0
        self._signature = None
        self._last_count = None
        self.refresh_summary()

        self.show_table(self.winfo_toplevel().songs)

        ctk.CTkLabel(
            self,
            text="Explore",
            font=(self.app.font_family, 42, "bold"),
            anchor="w"
        ).grid(row=2, column=0, sticky="n", padx=5, pady=(20, 5))


    def show_table(self, songs: dict[str, dict]): 
        dark = self.app.theme.lower() == "dark"

        # Theme colours
        colours = {
            "background": "#242424" if dark else "#FFFFFF",
            "foreground": "#F2F2F2" if dark else "#202020",
            "alternate": "#2D2D2D" if dark else "#F0F0F0",
            "heading": "#303030" if dark else "#D9D9D9",
            "heading_hover": "#404040" if dark else "#C8C8C8",
            "selected": "#1F6AA5",
            "selected_text": "#FFFFFF"
        }

        # Configure ttk styling
        style = ttk.Style(self)
        style.theme_use("default")

        style.configure(
            "Treeview",
            background=colours["background"],
            foreground=colours["foreground"],
            fieldbackground=colours["background"],
            rowheight=34,
            borderwidth=0,
            font=(self.app.font_family, 12)
        )

        style.map(
            "Treeview",
            background=[("selected", colours["selected"])],
            foreground=[("selected", colours["selected_text"])]
        )

        bg = colours["background"]

        style.configure(
            "Hidden.Vertical.TScrollbar",
            background=bg,        # the thumb you drag
            troughcolor=bg,       # the track behind it
            bordercolor=bg,
            lightcolor=bg,
            darkcolor=bg,
            arrowcolor=bg,
            borderwidth=0,
            relief="flat"
        )

        # The default theme recolours the thumb on hover and while dragging.
        # Map those states back to the background so it never appears.
        style.map(
            "Hidden.Vertical.TScrollbar",
            background=[("active", bg), ("pressed", bg)],
            arrowcolor=[("active", bg), ("pressed", bg)]
        )

        style.configure(
            "Treeview.Heading",
            background=colours["heading"],
            foreground=colours["foreground"],
            relief="flat",
            borderwidth=0,
            padding=(10, 9),
            font=(self.app.font_family, 12, "bold")
        )

        style.map(
            "Treeview.Heading",
            background=[("active", colours["heading_hover"])]
        )

        columns = ("rank", "song", "artist", "plays")

        holder = ctk.CTkFrame(self, fg_color="transparent")
        holder.grid(row=1, column=0, sticky="nsew")

        self.tree = ttk.Treeview(
            holder,
            columns=columns,
            show="headings",
            style="Treeview",
            selectmode="browse",
            height=1
        )

        headings = {
            "rank": "#",
            "song": "Song",
            "artist": "Artist",
            "plays": "Plays",
        }

        widths = {
            "rank": 50,
            "song": 250,
            "artist": 180,
            "plays": 75,
        }

        self.all_columns = columns

        for col in columns:
            self.tree.heading(col, text=headings[col], anchor="w")
            self.tree.column(
                col,
                width=widths[col],
                minwidth=40,
                anchor="w",
                stretch=col in ("song", "artist")
            )

        self.tree.tag_configure(
            "evenrow",
            background=colours["background"],
            foreground=colours["foreground"]
        )

        self.tree.tag_configure(
            "oddrow",
            background=colours["alternate"],
            foreground=colours["foreground"]
        )
        
        self.tree.pack(side="left", fill="both", expand=True)

        self.refresh_table()

        self.app = self.winfo_toplevel()
        self.app.register_song_tree(self.tree)

        self.after_idle(self.autofit_columns)


    def _play_key(self, song_id: str):
        song = self.app.songs[song_id]
        return (song.get("likedplays", 0), song.get("totalplays", 0))
    

    def refresh_table(self):
        songs = self.app.songs
        order = sorted(songs, key=self._play_key, reverse=True)

        # Cheap fingerprint: the order plus the counts that decide it.
        signature = tuple((sid, *self._play_key(sid)) for sid in order)

        if signature == self._signature:
            return   # nothing changed, so leave the widget alone

        self._signature = signature

        # Songs that were removed from the library.
        for iid in self.tree.get_children():
            if iid not in songs:
                self.tree.delete(iid)

        for index, sid in enumerate(order):
            song = songs[sid]

            values = (
                str(index + 1),
                self.truncate_text(song.get("name", "Unknown")),
                self.truncate_text(song.get("artist", "Unknown")),
                f"{song.get('likedplays', 0)}({song.get('totalplays', 0)})",
            )
            tag = "evenrow" if index % 2 == 0 else "oddrow"

            if self.tree.exists(sid):
                self.tree.item(sid, values=values, tags=(tag,))
                self.tree.move(sid, "", index)
            else:
                # A song added while the view is open.
                self.tree.insert("", index, iid=sid, values=values, tags=(tag,))


    def autofit_columns(self):
        font = tkfont.Font(
            family=self.app.font_family,
            size=12
        )
        heading_font = tkfont.Font(
            family=self.app.font_family,
            size=12,
            weight="bold"
        )

        for column in self.all_columns:
            # Measure the heading.
            max_width = heading_font.measure(
                self.tree.heading(column, "text")
            )

            # Measure every cell in the column.
            for item in self.tree.get_children():
                value = str(
                    self.tree.set(item, column)
                )

                max_width = max(
                    max_width,
                    font.measure(value)
                )

            # Add padding.
            self.tree.column(
                column,
                width=max_width + 30
            )

    
    @staticmethod
    def truncate_text(value: str, limit: int = 30) -> str:
        if len(value) > limit:
            return value[:limit - 3] + "..."
        return value


    def _summary_text(self) -> str:
        songs = self.winfo_toplevel().songs
        count = len(songs)

        totalSeconds = sum(song.get("duration_ms") or 0 for song in songs.values()) // 1000

        if totalSeconds >= 3600:
            hours, remainingSeconds = divmod(totalSeconds, 3600)
            durationText = f"{hours} hours, {remainingSeconds // 60:02d} minutes"
        else:
            minutes, seconds = divmod(totalSeconds, 60)
            durationText = f"{minutes:02d} minutes, {seconds:02d} seconds"

        return f"{count} Song{'s' if count != 1 else ''} - {durationText}"

    def refresh_summary(self):
        text = self._summary_text()

        # Only touch the widget when something changed, so we don't redraw it needlessly.
        if text != self.summary_label.cget("text"):
            self.summary_label.configure(text=text)

        self._last_count = len(self.winfo_toplevel().songs)

    def update_frame(self, dt: float):
        self.refresh_table()
        self._ticks += 1

        count_changed = len(self.winfo_toplevel().songs) != self._last_count

        if count_changed or self._ticks >= self.REFRESH_TICKS:
            self._ticks = 0
            self.refresh_summary()


class RecentlyAdded(AutoHideScrollableFrame):
    def __init__(self, master, **kwargs):
        """
        A view that shows the most recently added songs in the library
        """
        super().__init__(master, **kwargs)

        self.topBar = ctk.CTkFrame(self, fg_color="transparent")
        self.topBar.pack(fill="x", padx=5, pady=5)

        ctk.CTkLabel(
            self.topBar,
            text="Recently Added",
            font=(self.winfo_toplevel().font_family, 32, "bold"),
            anchor="w"
        ).pack(side="left", padx=5)


class CollapsibleSection(ctk.CTkFrame):
    def __init__(self, master, title: str, on_add=None):
        # on_add is a callback function that will be called when the "+" button is clicked, eg: on_add=lambda: self.add_playlist()
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)
        self.title = title
        self.expanded = True

        header = ctk.CTkFrame(self)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(0, weight=1)

        self.toggle_btn = ctk.CTkButton(header, text=f"▾  {title}", anchor="w", text_color=TEXT_COLOUR,
                                        fg_color="transparent", command=self.toggle)
        self.toggle_btn.grid(row=0, column=0, sticky="ew", padx=2, pady=2)

        ctk.CTkButton(header, text="+", width=28, fg_color="transparent", text_color=TEXT_COLOUR,
                      command=on_add).grid(row=0, column=1, padx=2)

        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.grid(row=1, column=0, sticky="ew")


    def add_item(self, text: str, command=None, image=None):
        print(f"Adding item {text} to section {self.title}")

        button = ctk.CTkButton(
            self.body,
            text=text,
            image=image,
            anchor="w",
            text_color=TEXT_COLOUR,
            fg_color="transparent",
            command=command
        )
        button.pack(fill="x", padx=(20, 2), pady=1)

        return button


    def toggle(self):
        self.expanded = not self.expanded
        if self.expanded:
            self.body.grid()
        else:
            self.body.grid_remove()
        arrow = "▾" if self.expanded else "▸"
        self.toggle_btn.configure(text=f"{arrow}  {self.title}")


    def clear_items(self):
        for widget in self.body.winfo_children():
            widget.destroy()


class LeftSidebar(AutoHideScrollableFrame):
    """Left sidebar for navigation and options"""
    def __init__(self, master, plist_fromFile, songs, **kwargs):
        super().__init__(master, corner_radius=0, **kwargs)
        self._scrollbar.configure(width=SCROLLBAR_WIDTH)
        self.grid_columnconfigure(0, weight=1)

        self.songs = songs
        self.playlists_data = plist_fromFile

        app = self.winfo_toplevel()

        self.playlist_menu = CTkMenu(app)

        self.playlist_menu.add_command(
            label="Open Playlist",
            command=lambda: app.open_playlist(self.context_playlist_name)
        )

        self.playlist_menu.add_command(
            label="Delete Playlist",
            command=lambda: app.remove_playlist(self.context_playlist_name)
        )

        self.playlist_menu.add_command(
            label="Rename Playlist",
            command=lambda: app.rename_playlist(self.context_playlist_name)
        )

        self.playlist_menu.add_command(
            label="Add Songs to Playlist",
            command=lambda: app.add_songs_to_playlist(self.context_playlist_name)
        )

        self.playlist_section = CollapsibleSection(
            self,
            "Playlists",
            on_add=self.add_playlist
        )
        self.playlist_section.grid(row=0, column=0, sticky="ew", padx=5, pady=5)

        library = CollapsibleSection(self, "Library", on_add=lambda: app.add_song())
        library.grid(row=1, column=0, sticky="ew", padx=5, pady=5)

        for name in plist_fromFile:
            self.add_playlist_button(name)

        self.songs_button = library.add_item(
            "Songs",
            command=lambda: self.onclick("Songs")
        )

        self.songs_menu = CTkMenu(self.winfo_toplevel())

        self.songs_menu.add_command(
            label="Open Songs",
            command=lambda: self.onclick("Songs")
        )

        self.songs_button.bind(
            "<Button-3>",
            lambda event: self.songs_menu.show_at(event.x_root, event.y_root)
        )

        self.most_played_button = library.add_item(
            "Most Played",
            command=lambda: self.onclick("Most Played")
        )
        self.most_played_menu = CTkMenu(self.winfo_toplevel())
        self.most_played_menu.add_command(
            label="Open Most Played",
            command=lambda: self.onclick("Most Played")
        )
        self.most_played_button.bind(
            "<Button-3>",
            lambda event: self.most_played_menu.show_at(event.x_root, event.y_root)
        )

        self.recently_added_button = library.add_item(
            "Recently Added",
            command=lambda: self.onclick("Recently Added")
        )
        self.recently_added_menu = CTkMenu(self.winfo_toplevel())
        self.recently_added_menu.add_command(
            label="Open Recently Added",
            command=lambda: self.onclick("Recently Added")
        )
        self.recently_added_button.bind(
            "<Button-3>",
            lambda event: self.recently_added_menu.show_at(event.x_root, event.y_root)
        )

    def update_frame(self, dt: float):
        pass


    def refresh_playlists(self):
        self.playlist_section.clear_items()

        for playlist_name in self.playlists_data:
            self.add_playlist_button(playlist_name)


    def add_playlist_button(self, playlist_name):
        button = self.playlist_section.add_item(
            text=playlist_name,
            command=lambda name=playlist_name: self.onclick(name)
        )

        button.bind(
            "<Button-3>",
            lambda event, name=playlist_name:
                self.show_playlist_menu(event, name),
            add="+"
        )

        return button


    def show_playlist_menu(self, event, playlist_name):
        self.context_playlist_name = playlist_name

        self.playlist_menu.show_at(
            event.x_root,
            event.y_root
        )

        return "break"


    def onclick(self, command: str):
        name = command.lower().replace(" ", "_")
        panel = self.winfo_toplevel().main

        if command in self.playlists_data:
            method = getattr(panel, "show_playlist", None)

            if method is None:
                lg.info(f"No playlist view available")
                return

            method(command)
            return

        method = getattr(panel, f"show_{name}", None)

        if method is None:
            lg.info(f"No view for {command!r} yet")
            return

        method(self.songs)


    def add_playlist(self):
        self.winfo_toplevel().add_playlist(self.songs)


    def open_playlist(self, playlist_name):
        self.master.main.show_playlist(playlist_name)


class MainPanel(ctk.CTkFrame):
    """Main panel for displaying content"""
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self.update_idletasks()

        self.app = self.winfo_toplevel()
        self.view = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self.tl = self.winfo_toplevel()


    def update_frame(self, dt: float):
        if self.view is not None and hasattr(self.view, "update_frame"):
            self.view.update_frame(dt)

    def clear(self):
        self.view = None
        for widget in self.winfo_children():
            widget.destroy()


    def show_songs(self, songs):
        self.clear()

        if self.tl.newUser:
            ctk.CTkLabel(
                self, text="It appears you are a new user to PyTunes.\nLet's get set up!",
                font=(self.tl.font_family, 36),
            ).pack(anchor="center", pady=50, fill="both")

            ctk.CTkButton(
                self, text="Let's Begin!",
                command=lambda: Setup(self.tl).start(),
            ).pack(anchor="center", pady=100)

            return

        # starts the library view with the user's songs
        self.view = Library(self, songs)
        self.view.pack(
            fill="both",
            expand=True
        )

    def refresh_songs_if_visible(self):
        if isinstance(self.view, Library):
            self.show_songs(self.app.songs)

    def show_most_played(self, songs):
        self.clear()
        self.view = MostPlayed(self)
        self.view.pack(fill="both", expand=True)

    def show_recently_added(self, _):
        self.clear()
        RecentlyAdded(self).pack(fill="both", expand=True)


    def show_playlist(self, playlist_name):
        playlist_ids = self.app.playlists.get(playlist_name, [])

        playlist_songs = {
            song_id: self.app.songs[song_id]
            for song_id in playlist_ids
            if song_id in self.app.songs
        }

        self.clear()
        Playlist(self, playlist_songs).pack(
            fill="both",
            expand=True
        )


class RightSidebar(ctk.CTkFrame):
    """Right sidebar for current song details and album art"""

    def __init__(self, master, **kwargs):
        super().__init__(master, corner_radius=0, **kwargs)

        self.pack_propagate(False)

        self.app = self.winfo_toplevel()
        self.bind("<Configure>", self._on_sidebar_resize, add="+")

        # Album cover
        self.album_art = ctk.CTkLabel(
            self,
            text="",
            image=None
        )
        self.album_art.pack(
            padx=15,
            pady=(15, 5)
        )

        # Song title and artist
        self.song_name_label, self.artist_label = (
            self.app.music_control._init_song_info(self)
        )

        # Flexible space between song information and controls
        self.bottom_spacer = ctk.CTkFrame(
            self,
            fg_color="transparent",
            width=1, height=1
        )
        self.bottom_spacer.pack(
            fill="both",
            expand=True
        )

        # Progress bar placeholder
        self.progress_frame = ctk.CTkFrame(
            self,
            fg_color="transparent",
            width=1, height=20
        )
        self.progress_frame.pack(
            fill="x",
            padx=15,
            pady=(10, 5)
        )

        self._since_update = 0.0

        self.progress = ProgressBar(self.progress_frame, on_seek=self.app.seek)
        self.progress.pack(fill="x")

        # Playback controls
        self.controls_frame = ctk.CTkFrame(
            self,
            fg_color="transparent"
        )
        self.controls_frame.pack(
            fill="x",
            padx=10,
            pady=(5, 10)
        )

        self.app.music_control.create_buttons(self.controls_frame)


    def update_frame(self, dt: float):
        # 60 redraws a second is pointless for a clock, so throttle to ~10Hz
        self._since_update += dt
        if self._since_update < 0.1:
            return
        
        self._since_update = 0.0

        player = self.app.player
        song_id = self.app.current_song_id

        if player is None or song_id is None:
            self.progress.update_state(0, 0)
            return

        duration = player.duration
        position = min(player.position, duration) if duration else 0
        self.progress.update_state(position, duration)

        # print(song_id, duration, player.position, self.progress.dragging)


    def _on_sidebar_resize(self, event):
        if event.widget is not self._canvas:
            return

        self.resize_sidebar(event.width, event.height)


    def resize_sidebar(self, width, height):
        self.song_name_label.configure(wraplength=width - 30)
        self.artist_label.configure(wraplength=width - 30)

        # Don't resize while the widget is being initialised
        if width <= 1 or height <= 1:
            return

        album_size = width - 30

        # Keep the artwork within the available height
        max_album_height = int(height * 0.55)
        album_size = min(album_size, max_album_height)

        # Prevent it becoming excessively small or large.
        album_size = max(80, album_size)

        # Resize the existing album artwork
        if hasattr(self, "album_art_image_original"):
            image = self.album_art_image_original.copy()
            image = image.resize(
                (album_size, album_size),
                Image.Resampling.LANCZOS
            )

            self.album_art_image = ctk.CTkImage(
                light_image=image,
                dark_image=image,
                size=(album_size, album_size)
            )

            self.album_art.configure(image=self.album_art_image)

        # Keep the progress bar and controls full-width
        self.progress_frame.configure(width=width - 30)
        self.controls_frame.configure(width=width - 20)

        # Update the controls' button sizes
        self.app.music_control.resize_controls()


def run():
    gui = App()
    try:
        gui.mainloop()

    except Exception as e:
        lg.exception("An error occurred in the GUI:")
        ShowError(
            gui,
            message=str(e),
        )
