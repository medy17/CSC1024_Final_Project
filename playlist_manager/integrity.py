"""
Data integrity scanner.

Runs at start-up (and from the main menu) before any data is used. Every
line of every data file is checked, and anything wrong falls into one of
two groups:

  notices  - harmless issues that are fixed automatically without losing
             anything (a missing header row, an empty genre, a song that
             has no listening record yet).
  problems - corrupt or unresolvable content: an unreadable file, wrong
             columns, invalid or duplicate IDs, bad numbers, or records
             that point at something that does not exist.

Problems are never fixed silently. The user sees a report listing each
problem and the repair that would be made, then chooses to either back up
the files and repair them, or leave the files exactly as they are.
"""

import csv
import os
import sys

from .config import (LISTENING_FIELDS, LISTENING_FILE, MAX_RATING,
                     PLAYLIST_FIELDS, PLAYLISTS_FILE, SONG_FIELDS, SONGS_FILE)
from .display import print_error, print_header, print_info, print_success
from .inputs import CancelOperation, ask, is_valid_id, suggest_next_id
from .storage import backup_data_files, ensure_data_files, read_rows, save_data

# Every column name used by any data file, used to recognise a header row
# that belongs to a different file (e.g. playlists pasted into songs.txt).
ALL_FIELD_NAMES = set(SONG_FIELDS + PLAYLIST_FIELDS + LISTENING_FIELDS)
UNSORTED_PLAYLIST_NAME = "Unsorted (recovered)"


class ScanReport:
    """Collects the notices and problems found during a scan."""

    # Problems are listed in this file order, then by line number.
    FILE_ORDER = [os.path.basename(path)
                  for path in (PLAYLISTS_FILE, SONGS_FILE, LISTENING_FILE)]

    def __init__(self):
        self.notices = []
        self._problems = []   # (file_name, line_number, description, repair)

    def notice(self, message):
        self.notices.append(message)

    def problem(self, file_path, line_number, description, repair):
        self._problems.append((os.path.basename(file_path), line_number,
                               description, repair))

    @property
    def problems(self):
        """Problems sorted by file then line, as (location, description, repair)."""
        ordered = sorted(self._problems, key=lambda p: (self.FILE_ORDER.index(p[0]),
                                                        p[1] or 0))
        return [(f"{name}, line {line}" if line else name, description, repair)
                for name, line, description, repair in ordered]


def parse_int(value, low, high):
    """Convert text to an int within [low, high]; return None if invalid."""
    try:
        number = int(value)
    except ValueError:
        return None
    return number if low <= number <= high else None


def read_records(path, fields, report):
    """
    Read one data file and return a list of (line_number, record) pairs,
    recording anything structurally wrong with the file in `report`.
    """
    file_name = os.path.basename(path)
    if not os.path.exists(path):
        report.notice(f"{file_name} is missing; it will be recreated empty.")
        return []
    try:
        rows = read_rows(path)
    except (OSError, UnicodeDecodeError, csv.Error) as error:
        report.problem(path, None, f"The file cannot be read ({type(error).__name__}). "
                                   "It may be damaged or not a text file.",
                       "Start this file empty (the original is kept in the backup)")
        return []
    if not rows:
        return []

    # ---- Check the header row ----
    first_line, first_row = rows[0]
    header = [cell.lower() for cell in first_row]
    if header == fields:
        rows = rows[1:]
    elif any(cell in ALL_FIELD_NAMES for cell in header):
        # A header is present but its columns are wrong, so no line in this
        # file can be trusted to have its values in the right place.
        report.problem(path, first_line,
                       f"Columns are ({', '.join(first_row)}) but should be "
                       f"({', '.join(fields)})",
                       "Start this file empty (the original is kept in the backup)")
        return []
    else:
        report.notice(f"{file_name} has no header row; it will be added on the next save.")

    # ---- Check that each line has the right number of values ----
    records = []
    for line_number, cells in rows:
        if len(cells) != len(fields):
            report.problem(path, line_number,
                           f"Expected {len(fields)} values but found {len(cells)}",
                           "Remove this line")
        else:
            records.append((line_number, dict(zip(fields, cells))))
    return records


def recover_playlist(data, playlist_id):
    """
    Make sure a song that points at a missing playlist still has a home.
    A valid but missing ID gets a placeholder playlist with that ID; an
    invalid ID sends the song to a shared 'Unsorted (recovered)' playlist.
    Returns (playlist_id, description of what was done).
    """
    if is_valid_id(playlist_id):
        name = f"Recovered {playlist_id}"
        data["playlists"][playlist_id] = {"playlist_id": playlist_id,
                                          "name": name, "mood": "Unspecified"}
        return playlist_id, f"Create placeholder playlist '{name}'"
    for existing in data["playlists"].values():
        if existing["name"] == UNSORTED_PLAYLIST_NAME:
            return existing["playlist_id"], f"Move it to '{UNSORTED_PLAYLIST_NAME}'"
    new_id = suggest_next_id(data["playlists"], "P", 2)
    data["playlists"][new_id] = {"playlist_id": new_id, "name": UNSORTED_PLAYLIST_NAME,
                                 "mood": "Unspecified"}
    return new_id, f"Move it to new playlist '{UNSORTED_PLAYLIST_NAME}' ({new_id})"


def scan_data():
    """
    Read and check all three files. Returns (data, report) where `data` is
    the repaired version of the data (only applied to disk if the user
    agrees) and `report` lists everything that was found.
    """
    report = ScanReport()
    data = {"playlists": {}, "songs": {}, "listening": {}}
    playlists, songs, listening = data["playlists"], data["songs"], data["listening"]

    # ---- playlists.txt ----
    for line, row in read_records(PLAYLISTS_FILE, PLAYLIST_FIELDS, report):
        playlist_id = row["playlist_id"].upper()
        if not is_valid_id(playlist_id):
            report.problem(PLAYLISTS_FILE, line,
                           f"Invalid playlist ID '{row['playlist_id']}'", "Remove this line")
        elif playlist_id in playlists:
            report.problem(PLAYLISTS_FILE, line, f"Duplicate playlist ID '{playlist_id}'",
                           "Remove this line (the first copy is kept)")
        else:
            name = row["name"]
            if not name:
                name = f"Untitled {playlist_id}"
                report.problem(PLAYLISTS_FILE, line, f"Playlist {playlist_id} has no name",
                               f"Name it '{name}'")
            if not row["mood"]:
                report.notice(f"Playlist {playlist_id} has no mood; set to 'Unspecified'.")
            playlists[playlist_id] = {"playlist_id": playlist_id, "name": name,
                                      "mood": row["mood"] or "Unspecified"}

    # ---- songs.txt ----
    for line, row in read_records(SONGS_FILE, SONG_FIELDS, report):
        song_id = row["song_id"].upper()
        if not is_valid_id(song_id):
            report.problem(SONGS_FILE, line, f"Invalid song ID '{row['song_id']}'",
                           "Remove this line")
            continue
        if song_id in songs:
            report.problem(SONGS_FILE, line, f"Duplicate song ID '{song_id}'",
                           "Remove this line (the first copy is kept)")
            continue
        if not row["title"] or not row["artist"]:
            report.problem(SONGS_FILE, line, f"Song {song_id} is missing its title or artist",
                           "Remove this line")
            continue
        playlist_id = row["playlist_id"].upper()
        if playlist_id not in playlists:
            playlist_id, repair = recover_playlist(data, playlist_id)
            report.problem(SONGS_FILE, line,
                           f"Song {song_id} belongs to playlist '{row['playlist_id']}', "
                           "which does not exist", repair)
        if not row["genre"]:
            report.notice(f"Song {song_id} has no genre; set to 'Unknown'.")
        songs[song_id] = {"song_id": song_id, "title": row["title"],
                          "artist": row["artist"], "genre": row["genre"] or "Unknown",
                          "playlist_id": playlist_id}

    # ---- listening.txt ----
    for line, row in read_records(LISTENING_FILE, LISTENING_FIELDS, report):
        song_id = row["song_id"].upper()
        if song_id not in songs:
            report.problem(LISTENING_FILE, line,
                           f"Listening record for song '{row['song_id']}', which does not exist",
                           "Remove this line")
            continue
        if song_id in listening:
            report.problem(LISTENING_FILE, line, f"Duplicate listening record for {song_id}",
                           "Remove this line (the first copy is kept)")
            continue
        play_count = parse_int(row["play_count"], 0, sys.maxsize)
        rating = parse_int(row["rating"], 0, MAX_RATING)
        if play_count is None:
            report.problem(LISTENING_FILE, line,
                           f"Song {song_id} has an invalid play count '{row['play_count']}'",
                           "Reset the play count to 0")
        if rating is None:
            report.problem(LISTENING_FILE, line,
                           f"Song {song_id} has an invalid rating '{row['rating']}' "
                           f"(must be 0-{MAX_RATING})", "Reset the rating to 0 (unrated)")
        listening[song_id] = {"song_id": song_id, "play_count": play_count or 0,
                              "rating": rating or 0}

    # Every song needs a listening record; a missing one loses nothing.
    missing = [song_id for song_id in songs if song_id not in listening]
    for song_id in missing:
        listening[song_id] = {"song_id": song_id, "play_count": 0, "rating": 0}
    if missing:
        report.notice(f"{len(missing)} song(s) had no listening record "
                      f"({', '.join(missing)}); created with 0 plays.")

    return data, report


def ask_repair_choice(startup):
    """Ask whether to repair. Returns True to repair, False to leave the files."""
    leave_label = "exit" if startup else "go back"
    print_info("1. Back up the files, then repair them as listed above")
    print_info(f"2. Leave the files unchanged and {leave_label}")
    while True:
        choice = ask("Choose 1 or 2: ")
        if choice in ("1", "2"):
            return choice == "1"
        print_error("Please enter 1 or 2.")


def run_integrity_check(startup=False):
    """
    Create any missing files, scan everything and handle what was found.
    Returns (data, needs_review):
      data         -- the checked data, or None if the files were left
                      unrepaired (or could not be prepared); in that case
                      the files have not been changed.
      needs_review -- True if anything was printed that the user should read
                      before the screen is cleared (notices, problems, repairs).
    """
    try:
        created = ensure_data_files()
    except OSError as error:
        print_error(f"The data folder or files could not be created: {error}")
        return None, True
    if created:
        print_info(f"Created new data file(s): {', '.join(created)}")

    data, report = scan_data()

    if report.notices:
        print_header("Data notices (fixed automatically)")
        for message in report.notices:
            print_info(f"- {message}")

    if not report.problems:
        print_success(f"Integrity check passed: {len(data['songs'])} songs, "
                      f"{len(data['playlists'])} playlists loaded.")
        return data, bool(created or report.notices)

    print_header("Data integrity check - problems found")
    for location, description, repair in report.problems:
        print_error(f"{location}: {description}")
        print_info(f"      Repair: {repair}")
    print()
    print_info(f"{len(report.problems)} problem(s) found. If you repair, the current "
               "files are first copied to data/backups/ so nothing is lost.")
    print()

    try:
        repair = ask_repair_choice(startup)
    except (CancelOperation, EOFError, KeyboardInterrupt):
        print()
        repair = False
    if not repair:
        return None, True

    backup_folder = backup_data_files()
    if backup_folder is None:
        print_error("Because the backup failed, the files were not repaired.")
        return None, True
    if not save_data(data):
        print_error(f"Repair could not be saved. Your original files are in {backup_folder}")
        return None, True
    print_success(f"Backup saved to {backup_folder}")
    print_success("Data files repaired.")
    return data, True


def check_data_integrity(data):
    """Menu option: re-read the files from disk and check them again."""
    print_header("Check data integrity")
    print_info("Re-reading and checking the data files...\n")
    checked, _ = run_integrity_check(startup=False)
    if checked is None:
        raise CancelOperation
    data.clear()
    data.update(checked)
