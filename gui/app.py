"""Composition and start of the window application."""

import tkinter as tk
from pathlib import Path

from bootstrap import build_services

from .presenter import GalleryPresenter
from .window import CatalogWindow


def run_window(folder: Path, offline: bool = False) -> None:
    catalog, portraits = build_services(folder, offline)
    try:
        root = tk.Tk()
    except tk.TclError as error:
        raise SystemExit(f"Cannot open a window: {error}")
    title = "Каталог персонажів" + (" (офлайн, тестові дані)" if offline else "")
    CatalogWindow(root, GalleryPresenter(catalog, portraits), title)
    root.mainloop()
