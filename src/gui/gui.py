from . import *

class App(ctk.CTk):
    font_family: str
    font_size: int
    theme: str
    useScreenDimsForWH: bool
    dims: list[int]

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

    # gets screen size, for geometry
    def _get_screen_dim(self):
        w: int = self.winfo_screenwidth()
        h: int = self.winfo_screenheight()

        return w, h

def run():
    gui = App()
    gui.mainloop()