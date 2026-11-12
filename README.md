# Music Playlist Manager

CSC1024 Final Project: a command-line music playlist manager written in Python.

## Running

```
python main.py
```

Requires Python 3.8+ and uses only the standard library.

In a real terminal each screen is redrawn in place instead of scrolling. In IDLE, an IDE run
window, or with piped input the program falls back to normal scrolling output automatically.
Set `CLEAR_SCREEN = False` in `playlist_manager/config.py` to always scroll.

## Project structure

```
main.py                  entry point: main menu loop
playlist_manager/
    config.py            file locations and limits
    display.py           headings, messages, formatted tables
    inputs.py            validated user input (every prompt goes through here)
    storage.py           creating/reading/writing/backing up the CSV files
    integrity.py         scans the data files for corruption and repairs them
    library.py           song/playlist lookups and listings
    songs.py             add / update / delete songs, log listening activity
    playlists.py         add playlist, display playlist, view all songs
    summary.py           build, show and export the listening summary
data/                    persistent data (CSV text files, git-ignored)
    backups/             copies made before any repair
exports/                 exported summaries (created on first export)
```

## Data files

All data is stored as CSV-formatted plain text (header row + one record per line):

| File                 | Fields                                          |
|----------------------|-------------------------------------------------|
| `data/songs.txt`     | song_id, title, artist, genre, playlist_id      |
| `data/playlists.txt` | playlist_id, name, mood                         |
| `data/listening.txt` | song_id, play_count, rating (0 = not yet rated) |

On first run the `data/` folder and any missing file are created with just a header row.
Existing files are never overwritten by this step.

### Integrity check

Every file is scanned at startup (and from menu option 10) before any data is used.

- **Notices** are harmless and fixed automatically: a missing header row, an empty genre or mood,
  or a song with no listening record.
- **Problems** are corrupt or unresolvable content: an unreadable or binary file, wrong columns,
  wrong number of values on a line, invalid or duplicate IDs, invalid play counts or ratings,
  listening records for songs that don't exist, or songs in playlists that don't exist.

When problems are found, each one is listed with the repair that would be made. You then choose to
**back up and repair** (originals are copied to `data/backups/<timestamp>/` first) or
**leave the files unchanged**. The program never silently overwrites damaged data.

## Menu

1. Add a new song
2. Update song details
3. Delete a song (also removes its listening record)
4. Log listening activity (adds plays, sets a 1-5 rating)
5. Display playlist (sorted by title)
6. Generate listening summary
7. Export summary to file (saved in `exports/`)
8. Add a new playlist
9. View all songs
10. Check data integrity
0. Exit

Type `cancel` at any prompt to abandon the current operation without saving.
