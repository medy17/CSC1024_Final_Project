"""Song features: add, update, delete and log listening activity."""

from .config import CANCEL_WORD, MAX_PLAYS_PER_LOG, MAX_RATING, MIN_RATING
from .display import (format_rating, print_error, print_header, print_info,
                      print_success)
from .inputs import (CancelOperation, ask_existing_song_id, ask_genre,
                     ask_int_in_range, ask_new_id, ask_playlist, ask_text,
                     ask_yes_no)
from .library import find_duplicate_song, playlist_name, show_song_details
from .storage import save_data


def add_song(data):
    """Add a new song. Its play count and rating start at 0."""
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

    # Nothing is changed until every prompt has been answered.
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
    """Change the title, artist, genre or playlist of an existing song."""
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

    new_values = {
        "title": ask_text(f"Title [{song['title']}]: ", song["title"]),
        "artist": ask_text(f"Artist [{song['artist']}]: ", song["artist"]),
        "genre": ask_genre(data, song["genre"]),
        "playlist_id": ask_playlist(data, song["playlist_id"]),
    }

    # Work out what actually changed so we can show the user.
    changes = {field: value for field, value in new_values.items()
               if value != song[field]}
    if not changes:
        print()
        print_info("No changes were made.")
        return

    duplicate = find_duplicate_song(data, new_values["title"],
                                    new_values["artist"], ignore_id=song_id)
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
    """Delete a song and its listening record after confirming."""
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
    """Add new plays to a song's play count and give it a 1-5 rating."""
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
