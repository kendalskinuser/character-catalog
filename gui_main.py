"""Entry point of the packaged window application (no console)."""

import sys

from data.locations import app_folder
from gui.app import run_window


def show_error(message: str) -> None:
    """The packaged program has no console, so errors need a window."""
    from tkinter import Tk, messagebox
    root = Tk()
    root.withdraw()
    messagebox.showerror("Каталог персонажів", message)
    root.destroy()


def main(arguments: list[str] | None = None) -> None:
    arguments = sys.argv[1:] if arguments is None else arguments
    try:
        run_window(app_folder(), "--offline" in arguments)
    except (SystemExit, OSError, ValueError) as error:
        show_error(str(error))


if __name__ == "__main__":
    main()
