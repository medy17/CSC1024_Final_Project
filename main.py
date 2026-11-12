"""
Music Playlist Manager
======================
CSC1024 Final Project

A command-line application that lets music lovers store their favourite
songs, organise them into mood-based playlists, log listening activity and
generate a personal listening summary.

This file is the entry point and holds the main menu loop. The features
themselves live in the `playlist_manager` package (see its __init__.py for
a map of the modules). Data is kept in CSV text files in the `data` folder,
which is created automatically on the first run.

Run with:  python main.py
"""

import sys

from playlist_manager.display import (clear_screen, pause, print_error, print_header,
                                      print_info, print_success)
from playlist_manager.inputs import CancelOperation
from playlist_manager.integrity import check_data_integrity, run_integrity_check
from playlist_manager.playlists import add_playlist, display_playlist, view_all_songs
from playlist_manager.songs import add_song, delete_song, log_listening, update_song
from playlist_manager.summary import export_summary, generate_summary

# Menu number -> (label shown to the user, function that handles it)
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
    "10": ("Check data integrity", check_data_integrity),
}


def show_menu(data, status=None):
    """
    Clear the screen and draw the main menu. `status` is an optional
    (print_function, message) pair shown under the menu, e.g. an error
    about the previous choice, so it is not lost when the screen clears.
    """
    clear_screen()
    print_header("Music Playlist Manager - Main Menu")
    print_info(f"{len(data['songs'])} songs | {len(data['playlists'])} playlists\n")
    for key, (label, _) in MENU_OPTIONS.items():
        print_info(f"{key:>2}. {label}")
    print_info(" 0. Exit")
    print()
    if status:
        show, message = status
        show(message)
        print()


def main():
    # Avoid crashes if the console cannot display a character in a song title.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")

    clear_screen()
    print_header("Welcome to the Music Playlist Manager")
    # Create missing data files, then check every file for corruption
    # before anything is used. None means the user chose not to repair.
    data, needs_review = run_integrity_check(startup=True)
    if data is None:
        print_info("No data files were changed. Fix or remove the damaged files "
                   "in the 'data' folder, then run the program again.")
        return
    if needs_review:
        pause("Press Enter to continue to the main menu...")

    status = (print_success, f"Data loaded and checked: {len(data['songs'])} songs, "
                             f"{len(data['playlists'])} playlists.")
    while True:
        show_menu(data, status)
        status = None
        try:
            choice = input("  Select an option (0-10): ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if choice == "0":
            break
        if choice not in MENU_OPTIONS:
            shown = f"'{choice}' is not a valid option." if choice else "No option entered."
            status = (print_error, f"{shown} Please enter a number from 0 to 10.")
            continue

        _, action = MENU_OPTIONS[choice]
        clear_screen()  # each feature gets its own fresh screen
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

    clear_screen()
    print()
    print_info("All changes are saved. Thanks for listening - goodbye!")


if __name__ == "__main__":
    main()
