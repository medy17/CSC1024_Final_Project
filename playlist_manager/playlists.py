"""Playlist features: add a playlist, display a playlist, view all songs."""

from .config import CANCEL_WORD
from .display import (format_rating, print_error, print_header, print_info,
                      print_success, print_table)
from .inputs import ask_new_id, ask_playlist, ask_text
from .library import show_playlist_list, show_song_list, songs_in_playlist
from .storage import save_data


def add_playlist(data):
    """Create a new mood-based playlist."""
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


def display_playlist(data):
    """Show a playlist's songs sorted alphabetically by title."""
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


def view_all_songs(data):
    """List every song in the library."""
    print_header("All songs")
    if not data["songs"]:
        print_info("Your library is empty. Add a song with option 1.")
        return
    show_song_list(data)
    print()
    print_info(f"{len(data['songs'])} song(s) in total.")
