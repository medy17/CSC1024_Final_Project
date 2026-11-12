"""
Music Playlist Manager
======================
CSC1024 Final Project

A command-line application that lets music lovers store their favourite
songs, organise them into mood-based playlists, log listening activity and
generate a personal listening summary.

All data is stored in plain text files using CSV format (comma-separated
values with a header row). CSV was chosen because it is human-readable,
easy to edit in any text editor or spreadsheet, and Python's built-in `csv`
module correctly handles values that contain commas or quotes
(e.g. the song title "Hey, Soul Sister").

    songs.txt      -> song_id, title, artist, genre, playlist_id
    playlists.txt  -> playlist_id, name, mood
    listening.txt  -> song_id, play_count, rating   (rating 0 = not rated yet)

Run with:  python main.py
"""

import csv
import os
import sys
from datetime import datetime

# --------------------------------------------------------------------------
# Configuration
# --------------------------------------------------------------------------

# Store the data files next to this script so the program works no matter
# which folder it is launched from.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

SONGS_FILE = os.path.join(BASE_DIR, "songs.txt")
PLAYLISTS_FILE = os.path.join(BASE_DIR, "playlists.txt")
LISTENING_FILE = os.path.join(BASE_DIR, "listening.txt")
DEFAULT_SUMMARY_FILE = "summary.txt"

SONG_FIELDS = ["song_id", "title", "artist", "genre", "playlist_id"]
PLAYLIST_FIELDS = ["playlist_id", "name", "mood"]
LISTENING_FIELDS = ["song_id", "play_count", "rating"]

MAX_TEXT_LENGTH = 50        # longest title / artist / genre / name allowed
MAX_ID_LENGTH = 10          # longest Song ID / Playlist ID allowed
MAX_PLAYS_PER_LOG = 10000   # sanity limit for a single listening entry
MIN_RATING, MAX_RATING = 1, 5

CANCEL_WORD = "cancel"      # typing this at any prompt aborts the operation
LINE_WIDTH = 72

# Characters that are not allowed in Windows/Linux file names.
INVALID_FILENAME_CHARS = set('<>:"/\\|?*')
RESERVED_FILENAMES = {"CON", "PRN", "AUX", "NUL",
                      *(f"COM{i}" for i in range(1, 10)),
                      *(f"LPT{i}" for i in range(1, 10))}


class CancelOperation(Exception):
    """Raised when the user types the cancel keyword at a prompt."""


# --------------------------------------------------------------------------
# Display helpers
# --------------------------------------------------------------------------

def print_header(title):
    """Print a section heading surrounded by a border."""
    print()
    print("=" * LINE_WIDTH)
    print(f" {title}".upper())
    print("=" * LINE_WIDTH)


def print_info(message):
    print(f"  {message}")


def print_error(message):
    print(f"  [!] {message}")


def print_success(message):
    print(f"  [OK] {message}")


def truncate(text, width):
    """Shorten text to fit in a column, marking the cut with '...'."""
    text = str(text)
    if len(text) <= width:
        return text
    return text[:width - 3] + "..." if width > 3 else text[:width]


def format_table(headers, rows, align=None, max_widths=None):
    """
    Build a neatly aligned text table and return it as a list of lines.

    headers    -- list of column titles
    rows       -- list of row lists (values are converted to strings)
    align      -- list of '<' (left) or '>' (right) per column
    max_widths -- optional list of maximum column widths (long text is cut)
    """
    column_count = len(headers)
    align = align or ["<"] * column_count
    widths = [len(header) for header in headers]
    for row in rows:
        for index, cell in enumerate(row):
            widths[index] = max(widths[index], len(str(cell)))
    if max_widths:
        widths = [min(width, limit) for width, limit in zip(widths, max_widths)]

    def format_row(cells):
        parts = []
        for cell, width, direction in zip(cells, widths, align):
            parts.append(f"{truncate(cell, width):{direction}{width}}")
        return " | ".join(parts)

    separator = "-+-".join("-" * width for width in widths)
    lines = [format_row(headers), separator]
    lines.extend(format_row(row) for row in rows)
    return lines


def print_table(headers, rows, align=None, max_widths=None):
    for line in format_table(headers, rows, align, max_widths):
        print(f"  {line}")


def format_rating(rating):
    """Show a rating as '4/5', or '-' if the song has not been rated."""
    return f"{rating}/{MAX_RATING}" if rating > 0 else "-"


def pause():
    """Wait for the user before returning to the menu."""
    try:
        input("\nPress Enter to return to the main menu...")
    except (EOFError, KeyboardInterrupt):
        print()


# --------------------------------------------------------------------------
# Input helpers (all validation happens here)
# --------------------------------------------------------------------------

def clean_text(value):
    """Remove leading/trailing spaces and collapse repeated inner spaces."""
    return " ".join(value.split())


def ask(prompt):
    """Read one line from the user; raise CancelOperation on the cancel word."""
    value = input(f"  {prompt}").strip()
    if value.lower() == CANCEL_WORD:
        raise CancelOperation
    return value


def ask_text(prompt, current=None):
    """
    Ask for a short piece of text (title, artist, name, ...).
    When `current` is given, pressing Enter keeps the current value.
    """
    while True:
        value = clean_text(ask(prompt))
        if not value:
            if current is not None:
                return current
            print_error("This field cannot be empty.")
        elif len(value) > MAX_TEXT_LENGTH:
            print_error(f"Please keep it to {MAX_TEXT_LENGTH} characters or fewer "
                        f"(you entered {len(value)}).")
        elif not value.isprintable():
            print_error("Please use normal printable characters only.")
        else:
            return value


def ask_int_in_range(prompt, low, high):
    """Ask for a whole number between low and high (inclusive)."""
    while True:
        raw = ask(prompt)
        try:
            number = int(raw)
        except ValueError:
            print_error(f"'{raw}' is not a whole number. "
                        f"Please enter a number from {low} to {high}.")
            continue
        if low <= number <= high:
            return number
        print_error(f"Please enter a number from {low} to {high}.")


def ask_yes_no(prompt):
    """Ask a yes/no question and return True for yes, False for no."""
    while True:
        answer = ask(f"{prompt} (y/n): ").lower()
        if answer in ("y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        print_error("Please answer 'y' or 'n'.")


def is_valid_id(value):
    """IDs must be 1-10 letters/digits (e.g. S001, P02)."""
    return 0 < len(value) <= MAX_ID_LENGTH and value.isascii() and value.isalnum()


def suggest_next_id(existing_ids, prefix, digits):
    """Suggest the next free ID, e.g. S013 when S001..S012 already exist."""
    highest = 0
    for item_id in existing_ids:
        number_part = item_id[len(prefix):]
        if item_id.startswith(prefix) and number_part.isdigit():
            highest = max(highest, int(number_part))
    return f"{prefix}{highest + 1:0{digits}d}"


def ask_new_id(label, existing_ids, prefix, digits):
    """Ask for a brand-new, unique ID (stored in upper case)."""
    suggestion = suggest_next_id(existing_ids, prefix, digits)
    while True:
        new_id = ask(f"{label} (e.g. {suggestion}): ").upper()
        if not new_id:
            print_error(f"{label} cannot be empty.")
        elif not is_valid_id(new_id):
            print_error(f"{label} must be 1-{MAX_ID_LENGTH} letters or digits "
                        "with no spaces or symbols.")
        elif new_id in existing_ids:
            print_error(f"{label} '{new_id}' is already in use. "
                        f"Try {suggestion}.")
        else:
            return new_id


def ask_existing_song_id(data):
    """Ask for the ID of an existing song. Typing '?' lists all songs."""
    while True:
        song_id = ask("Enter Song ID ('?' to list songs): ").upper()
        if song_id == "?":
            show_song_list(data)
        elif not song_id:
            print_error("Song ID cannot be empty.")
        elif song_id not in data["songs"]:
            print_error(f"No song found with ID '{song_id}'. "
                        "Type '?' to see all songs.")
        else:
            return song_id


def ask_playlist(data, current=None):
    """
    Show the playlists and ask the user to pick one by its ID.
    When `current` is given, pressing Enter keeps the current playlist.
    """
    show_playlist_list(data)
    if current not in data["playlists"]:
        current = None  # song points at a missing playlist: force a new choice
    keep_hint = f" [Enter to keep {current}]" if current else ""
    while True:
        playlist_id = ask(f"Playlist ID{keep_hint}: ").upper()
        if not playlist_id and current:
            return current
        if not playlist_id:
            print_error("Playlist ID cannot be empty.")
        elif playlist_id not in data["playlists"]:
            print_error(f"No playlist with ID '{playlist_id}'. "
                        "Choose one of the IDs listed above.")
        else:
            return playlist_id


def ask_genre(data, current=None):
    """
    Ask for a genre. If it matches an existing genre ignoring case
    (e.g. 'k-pop' vs 'K-Pop') the existing spelling is reused so that the
    summary groups them together correctly.
    """
    known_genres = sorted({song["genre"] for song in data["songs"].values()},
                          key=str.casefold)
    if known_genres:
        print_info("Existing genres: " + ", ".join(known_genres))
    prompt = f"Genre [{current}]: " if current else "Genre: "
    genre = ask_text(prompt, current)
    for known in known_genres:
        if known.casefold() == genre.casefold():
            return known
    return genre


# --------------------------------------------------------------------------
# File handling
# --------------------------------------------------------------------------

def read_csv_file(path, fields, warnings):
    """
    Read a CSV text file and return a list of dictionaries.
    - A missing file is created with just the header row.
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


# --------------------------------------------------------------------------
# Lookup helpers
# --------------------------------------------------------------------------

def playlist_name(data, playlist_id):
    playlist = data["playlists"].get(playlist_id)
    return playlist["name"] if playlist else f"(unknown: {playlist_id})"


def songs_in_playlist(data, playlist_id):
    return [song for song in data["songs"].values()
            if song["playlist_id"] == playlist_id]


def show_playlist_list(data):
    """Print every playlist with its mood and number of songs."""
    rows = [[p["playlist_id"], p["name"], p["mood"],
             len(songs_in_playlist(data, p["playlist_id"]))]
            for p in data["playlists"].values()]
    print_table(["ID", "Playlist", "Mood", "Songs"], rows,
                align=["<", "<", "<", ">"], max_widths=[10, 30, 20, 5])


def show_song_list(data):
    """Print every song in ID order."""
    rows = [[s["song_id"], s["title"], s["artist"], s["genre"],
             playlist_name(data, s["playlist_id"])]
            for s in sorted(data["songs"].values(), key=lambda s: s["song_id"])]
    print_table(["ID", "Title", "Artist", "Genre", "Playlist"], rows,
                max_widths=[10, 24, 18, 10, 18])


def show_song_details(data, song_id):
    song = data["songs"][song_id]
    stats = data["listening"][song_id]
    print_info(f"Song ID  : {song['song_id']}")
    print_info(f"Title    : {song['title']}")
    print_info(f"Artist   : {song['artist']}")
    print_info(f"Genre    : {song['genre']}")
    print_info(f"Playlist : {playlist_name(data, song['playlist_id'])} "
               f"({song['playlist_id']})")
    print_info(f"Plays    : {stats['play_count']}")
    print_info(f"Rating   : {format_rating(stats['rating'])}")


def find_duplicate_song(data, title, artist, ignore_id=None):
    """Return a song with the same title and artist (ignoring case), if any."""
    for song in data["songs"].values():
        if (song["song_id"] != ignore_id
                and song["title"].casefold() == title.casefold()
                and song["artist"].casefold() == artist.casefold()):
            return song
    return None


# --------------------------------------------------------------------------
# Menu features
# --------------------------------------------------------------------------

def add_song(data):
    """Option 1: add a new song. Play count and rating start at 0."""
    print_header("Add a new song")
    if not data["playlists"]:
        print_error("There are no playlists yet. Please add a playlist first "
                    "(option 8).")
        return
    print_info(f"Type '{CANCEL_WORD}' at any prompt to go back.\n")

    song_id = ask_new_id("Song ID", data["songs"], "S", 3)
    title = ask_text("Title: ")
    artist = ask_text("Artist: ")
    duplicate = find_duplicate_song(data, title, artist)
    if duplicate:
        print_error(f"'{duplicate['title']}' by {duplicate['artist']} already "
                    f"exists as {duplicate['song_id']}.")
        if not ask_yes_no("Add it anyway?"):
            raise CancelOperation
    genre = ask_genre(data)
    playlist_id = ask_playlist(data)

    data["songs"][song_id] = {"song_id": song_id, "title": title,
                              "artist": artist, "genre": genre,
                              "playlist_id": playlist_id}
    data["listening"][song_id] = {"song_id": song_id,
                                  "play_count": 0, "rating": 0}
    if save_data(data):
        print()
        print_success(f"'{title}' by {artist} was added to "
                      f"'{playlist_name(data, playlist_id)}' as {song_id}.")


def update_song(data):
    """Option 2: change the title, artist, genre or playlist of a song."""
    print_header("Update song details")
    if not data["songs"]:
        print_error("There are no songs to update yet.")
        return
    print_info(f"Type '{CANCEL_WORD}' at any prompt to go back.\n")

    song_id = ask_existing_song_id(data)
    song = data["songs"][song_id]
    print()
    show_song_details(data, song_id)
    print()
    print_info("Enter a new value, or press Enter to keep the current one.\n")

    new_title = ask_text(f"Title [{song['title']}]: ", song["title"])
    new_artist = ask_text(f"Artist [{song['artist']}]: ", song["artist"])
    new_genre = ask_genre(data, song["genre"])
    new_playlist = ask_playlist(data, song["playlist_id"])

    # Work out what actually changed so we can show the user.
    new_values = {"title": new_title, "artist": new_artist,
                  "genre": new_genre, "playlist_id": new_playlist}
    changes = {field: value for field, value in new_values.items()
               if value != song[field]}
    if not changes:
        print()
        print_info("No changes were made.")
        return

    duplicate = find_duplicate_song(data, new_title, new_artist, ignore_id=song_id)
    if duplicate:
        print_error(f"Note: '{duplicate['title']}' by {duplicate['artist']} "
                    f"also exists as {duplicate['song_id']}.")

    print()
    print_info("Changes:")
    for field, value in changes.items():
        label = "playlist" if field == "playlist_id" else field
        print_info(f"  {label}: {song[field]}  ->  {value}")
    if not ask_yes_no("Save these changes?"):
        raise CancelOperation

    song.update(changes)
    if save_data(data):
        print_success(f"Song {song_id} was updated.")


def delete_song(data):
    """Option 3: delete a song and its listening record (after confirming)."""
    print_header("Delete a song")
    if not data["songs"]:
        print_error("There are no songs to delete.")
        return
    print_info(f"Type '{CANCEL_WORD}' at any prompt to go back.\n")

    song_id = ask_existing_song_id(data)
    print()
    show_song_details(data, song_id)
    print()
    if not ask_yes_no(f"Are you sure you want to permanently delete {song_id}?"):
        raise CancelOperation

    title = data["songs"][song_id]["title"]
    del data["songs"][song_id]
    data["listening"].pop(song_id, None)
    if save_data(data):
        print_success(f"'{title}' ({song_id}) and its listening record were deleted.")


def log_listening(data):
    """Option 4: add new plays to a song and give it a rating from 1 to 5."""
    print_header("Log listening activity")
    if not data["songs"]:
        print_error("There are no songs yet. Add a song first (option 1).")
        return
    print_info(f"Type '{CANCEL_WORD}' at any prompt to go back.\n")

    song_id = ask_existing_song_id(data)
    song = data["songs"][song_id]
    stats = data["listening"][song_id]
    print_info(f"'{song['title']}' by {song['artist']} - currently "
               f"{stats['play_count']} plays, rating {format_rating(stats['rating'])}.\n")

    new_plays = ask_int_in_range(f"How many new plays? (1-{MAX_PLAYS_PER_LOG}): ",
                                 1, MAX_PLAYS_PER_LOG)
    rating = ask_int_in_range(f"Your rating ({MIN_RATING}-{MAX_RATING}): ",
                              MIN_RATING, MAX_RATING)

    old_count = stats["play_count"]
    stats["play_count"] = old_count + new_plays
    stats["rating"] = rating
    if save_data(data):
        print()
        print_success(f"Logged {new_plays} play(s) for '{song['title']}'. "
                      f"Play count: {old_count} -> {stats['play_count']}. "
                      f"Rating: {format_rating(rating)}.")


def display_playlist(data):
    """Option 5: show a playlist's songs sorted alphabetically by title."""
    print_header("Display playlist")
    if not data["playlists"]:
        print_error("There are no playlists yet. Add one first (option 8).")
        return
    print_info(f"Type '{CANCEL_WORD}' to go back.\n")

    playlist_id = ask_playlist(data)
    playlist = data["playlists"][playlist_id]
    songs = sorted(songs_in_playlist(data, playlist_id),
                   key=lambda s: (s["title"].casefold(), s["artist"].casefold()))

    print()
    print_info(f"{playlist['name']}  |  Mood: {playlist['mood']}  |  "
               f"{len(songs)} song(s)")
    print()
    if not songs:
        print_info("This playlist has no songs yet.")
        return

    rows = []
    total_plays = 0
    for number, song in enumerate(songs, start=1):
        stats = data["listening"][song["song_id"]]
        total_plays += stats["play_count"]
        rows.append([number, song["song_id"], song["title"], song["artist"],
                     song["genre"], stats["play_count"],
                     format_rating(stats["rating"])])
    print_table(["#", "ID", "Title", "Artist", "Genre", "Plays", "Rating"], rows,
                align=[">", "<", "<", "<", "<", ">", ">"],
                max_widths=[3, 6, 22, 16, 10, 6, 6])
    print()
    print_info(f"Total plays in this playlist: {total_plays}")


def build_summary(data):
    """
    Build the listening summary as a list of text lines. The same lines are
    printed on screen (option 6) and written to a file (option 7).
    """
    songs = data["songs"]
    listening = data["listening"]
    total_plays = sum(record["play_count"] for record in listening.values())
    ratings = [record["rating"] for record in listening.values() if record["rating"] > 0]

    lines = ["MUSIC PLAYLIST MANAGER - LISTENING SUMMARY",
             f"Generated: {datetime.now().strftime('%d %B %Y, %I:%M %p')}",
             "=" * LINE_WIDTH,
             "",
             "OVERVIEW",
             f"  Total songs      : {len(songs)}",
             f"  Total playlists  : {len(data['playlists'])}",
             f"  Total plays      : {total_plays}",
             f"  Average rating   : "
             + (f"{sum(ratings) / len(ratings):.1f}/{MAX_RATING} "
                f"(from {len(ratings)} rated song(s))" if ratings else "No ratings yet"),
             ""]

    # ---- Songs per playlist ----
    lines.append("SONGS PER PLAYLIST")
    rows = []
    for playlist_id, playlist in data["playlists"].items():
        playlist_songs = songs_in_playlist(data, playlist_id)
        plays = sum(listening[s["song_id"]]["play_count"] for s in playlist_songs)
        rows.append([playlist["name"], playlist["mood"], len(playlist_songs), plays])
    unassigned = [s for s in songs.values() if s["playlist_id"] not in data["playlists"]]
    if unassigned:
        plays = sum(listening[s["song_id"]]["play_count"] for s in unassigned)
        rows.append(["(Unknown playlist)", "-", len(unassigned), plays])
    if rows:
        lines.extend("  " + line for line in format_table(
            ["Playlist", "Mood", "Songs", "Plays"], rows,
            align=["<", "<", ">", ">"], max_widths=[30, 18, 5, 8]))
    else:
        lines.append("  No playlists yet.")
    lines.append("")

    # ---- Most-played song (all songs are listed if there is a tie) ----
    lines.append("MOST-PLAYED SONG")
    if total_plays == 0:
        lines.append("  No plays have been logged yet.")
    else:
        top_count = max(record["play_count"] for record in listening.values())
        for song_id, record in listening.items():
            if record["play_count"] == top_count:
                song = songs[song_id]
                lines.append(f"  {song['title']} by {song['artist']} "
                             f"({top_count} plays, rating {format_rating(record['rating'])})")
    lines.append("")

    # ---- Genre with the most plays (ties listed together) ----
    lines.append("TOP GENRE BY PLAYS")
    genre_plays = {}
    for song_id, song in songs.items():
        genre_plays[song["genre"]] = (genre_plays.get(song["genre"], 0)
                                      + listening[song_id]["play_count"])
    if total_plays == 0:
        lines.append("  No plays have been logged yet.")
    else:
        top_plays = max(genre_plays.values())
        top_genres = sorted((g for g, p in genre_plays.items() if p == top_plays),
                            key=str.casefold)
        lines.append(f"  {' & '.join(top_genres)} ({top_plays} plays, "
                     f"{top_plays / total_plays:.0%} of all listening)")
        lines.append("")
        lines.append("  Plays by genre:")
        for genre, plays in sorted(genre_plays.items(),
                                   key=lambda item: (-item[1], item[0].casefold())):
            lines.append(f"    {genre:<20} {plays:>8}")
    lines.append("")
    lines.append("=" * LINE_WIDTH)
    return lines


def generate_summary(data):
    """Option 6: print the listening summary on screen."""
    print_header("Listening summary")
    print()
    for line in build_summary(data):
        print(f"  {line}")


def ask_export_filename():
    """Ask for a safe .txt file name to export the summary to."""
    data_files = {os.path.basename(path).lower()
                  for path in (SONGS_FILE, PLAYLISTS_FILE, LISTENING_FILE)}
    while True:
        name = ask(f"File name [Enter for {DEFAULT_SUMMARY_FILE}]: ") or DEFAULT_SUMMARY_FILE
        if not name.lower().endswith(".txt"):
            name += ".txt"
        stem = name[:-4].strip()
        if not stem or stem.startswith("."):
            print_error("Please enter a file name, e.g. my_summary.txt")
        elif any(char in INVALID_FILENAME_CHARS for char in name):
            print_error('File names cannot contain any of: < > : " / \\ | ? *')
        elif len(name) > 100:
            print_error("That file name is too long.")
        elif stem.upper() in RESERVED_FILENAMES:
            print_error(f"'{stem}' is a reserved name on Windows. Choose another.")
        elif name.lower() in data_files:
            print_error(f"'{name}' is a data file and cannot be overwritten.")
        else:
            return name


def export_summary(data):
    """Option 7: save the listening summary to a text file."""
    print_header("Export summary to file")
    print_info(f"Type '{CANCEL_WORD}' to go back.\n")

    file_name = ask_export_filename()
    path = os.path.join(BASE_DIR, file_name)
    if os.path.exists(path) and not ask_yes_no(f"'{file_name}' already exists. Overwrite it?"):
        raise CancelOperation

    try:
        with open(path, "w", encoding="utf-8") as file:
            file.write("\n".join(build_summary(data)) + "\n")
    except OSError as error:
        print_error(f"Could not write '{file_name}': {error}")
        return
    print_success(f"Summary saved to {path}")


def add_playlist(data):
    """Option 8: create a new mood-based playlist."""
    print_header("Add a new playlist")
    print_info(f"Type '{CANCEL_WORD}' at any prompt to go back.\n")
    if data["playlists"]:
        show_playlist_list(data)
        print()

    playlist_id = ask_new_id("Playlist ID", data["playlists"], "P", 2)
    while True:
        name = ask_text("Playlist name: ")
        if any(p["name"].casefold() == name.casefold() for p in data["playlists"].values()):
            print_error(f"A playlist called '{name}' already exists.")
        else:
            break
    print_info("Example moods: Study, Workout, Chill, Road Trip, Party, Sleep")
    mood = ask_text("Mood: ")

    data["playlists"][playlist_id] = {"playlist_id": playlist_id,
                                      "name": name, "mood": mood}
    if save_data(data):
        print_success(f"Playlist '{name}' ({mood}) was created as {playlist_id}.")


def view_all_songs(data):
    """Option 9: list every song in the library."""
    print_header("All songs")
    if not data["songs"]:
        print_info("Your library is empty. Add a song with option 1.")
        return
    show_song_list(data)
    print()
    print_info(f"{len(data['songs'])} song(s) in total.")


# --------------------------------------------------------------------------
# Main menu
# --------------------------------------------------------------------------

MENU_OPTIONS = {
    "1": ("Add a new song", add_song),
    "2": ("Update song details", update_song),
    "3": ("Delete a song", delete_song),
    "4": ("Log listening activity", log_listening),
    "5": ("Display playlist", display_playlist),
    "6": ("Generate listening summary", generate_summary),
    "7": ("Export summary to file", export_summary),
    "8": ("Add a new playlist", add_playlist),
    "9": ("View all songs", view_all_songs),
}


def show_menu(data):
    print_header("Music Playlist Manager - Main Menu")
    print_info(f"{len(data['songs'])} songs | {len(data['playlists'])} playlists\n")
    for key, (label, _) in MENU_OPTIONS.items():
        print_info(f"{key}. {label}")
    print_info("0. Exit")
    print()


def main():
    # Avoid crashes if the console cannot display a character in a song title.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")

    print_header("Welcome to the Music Playlist Manager")
    data = load_data()

    while True:
        show_menu(data)
        try:
            choice = input("  Select an option (0-9): ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if choice == "0":
            break
        if choice not in MENU_OPTIONS:
            shown = f"'{choice}' is not a valid option." if choice else "No option entered."
            print_error(f"{shown} Please enter a number from 0 to 9.")
            continue

        _, action = MENU_OPTIONS[choice]
        try:
            action(data)
        except (CancelOperation, KeyboardInterrupt):
            print()
            print_info("Operation cancelled. No changes were made.")
        except EOFError:
            print()
            break
        except Exception as error:  # last-resort safety net: never crash
            print_error(f"An unexpected error occurred: {error}")
            print_error("Your saved data has not been affected.")
        pause()

    print()
    print_info("All changes are saved. Thanks for listening - goodbye!")


if __name__ == "__main__":
    main()
