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

class App(ctk.CTk):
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


    # helpers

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

                r.append(search)

            sound.checkYT(r)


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