"""Printing helpers: section headings, status messages and text tables."""

from .config import LINE_WIDTH, MAX_RATING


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
    align = align or ["<"] * len(headers)
    widths = [len(header) for header in headers]
    for row in rows:
        for index, cell in enumerate(row):
            widths[index] = max(widths[index], len(str(cell)))
    if max_widths:
        widths = [min(width, limit) for width, limit in zip(widths, max_widths)]

    def format_row(cells):
        return " | ".join(f"{truncate(cell, width):{direction}{width}}"
                          for cell, width, direction in zip(cells, widths, align))

    separator = "-+-".join("-" * width for width in widths)
    return [format_row(headers), separator] + [format_row(row) for row in rows]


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
