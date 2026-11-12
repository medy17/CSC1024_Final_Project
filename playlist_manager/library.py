"""Lookups and on-screen listings of songs and playlists."""

from .display import format_rating, print_info, print_table


def playlist_name(data, playlist_id):
    """Return a playlist's name, or a placeholder if it no longer exists."""
    playlist = data["playlists"].get(playlist_id)
    return playlist["name"] if playlist else f"(unknown: {playlist_id})"


def songs_in_playlist(data, playlist_id):
    return [song for song in data["songs"].values()
            if song["playlist_id"] == playlist_id]


def find_duplicate_song(data, title, artist, ignore_id=None):
    """Return a song with the same title and artist (ignoring case), if any."""
    for song in data["songs"].values():
        if (song["song_id"] != ignore_id
                and song["title"].casefold() == title.casefold()
                and song["artist"].casefold() == artist.casefold()):
            return song
    return None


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
    """Print every stored detail of one song, including its listening stats."""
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
