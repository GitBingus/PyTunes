from typing import Tuple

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


class SongTable(ctk.CTkScrollableFrame):
    def __init__(self, master, songs: list[dict], **kwargs):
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
    def __init__(self, master, geometry: str,*args, fg_color: str | Tuple[str, str] | None = None, **kwargs):
        super().__init__(*args, fg_color=fg_color, **kwargs)

        self.geometry(geometry)
        self.attributes("-topmost")


class App(ctk.CTk):
    fname: str
    sname: str
    font_family: str
    font_size: int
    theme: str
    useScreenDimsForWH: bool
    dims: list[int]
    playlists: list[str | dict]
    songs: list[str | dict]

    SIDEBAR_WIDTH = 220
    MIN_CENTRE_WIDTH = 350
    TARGET_FPS = 10
    FRAME_TIME = 1.0 / TARGET_FPS

    assert FRAME_TIME > 0, "Frame time must be positive"
    assert 0 < TARGET_FPS <= 100, "Target FPS must be between 1 and 100"

    sources = {
        0: "applemusic",
        1: 'spotify',
    }

    def __init__(self):
        super().__init__()

        # initialisation

        self.newUser = False

        if self.useScreenDimsForWH:
            w, h = self._get_screen_dim()

        else:
            w, h = self.dims

        ctk.set_appearance_mode(self.theme.lower())
        self.minsize(300, 300)

        self.title("PyTunes")
        self.geometry(f"{(w // 2)}x{(h // 2)}")

        lg.debug(f"{self.winfo_width()}x{self.winfo_height()}")

        self.setup_window = None

        self.font = ctk.CTkFont(self.font_family, self.font_size)

        # check for new user

        if self._check_newUser():
            lg.info("User is new, starting setup")

            self.newUser = True

        # init of windows

        self.left_visible = True
        self.right_visible = True

        # Column	        Weight	    Behaviour
        # Left sidebar	    0	        Keeps its preferred width
        # Centre workspace	1	        Expands to occupy extra space
        # Right sidebar	    0	        Keeps its preferred width

        # Three-column layout
        self.grid_columnconfigure(0, weight=0, minsize=self.SIDEBAR_WIDTH)
        self.grid_columnconfigure(1, weight=1, minsize=self.MIN_CENTRE_WIDTH)
        self.grid_columnconfigure(2, weight=0, minsize=self.SIDEBAR_WIDTH)

        # Toolbar + content
        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=1)

        # Top toolbar
        self.toolbar = ctk.CTkFrame(self, height=45, corner_radius=0)
        self.toolbar.grid(row=0, column=0, columnspan=3, sticky="ew")
        self.toolbar.grid_propagate(False)

        # Panels
        self.left = LeftSidebar(self, plist_fromFile=self.playlists, songs=self.songs)
        self.left.grid(row=1, column=0, sticky="nsew")

        self.main = MainPanel(self)
        self.main.grid(row=1, column=1, sticky="nsew", padx=5, pady=5)

        self.right = RightSidebar(self)
        self.right.grid(row=1, column=2, sticky="nsew")

        self.running = True
        self.last_frame = time.perf_counter()

        self.after(0, self.heartbeat)
        self.protocol("WM_DELETE_WINDOW", self.on_close)    # custom window close protocol, to stop heartbeat and close window

        self.bind("<Configure>", self.on_resize)

        self.fps_label = ctk.CTkLabel(self, text="FPS: 0")
        self.fps_label.grid()

        # main logic


    # setup

    def setup(self):
        sw = self.main
        sw.clear()

        self.progress = {}

        fname_E = ctk.CTkEntry(sw,
                                placeholder_text="Enter your first name",
                                placeholder_text_color=('white' if self.theme.lower() == 'dark' else 'black'),
                                text_color=('white' if self.theme.lower() == 'dark' else 'black')
        )
        fname_E.pack(pady=50, fill='none', ipady=3, ipadx=10)

        sname_E = ctk.CTkEntry(sw,
                                placeholder_text="Enter your last name",
                                placeholder_text_color=('white' if self.theme.lower() == 'dark' else 'black'),
                                text_color=('white' if self.theme.lower() == 'dark' else 'black')
        )
        sname_E.pack(pady=25, fill='none', ipady=3, ipadx=10)

        error_label = ctk.CTkLabel(sw, text="", text_color="red")
        error_label.pack()

        def on_continue():
            fname = fname_E.get().strip()
            sname = sname_E.get().strip()

            error = self._check_name(fname, "First name") or self._check_name(sname, "Last name")
            if error:
                error_label.configure(text=error)
                return

            self.progress["fname"] = fname[0].upper() + fname[1:] # swapped .capitalize() for upper-casing only the first letter, because capitalize() lower-cases the rest and turns "McDonald" into "Mcdonald"
            self.progress["sname"] = sname[0].upper() + sname[1:] # swapped .capitalize() for upper-casing only the first letter, because capitalize() lower-cases the rest and turns "McDonald" into "Mcdonald"
            
            self._show_music_step()

        nextButton = ctk.CTkButton(sw, text="Continue", command=on_continue)
        nextButton.pack(anchor="center")


    # helpers


    def add_applemusic(self, plist: str):
        sw = self.main
        r = sound.readAppleMusic(plist).get_songs()

        self.finalsongs = {}

        table = SongTable(sw, r, width=500, height=300)
        table.pack(padx=20, pady=20, fill="both", expand=True)

        def add_songs(songs: list[dict]):
            for song in songs:
                key = f'{song["title"]} - {song["artist"]}'
                self.finalsongs[key] = song


        def add_selected():
            add_songs(table.get_selected())

        def add_all():
            for var, _ in table.rows:
                var.set(True)  # tick every box so the user can see what was added

            add_songs([song for _, song in table.rows])


        def onConfirm():
            if not self.finalsongs:
                lg.info("No songs selected")
                return

            self.songs.update(self.finalsongs)

            searches = [f'{song["title"]} {song["artist"]}' for song in self.finalsongs.values()]
            self.start_downloads(searches)


        ctk.CTkButton(self.main, text="Add selected", command=add_selected).pack(pady=(10, 5))
        ctk.CTkButton(self.main, text="Add all", command=add_all).pack(pady=(0, 10)) 

        ctk.CTkButton(self.main, text="Confirm", command=onConfirm).pack(pady=(0, 10))


    def _show_music_step(self):
        sw = self.main
        sw.clear()

        ctk.CTkLabel(
            sw, text="Would you like to add music now?",
            font=(self.font_family, 36),
        ).pack(pady=50)

        ctk.CTkButton(sw, text="Yes", fg_color="#2E8B57", command=self._music_yes).pack(pady=5)
        ctk.CTkButton(sw, text="Not now", fg_color="#B22222", command=self._music_no).pack(pady=5)

    def _music_yes(self):
        sw = self.main
        sw.clear()

        lg.info("user - add music")

        ctk.CTkLabel(
            sw, text="Great! To get started, please choose your\nmusic platform from the list below",
            font=(self.font_family, 36),
        ).pack(pady=50)

        def _on_complete():
            sw.clear()

        def spotify():
            sw.clear()

            ctk.CTkLabel(sw, text="Sorry! Spotify is not supported yet! ", bg_color='#FF0000').pack(pady=50)
            ctk.CTkButton(sw, text="Continue", command=_on_complete).pack(pady=50)


        def applemusic():
            sw.clear()

            error_label = ctk.CTkLabel(sw, text="", text_color="red")
            error_label.pack()

            def check_link(link: str) -> str | None:
                """Return an error message, or None if the link looks like a playlist."""
                link = link.strip()
                if not link:
                    return "Link is required"

                try:
                    url = urlparse(link)
                except ValueError:
                    return "That isn't a valid link"

                if url.scheme != "https":
                    return "Link must start with https://"

                if url.netloc == "music.apple.com":
                    pattern = r"/[a-z]{2}/playlist/(?:[^/]+/)?pl\.[A-Za-z0-9.\-]+/?"
                elif url.netloc == "open.spotify.com":
                    pattern = r"(?:/intl-[a-z]+)?/playlist/[A-Za-z0-9]{22}/?"
                else:
                    return "Only Apple Music and Spotify links are supported"

                if not re.fullmatch(pattern, url.path):
                    return "That isn't a playlist link"

                return None
            
            
            def on_continue():
                plistLink = am_plist_E.get().strip()

                error = check_link(plistLink)
                if error:
                    error_label.configure(text=error)
                    return  # the form stays up so the user can fix it

                sw.clear()
                self.add_applemusic(plistLink)
    

            ctk.CTkLabel(
                sw, text="Great! To get started, please enter your\nplaylist link! ",
                font=(self.font_family, 36),
            ).pack(pady=50)

            am_plist_E = ctk.CTkEntry(sw,
                placeholder_text="Enter playlist here: ",
                placeholder_text_color=('white' if self.theme.lower() == 'dark' else 'black'),
                text_color=('white' if self.theme.lower() == 'dark' else 'black')
            )
            am_plist_E.pack(pady=50, fill='none', ipady=3, ipadx=10)

            nextButton = ctk.CTkButton(sw, text="Continue", command=on_continue)
            nextButton.pack(anchor="center")
            
        applemusic_B = ctk.CTkButton(sw,
                                        text="Apple Music",
                                        command=applemusic,
                                        fg_color="#D3D3D3",
                                        text_color="#0E0E0E",
                                    )
        applemusic_B.pack(pady=5, ipadx=3, ipady=5)

        applemusic_B = ctk.CTkButton(sw,
                                        text="Spotify",
                                        command=spotify,
                                        fg_color='#1DB954',
                                        text_color="#0E0E0E",
                                    )
        applemusic_B.pack(pady=5, ipadx=3, ipady=5)

    def _music_no(self):
        sw = self.main
        sw.clear()

        lg.info("user - no music")

        ctk.CTkLabel(
                    sw, text="No worries! You can add music at any time!",
                    font=(self.font_family, 36),
                ).pack(pady=50)

        def _on_complete():
            sw.clear()

        ctk.CTkButton(sw, text="Continue", command=_on_complete).pack(pady=50)

        
    @staticmethod
    def _check_name(name: str, label: str = "Name", max_len: int = 40) -> str | None:
        """Return an error message, or None if the name looks fine."""
        if not name:
            return f"{label} is required"

        if len(name) > max_len:
            return f"{label} must be {max_len} characters or fewer"

        if not all(c.isalpha() or c in " -'`." for c in name):
            return f"{label} contains numbers or symbols"

        if not name[0].isalpha() or not (name[-1].isalpha() or name[-1] == "."):
            return f"{label} has stray punctuation"

        if any(pair in name for pair in ("  ", "--", "''", "..")):
            return f"{label} has repeated spaces or punctuation"

        return None

    # gets screen size, for geometry
    def _get_screen_dim(self):
        w: int = self.winfo_screenwidth()
        h: int = self.winfo_screenheight()

        return w, h
    

    def _get_music_fromExternal(self, source: int, plist: dict):
        """
        0: applemusic
        1: spotify
        """
        name = self.sources[source]

        if name == 'spotify':
        #     sound.readSpotify(CLIENT_ID, CLIENT_SECRET, REDIRECT_URI, SCOPE)
        #     I dont have premium so i will assume this works ??!!
            pass

        elif name == 'applemusic':
            apple = sound.readAppleMusic(plist)
            searches = [f'{song["title"]} {song["artist"]}' for song in apple.get_songs()]

            threading.Thread(target=self._download_all, args=(searches,), daemon=True).start()


    def start_downloads(self, searches: list[str]):
        if not hasattr(self, "progress_label"):
            self.progress_label = ctk.CTkLabel(self.toolbar, text="")
            self.progress_label.pack(side="right", padx=10)

        updates = queue.Queue()
        self.progress_label.configure(text=f"Downloading 0/{len(searches)}")
        threading.Thread(target=self._download_all, args=(searches, updates), daemon=True).start()
        self._poll_downloads(updates)


    MAX_WORKERS = 4

    def _download_all(self, searches: list[str], updates: queue.Queue):
        jobs = queue.Queue()
        results = queue.Queue()

        for search in searches:
            jobs.put(search)

        def worker():
            while True:
                try:
                    search = jobs.get_nowait()
                except queue.Empty:
                    return  # nothing left to do

                try:
                    results.put("ok" if sound.download(search) else "skipped")
                except Exception as e:
                    lg.error(f"Couldn't download {search!r}: {e}")
                    results.put("failed")

        for _ in range(min(self.MAX_WORKERS, len(searches))):
            threading.Thread(target=worker, daemon=True).start()

        skipped = failed = 0
        for done in range(1, len(searches) + 1):
            result = results.get()  # waits for the next song to finish
            skipped += result == "skipped"
            failed += result == "failed"
            updates.put((done, len(searches), skipped, failed))


    @staticmethod
    def _format_time(seconds: float) -> str:
        minutes, secs = divmod(round(seconds), 60)
        hours, minutes = divmod(minutes, 60)
        if hours:
            return f"{hours}h {minutes:02}m"
        return f"{minutes}m {secs:02}s"

    def _poll_downloads(self, updates: queue.Queue, start: float | None = None):
        if start is None:  # first call
            start = time.perf_counter()

        finished = False

        while not updates.empty():
            done, total, skipped, failed = updates.get()
            finished = done == total
            elapsed = time.perf_counter() - start

            if finished:
                status = f"Finished {done}/{total} in {self._format_time(elapsed)}"
                self.postsetup()

            else:
                downloaded = done - skipped  # skips are instant, so leave them out
                if downloaded:
                    eta = self._format_time(elapsed / downloaded * (total - done))
                else:
                    eta = "calculating..."
                status = f"Downloading {done}/{total}, ETA {eta}"

            self.progress_label.configure(text=f"{status} ({skipped} skipped, {failed} failed)")

        if not finished:
            self.after(200, self._poll_downloads, updates, start)


    def save_setup(self):
        data = io.Read().read()
        data.update(self.progress)  # fname and sname

        songs = data.get("songs") or {}
        new_songs = getattr(self, "finalsongs", {}).values()  # empty if they chose "Not now"

        for song_id, song in enumerate(new_songs, start=1000):
            songs[str(song_id)] = {
                "name": song["title"],
                "artist": song["artist"],
                "album": None,
                "coverImg": None,
                "rating": None,
                "plays": 0,
                "genre": None,
            }

        data["songs"] = songs
        io.Write().write(data)

        self.songs.clear()
        self.songs.update(songs)  # keeps the sidebar's reference up to date
        self.newUser = False


    def postsetup(self):
        sw = self.main
        sw.clear()

        def onfinish():
            self.save_setup()
            sw.clear()

        ctk.CTkLabel(sw,
                     text="Setup completed!",
                     font=(self.font_family, 32)).pack(pady=50, ipady=5, ipadx=3)

        ctk.CTkButton(sw, text="Finish!", command=onfinish).pack(pady=100)
        

    def on_resize(self, event):
        if event.widget is not self:
            return

        width = event.width

        if width < 900:
            self.right.grid_remove()
            self.grid_columnconfigure(2, minsize=0)

        elif self.right_visible:
            self.grid_columnconfigure(2, minsize=self.SIDEBAR_WIDTH)
            self.right.grid()


    def on_close(self):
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
        delay = max(1, round((self.FRAME_TIME - elapsed) * 1000))

        self.after(delay, self.heartbeat)


    def update_gui(self, dt: float):
        fps = 1 / dt if dt > 0 else 0

        self.fps_label.configure(
            text=f"FPS: {fps:.1f}"
        )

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
            self.grid_columnconfigure(0, minsize=self.SIDEBAR_WIDTH)
            self.left.grid()
        else:
            self.left.grid_remove()
            self.grid_columnconfigure(0, minsize=0)


    def toggle_right(self):
        self.right_visible = not self.right_visible

        if self.right_visible:
            self.grid_columnconfigure(2, minsize=self.SIDEBAR_WIDTH)
            self.right.grid()
        else:
            self.right.grid_remove()
            self.grid_columnconfigure(2, minsize=0)


    def _check_newUser(self) -> bool:
        try:
            handler = io.Read()

            songs = handler.read()['songs']

            if not songs: # new user
                return True

            else:
                return False

        except Exception as e:
            raise e
        

class AutoHideScrollableFrame(ctk.CTkScrollableFrame):
    def __init__(self, master, delay: int = 3000, **kwargs):
        super().__init__(master, **kwargs)
        self.delay = delay
        self._hide_job = None

        for event in ("<Motion>", "<MouseWheel>", "<B1-Motion>"):
            self.bind_all(event, self._on_activity, add="+")

        self._restart_timer()

    def _on_activity(self, event):
        # ignore activity elsewhere in the app
        if not str(event.widget).startswith(str(self._parent_frame)):
            return

        self._scrollbar.grid()
        self._restart_timer()

    def _restart_timer(self):
        if self._hide_job is not None:
            self.after_cancel(self._hide_job)
        self._hide_job = self.after(self.delay, self._scrollbar.grid_remove)


class CollapsibleSection(ctk.CTkFrame):
    def __init__(self, master, title: str, on_add=None):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)
        self.title = title
        self.expanded = True

        header = ctk.CTkFrame(self)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(0, weight=1)

        self.toggle_btn = ctk.CTkButton(header, text=f"▾  {title}", anchor="w",
                                        fg_color="transparent", command=self.toggle)
        
        self.toggle_btn.grid(row=0, column=0, sticky="ew", padx=2, pady=2)

        ctk.CTkButton(header, text="+", width=28, fg_color="transparent",
                      command=on_add).grid(row=0, column=1, padx=2)

        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.grid(row=1, column=0, sticky="ew")

    def add_item(self, text: str, command=None, image=None):
        ctk.CTkButton(self.body, text=text, image=image, anchor="w",
                      fg_color="transparent", command=command).pack(fill="x", padx=(20, 2), pady=1)


    def toggle(self):
        self.expanded = not self.expanded
        if self.expanded:
            self.body.grid()
        else:
            self.body.grid_remove()
        arrow = "▾" if self.expanded else "▸"
        self.toggle_btn.configure(text=f"{arrow}  {self.title}")


class LeftSidebar(AutoHideScrollableFrame):
    """Left sidebar for navigation and options"""
    def __init__(self, master, plist_fromFile, songs, **kwargs):
        super().__init__(master, corner_radius=0, **kwargs) 
        self._scrollbar.configure(width=SCROLLBAR_WIDTH)

        self.grid_columnconfigure(0, weight=1)

        self.songs = songs

        playlists = CollapsibleSection(self, "Playlists")
        playlists.grid(row=0, column=0, sticky="ew", padx=5, pady=5)

        library = CollapsibleSection(self, "Library")
        library.grid(row=1, column=0, sticky="ew", padx=5, pady=5)

        for name in plist_fromFile:
            playlists.add_item(name, command=lambda n=name: self.onclick(n))


        for item in ["Songs", ]:
            library.add_item(item, command=lambda c=item: self.onclick(c))


    def update_frame(self, dt: float):
        # Update animations or visualisations
        pass

    def onclick(self, command: str):
        name = command.lower().replace(" ", "_")
        panel = self.winfo_toplevel().main  # type: ignore -- the MainPanel that App created
        method = getattr(panel, f"show_{name}", None)

        if method is None:
            lg.info(f"No view for {command!r} yet")
            return

        method(self.songs)


class MainPanel(AutoHideScrollableFrame):
    """Main panel for displaying content"""
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self._scrollbar.configure(width=SCROLLBAR_WIDTH)

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self.tl = self.winfo_toplevel()

    def update_frame(self, dt: float):
        # Update animations or visualisations
        pass


    def clear(self):
        for widget in self.winfo_children():
            widget.destroy()


    def show_songs(self, songs):
        self.clear()

        if self.tl.newUser:
            welcomeLabel = ctk.CTkLabel(
                self, text="It appears you are a new user to PyTunes.\nLet's get set up!", 
                font=self.tl.font,
            )
            welcomeLabel.configure(font=(self.tl.font_family, 36))
            welcomeLabel.pack(anchor='center', pady=50, fill='both')

            welcomeButton = ctk.CTkButton(
                self,
                text="Let's Begin!",
                hover=True,
                command=self.tl.setup,
            )
            welcomeButton.pack(anchor='center', pady=100)

            return

        box = ctk.CTkTextbox(self, width=500, height=300)
        box.pack(padx=20, pady=20, fill="both", expand=True)

        for entry in songs.values():
            box.insert("end", f'{entry["name"]} - {entry["artist"]}\n')

        box.configure(state="disabled")  # read-only


class RightSidebar(AutoHideScrollableFrame):
    """Right sidebar for properties and settings"""
    def __init__(self, master, **kwargs):
        super().__init__(master, corner_radius=0, **kwargs)
        self._scrollbar.configure(width=SCROLLBAR_WIDTH)

        self.grid_columnconfigure(0, weight=1)


    def update_frame(self, dt: float):
        # Update animations or visualisations
        pass


def run():
    gui = App()
    gui.mainloop()