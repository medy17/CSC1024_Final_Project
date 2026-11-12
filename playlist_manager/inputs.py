"""
Validated user input. Every prompt in the program goes through one of these
functions, so invalid input is always caught and re-asked instead of crashing.
"""

from .config import CANCEL_WORD, MAX_ID_LENGTH, MAX_TEXT_LENGTH
from .display import print_error, print_info
from .library import show_playlist_list, show_song_list


class CancelOperation(Exception):
    """Raised when the user types the cancel keyword at a prompt."""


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
            print_error(f"{label} '{new_id}' is already in use. Try {suggestion}.")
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
