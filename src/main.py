from . import *

def run():
    logger = lg
    st = io

    readHandler = st.Read()
    writeHandler = st.Write()

    settings = {}

    if __name__ == "__main__":
        logger.info(f"Logging started: {logger=}")

        logger.info("Reading settings file")
        file = readHandler.read()

        if not file: # sets default 
            logger.debug("Settings file empty, generating defaults")
            writeHandler.setDefaults()

        settings: dict[str, Any] = readHandler.read()

        gui.App.fname       =   settings['fname']
        gui.App.sname       =   settings['sname']
        gui.App.font_family =   settings['font']['font-family']
        gui.App.font_size   =   settings['font']['font-size']
        gui.App.theme       =   settings['theme']
        gui.App.cacheLoc    =   settings['cacheLoc']
        gui.App.loop        =   settings['loop']
        gui.App.shuffle     =   settings['shuffle']
        gui.App.useScreenDimsForWH  = settings['useScreenDimsForWH']
        gui.App.playlists   = settings.get('playlists', [])
        gui.App.songs       = settings.get('songs', [])              

        logger.debug("Starting GUI")

        gui.run()


run()