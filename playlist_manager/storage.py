"""
Low-level file handling for the data files.

All data is stored in plain text files using CSV format (comma-separated
values with a header row). CSV was chosen because it is human-readable,
easy to edit in any text editor or spreadsheet, and Python's built-in `csv`
module correctly handles values that contain commas or quotes
(e.g. the song title "Hey, Soul Sister").

    data/songs.txt      -> song_id, title, artist, genre, playlist_id
    data/playlists.txt  -> playlist_id, name, mood
    data/listening.txt  -> song_id, play_count, rating   (0 = not rated yet)

Checking the *contents* of these files is the job of integrity.py.
"""

import csv
import os
import shutil
from datetime import datetime

from .config import (BACKUP_DIR, DATA_DIR, LISTENING_FIELDS, LISTENING_FILE,
                     PLAYLIST_FIELDS, PLAYLISTS_FILE, SONG_FIELDS, SONGS_FILE)
from .display import print_error

# Every data file together with the columns it must contain.
DATA_FILES = [(PLAYLISTS_FILE, PLAYLIST_FIELDS),
              (SONGS_FILE, SONG_FIELDS),
              (LISTENING_FILE, LISTENING_FIELDS)]


def ensure_data_files():
    """
    Create the data folder and any data file that does not exist yet
    (containing only its header row). Files are opened in exclusive-create
    mode ("x"), so an existing file can never be overwritten here.

    Returns the names of the files that were created.
    Raises OSError if the folder or a file cannot be created.
    """
    os.makedirs(DATA_DIR, exist_ok=True)
    created = []
    for path, fields in DATA_FILES:
        try:
            with open(path, "x", newline="", encoding="utf-8") as file:
                csv.writer(file).writerow(fields)
            created.append(os.path.basename(path))
        except FileExistsError:
            pass  # already there: leave it exactly as it is
    return created


def read_rows(path):
    """
    Read a CSV file and return a list of (line_number, cells) pairs.
    Blank lines are left out and every cell has its spaces trimmed.
    Raises OSError, UnicodeDecodeError or csv.Error if the file is unreadable.
    """
    rows = []
    # "utf-8-sig" also accepts files saved by Excel/Notepad with a BOM.
    with open(path, "r", newline="", encoding="utf-8-sig") as file:
        for line_number, row in enumerate(csv.reader(file), start=1):
            cells = [cell.strip() for cell in row]
            if any(cells):
                rows.append((line_number, cells))
    return rows


def write_csv_file(path, fields, records):
    """
    Write records to a CSV text file. Data is first written to a temporary
    file and then swapped in, so a crash mid-write cannot corrupt the
    original file. Returns True on success.
    """
    temp_path = path + ".tmp"
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(temp_path, "w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(fields)
            for record in records:
                writer.writerow([record[field] for field in fields])
        os.replace(temp_path, path)
        return True
    except OSError as error:
        print_error(f"Could not save {os.path.basename(path)}: {error}")
        return False


def save_data(data):
    """Save all in-memory data back to the three files. Returns True on success."""
    collections = {PLAYLISTS_FILE: "playlists", SONGS_FILE: "songs",
                   LISTENING_FILE: "listening"}
    for path, fields in DATA_FILES:
        if not write_csv_file(path, fields, data[collections[path]].values()):
            print_error("Your latest change could not be written to disk. It is "
                        "kept for now and will be saved with your next change.")
            return False
    return True


def backup_data_files():
    """
    Copy the current data files into a new time-stamped folder inside
    data/backups/. Returns the backup folder path, or None if it failed.
    """
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    folder = os.path.join(BACKUP_DIR, stamp)
    suffix = 1
    while os.path.exists(folder):          # two backups in the same second
        suffix += 1
        folder = os.path.join(BACKUP_DIR, f"{stamp}-{suffix}")
    try:
        os.makedirs(folder)
        for path, _ in DATA_FILES:
            if os.path.exists(path):
                shutil.copy2(path, folder)
    except OSError as error:
        print_error(f"Could not create a backup: {error}")
        return None
    return folder
