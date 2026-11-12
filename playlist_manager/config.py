"""File locations and limits shared by every module."""

import os

# The project folder (one level above this package). Paths are built from
# here so the program works no matter which folder it is launched from.
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DATA_DIR = os.path.join(BASE_DIR, "data")        # persistent CSV text files
BACKUP_DIR = os.path.join(DATA_DIR, "backups")   # copies made before repairs
EXPORT_DIR = os.path.join(BASE_DIR, "exports")   # exported summaries

SONGS_FILE = os.path.join(DATA_DIR, "songs.txt")
PLAYLISTS_FILE = os.path.join(DATA_DIR, "playlists.txt")
LISTENING_FILE = os.path.join(DATA_DIR, "listening.txt")
DEFAULT_SUMMARY_FILE = "summary.txt"

# Column order of each data file (also written as the header row).
SONG_FIELDS = ["song_id", "title", "artist", "genre", "playlist_id"]
PLAYLIST_FIELDS = ["playlist_id", "name", "mood"]
LISTENING_FIELDS = ["song_id", "play_count", "rating"]

MAX_TEXT_LENGTH = 50        # longest title / artist / genre / name allowed
MAX_ID_LENGTH = 10          # longest Song ID / Playlist ID allowed
MAX_PLAYS_PER_LOG = 10000   # sanity limit for a single listening entry
MIN_RATING, MAX_RATING = 1, 5

CANCEL_WORD = "cancel"      # typing this at any prompt aborts the operation
LINE_WIDTH = 72             # width of headings and separator lines

# Redraw each screen in place instead of letting output scroll. This only
# happens in a real terminal; IDLE, IDE run windows and piped input/output
# automatically fall back to normal scrolling output.
CLEAR_SCREEN = True

# Characters and names that are not allowed in Windows/Linux file names.
INVALID_FILENAME_CHARS = set('<>:"/\\|?*')
RESERVED_FILENAMES = {"CON", "PRN", "AUX", "NUL",
                      *(f"COM{i}" for i in range(1, 10)),
                      *(f"LPT{i}" for i in range(1, 10))}
