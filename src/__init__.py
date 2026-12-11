# src/__init__.py
import importlib as _importlib
import pkgutil as _pkgutil
from typing import Any, Tuple

import time
import customtkinter as ctk
from tkinter import ttk     # for library view

import plistlib
import os
import json
import sys
import queue
from difflib import SequenceMatcher
from pathlib import Path

import yt_dlp
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from difflib import SequenceMatcher
import re
from urllib.parse import urlparse
import pydub as pd
import spotipy
from spotipy.oauth2 import SpotifyOAuth

import requests
import json
from bs4 import BeautifulSoup

import subprocess
from dotenv import load_dotenv

from .logs import logger as lg
from .FileIO import f_io as io
from .sound import sound
from .gui import gui