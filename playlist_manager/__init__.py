"""
playlist_manager package
========================
Modules that make up the Music Playlist Manager. `main.py` (one level up)
is the entry point and only contains the main menu loop.

    config.py     - file locations and limits shared by every module
    display.py    - printing helpers: headings, messages, formatted tables
    inputs.py     - validated user input (every prompt goes through here)
    storage.py    - reading/writing the CSV text files in data/
    library.py    - lookups and listings of songs and playlists
    songs.py      - add / update / delete songs, log listening activity
    playlists.py  - add playlist, display playlist, view all songs
    summary.py    - build, show and export the listening summary
"""
