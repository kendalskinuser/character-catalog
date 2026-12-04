"""Reads a local portrait file and makes it small enough for a card."""

import tkinter as tk
from math import ceil
from pathlib import Path

try:  # optional: needed for JPEG and WEBP
    from PIL import Image, ImageTk
except ImportError:
    Image = ImageTk = None


def load_thumbnail(path: Path, width: int, height: int):
    """Return an image for a widget or None if the file cannot be shown."""
    try:
        if Image:
            with Image.open(path) as picture:
                small = picture.convert("RGBA")
            small.thumbnail((width, height))
            return ImageTk.PhotoImage(small)
        picture = tk.PhotoImage(file=str(path))  # PNG and GIF only
        factor = max(1, ceil(picture.width() / width), ceil(picture.height() / height))
        return picture.subsample(factor)
    except (OSError, ValueError, tk.TclError):
        return None


def has_pillow() -> bool:
    return Image is not None
