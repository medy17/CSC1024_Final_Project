"""
Reading and writing the data files.

All data is stored in plain text files using CSV format (comma-separated
values with a header row). CSV was chosen because it is human-readable,
easy to edit in any text editor or spreadsheet, and Python's built-in `csv`
module correctly handles values that contain commas or quotes
(e.g. the song title "Hey, Soul Sister").

    data/songs.txt      -> song_id, title, artist, genre, playlist_id
    data/playlists.txt  -> playlist_id, name, mood
    data/listening.txt  -> song_id, play_count, rating   (0 = not rated yet)
"""

import csv
import os
import sys

from .config import (LISTENING_FIELDS, LISTENING_FILE, MAX_RATING,
                     PLAYLIST_FIELDS, PLAYLISTS_FILE, SONG_FIELDS, SONGS_FILE)
from .display import print_error, print_header
from .inputs import is_valid_id


def read_csv_file(path, fields, warnings):
    """
    Read a CSV text file and return a list of dictionaries.
    - A missing file (or data folder) is created with just the header row.
    - Blank lines are ignored; malformed lines are skipped with a warning.
    """
    file_name = os.path.basename(path)
    if not os.path.exists(path):
        warnings.append(f"{file_name} not found - a new empty file was created.")
        write_csv_file(path, fields, [])
        return []

    records = []
    try:
        with open(path, "r", newline="", encoding="utf-8-sig") as file:
            for line_number, row in enumerate(csv.reader(file), start=1):
                if not row or all(not cell.strip() for cell in row):
                    continue  # skip blank lines
                cells = [cell.strip() for cell in row]
                if line_number == 1 and [c.lower() for c in cells] == fields:
                    continue  # skip header row
                if len(cells) != len(fields):
                    warnings.append(f"{file_name} line {line_number}: expected "
                                    f"{len(fields)} values but found {len(cells)} "
                                    "- line skipped.")
                    continue
                records.append(dict(zip(fields, cells)))
    except (OSError, UnicodeDecodeError, csv.Error) as error:
        warnings.append(f"Could not read {file_name} ({error}). "
                        "Starting with no data from this file.")
        return []
    return records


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


def parse_int(value, low, high):
    """Convert text to an int within [low, high]; return None if invalid."""
    try:
        number = int(value)
    except ValueError:
        return None
    return number if low <= number <= high else None


def load_data():
    """
    Load all three files into memory and check them for consistency.

    Returns a dictionary:
        data["playlists"] -> {playlist_id: {playlist_id, name, mood}}
        data["songs"]     -> {song_id: {song_id, title, artist, genre, playlist_id}}
        data["listening"] -> {song_id: {song_id, play_count, rating}}
    """
    warnings = []
    data = {"playlists": {}, "songs": {}, "listening": {}}

    # ---- Playlists ----
    for row in read_csv_file(PLAYLISTS_FILE, PLAYLIST_FIELDS, warnings):
        playlist_id = row["playlist_id"].upper()
        if not is_valid_id(playlist_id) or not row["name"]:
            warnings.append(f"playlists.txt: invalid playlist '{playlist_id}' skipped.")
        elif playlist_id in data["playlists"]:
            warnings.append(f"playlists.txt: duplicate ID '{playlist_id}' skipped.")
        else:
            data["playlists"][playlist_id] = {
                "playlist_id": playlist_id,
                "name": row["name"],
                "mood": row["mood"] or "Unspecified",
            }

    # ---- Songs ----
    for row in read_csv_file(SONGS_FILE, SONG_FIELDS, warnings):
        song_id = row["song_id"].upper()
        if not is_valid_id(song_id) or not row["title"] or not row["artist"]:
            warnings.append(f"songs.txt: invalid song '{song_id}' skipped.")
            continue
        if song_id in data["songs"]:
            warnings.append(f"songs.txt: duplicate ID '{song_id}' skipped.")
            continue
        playlist_id = row["playlist_id"].upper()
        if playlist_id not in data["playlists"]:
            warnings.append(f"songs.txt: song '{song_id}' refers to unknown "
                            f"playlist '{playlist_id}'. Use 'Update song "
                            "details' to move it.")
        data["songs"][song_id] = {
            "song_id": song_id,
            "title": row["title"],
            "artist": row["artist"],
            "genre": row["genre"] or "Unknown",
            "playlist_id": playlist_id,
        }

    # ---- Listening records ----
    for row in read_csv_file(LISTENING_FILE, LISTENING_FIELDS, warnings):
        song_id = row["song_id"].upper()
        if song_id not in data["songs"]:
            warnings.append(f"listening.txt: record for unknown song "
                            f"'{song_id}' removed.")
            continue
        if song_id in data["listening"]:
            warnings.append(f"listening.txt: duplicate record for '{song_id}' skipped.")
            continue
        play_count = parse_int(row["play_count"], 0, sys.maxsize)
        rating = parse_int(row["rating"], 0, MAX_RATING)
        if play_count is None or rating is None:
            warnings.append(f"listening.txt: invalid numbers for '{song_id}' "
                            "reset to 0.")
        data["listening"][song_id] = {
            "song_id": song_id,
            "play_count": play_count or 0,
            "rating": rating or 0,
        }

    # Every song must have a listening record (default 0 plays, 0 rating).
    for song_id in data["songs"]:
        if song_id not in data["listening"]:
            data["listening"][song_id] = {"song_id": song_id,
                                          "play_count": 0, "rating": 0}

    if warnings:
        print_header("Data file notices")
        for warning in warnings:
            print_error(warning)
    return data


def save_data(data):
    """
    Save all data back to the text files. If saving fails the in-memory
    data is reloaded from disk so the program never shows unsaved changes
    as if they were stored. Returns True on success.
    """
    saved = (write_csv_file(PLAYLISTS_FILE, PLAYLIST_FIELDS, data["playlists"].values())
             and write_csv_file(SONGS_FILE, SONG_FIELDS, data["songs"].values())
             and write_csv_file(LISTENING_FILE, LISTENING_FIELDS, data["listening"].values()))
    if not saved:
        print_error("Your changes could not be saved. Reloading the last saved data.")
        data.update(load_data())
    return saved
