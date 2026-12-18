
"""
VERSIONING:

FORMAT: RELEASE.MAJOR.MINOR
UPON RELEASE: INCREMENT RELEASE, RESET MAJOR AND MINOR TO 0
UPON MAJOR CHANGE: INCREMENT MAJOR, RESET MINOR TO 0
UPON MINOR CHANGE: INCREMENT MINOR
"""
VERSION = "1.6.0"

# ==========================================
# Standard library
# ==========================================

import importlib as _importlib
import json
import os
import plistlib
import queue
import re
import subprocess
import sys
import threading
import time
import uuid
import locale
import ctypes
import random
import io as io_P
import tkinter as tk
import tkinter.font as tkfont
import babel.dates as bd

import hashlib

from concurrent.futures import ThreadPoolExecutor, as_completed
from difflib import SequenceMatcher
from email.utils import parsedate_to_datetime
from pathlib import Path
from tkinter import ttk
from typing import Any, Tuple, Callable
from urllib.parse import urlparse
from mutagen import File as MutagenFile
from datetime import datetime as dt
from pynput import keyboard

# ==========================================
# Third-party libraries
# ==========================================

from PIL import Image, ImageTk
import customtkinter as ctk
import pygame
import pydub as pd
import requests
import simpleaudio as sa
import spotipy
import yt_dlp
import cairosvg

from bs4 import BeautifulSoup
from dotenv import load_dotenv
from spotipy.oauth2 import SpotifyOAuth

# ==========================================
# Constants
# ==========================================


COOKIE_FILE = Path(__file__).resolve().parents[2] / "cookies.txt"


# ==========================================
# Internal modules
# ==========================================

from .logs import logger as lg
from .FileIO import f_io as io
from .sound import sound
from .gui import gui
