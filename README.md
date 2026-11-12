# Music Playlist Manager

CSC1024 Final Project: a command-line music playlist manager written in Python.

## Running

```
python main.py
```

Requires Python 3.8+ and uses only the standard library.

## Data files

All data is stored as CSV-formatted plain text (header row + one record per line):

| File            | Fields                                          |
|-----------------|-------------------------------------------------|
| `songs.txt`     | song_id, title, artist, genre, playlist_id      |
| `playlists.txt` | playlist_id, name, mood                         |
| `listening.txt` | song_id, play_count, rating (0 = not yet rated) |

Missing files are recreated automatically; malformed lines are reported and skipped on startup.

## Menu

1. Add a new song
2. Update song details
3. Delete a song (also removes its listening record)
4. Log listening activity (adds plays, sets a 1-5 rating)
5. Display playlist (sorted by title)
6. Generate listening summary
7. Export summary to file
8. Add a new playlist
9. View all songs
0. Exit

Type `cancel` at any prompt to abandon the current operation without saving.
