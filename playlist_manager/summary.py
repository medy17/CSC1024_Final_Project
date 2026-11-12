"""Building, displaying and exporting the listening summary."""

import os
from datetime import datetime

from .config import (CANCEL_WORD, DEFAULT_SUMMARY_FILE, EXPORT_DIR,
                     INVALID_FILENAME_CHARS, LINE_WIDTH, MAX_RATING,
                     RESERVED_FILENAMES)
from .display import (format_rating, format_table, print_error, print_header,
                      print_info, print_success)
from .inputs import CancelOperation, ask, ask_yes_no
from .library import songs_in_playlist


def build_summary(data):
    """
    Build the listening summary as a list of text lines. The same lines are
    printed on screen (option 6) and written to a file (option 7).
    """
    songs = data["songs"]
    listening = data["listening"]
    total_plays = sum(record["play_count"] for record in listening.values())
    ratings = [record["rating"] for record in listening.values() if record["rating"] > 0]

    if ratings:
        average = (f"{sum(ratings) / len(ratings):.1f}/{MAX_RATING} "
                   f"(from {len(ratings)} rated song(s))")
    else:
        average = "No ratings yet"

    lines = ["MUSIC PLAYLIST MANAGER - LISTENING SUMMARY",
             f"Generated: {datetime.now().strftime('%d %B %Y, %I:%M %p')}",
             "=" * LINE_WIDTH,
             "",
             "OVERVIEW",
             f"  Total songs      : {len(songs)}",
             f"  Total playlists  : {len(data['playlists'])}",
             f"  Total plays      : {total_plays}",
             f"  Average rating   : {average}",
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
    """Print the listening summary on screen."""
    print_header("Listening summary")
    print()
    for line in build_summary(data):
        print(f"  {line}")


def ask_export_filename():
    """Ask for a safe .txt file name to export the summary to."""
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
        else:
            return name


def export_summary(data):
    """Save the listening summary to a text file in the exports/ folder."""
    print_header("Export summary to file")
    print_info(f"The file will be saved in the 'exports' folder. "
               f"Type '{CANCEL_WORD}' to go back.\n")

    file_name = ask_export_filename()
    path = os.path.join(EXPORT_DIR, file_name)
    if os.path.exists(path) and not ask_yes_no(f"'{file_name}' already exists. Overwrite it?"):
        raise CancelOperation

    try:
        os.makedirs(EXPORT_DIR, exist_ok=True)
        with open(path, "w", encoding="utf-8") as file:
            file.write("\n".join(build_summary(data)) + "\n")
    except OSError as error:
        print_error(f"Could not write '{file_name}': {error}")
        return
    print_success(f"Summary saved to {path}")
